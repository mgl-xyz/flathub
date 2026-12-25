#!/bin/sh
set -eu

# The unpack below is a pipeline, and a plain `set -e` only sees the exit status
# of its LAST command; a first-stage failure part-way through would hand the
# second stage a truncated stream, which can still exit 0 and leave a partial
# tree. Flatpak verifies the extra-data digest before this script runs, so a
# corrupt download cannot get here, but a full disk mid-unpack can. /bin/sh is
# bash in org.freedesktop.Platform; the subshell probe keeps this a no-op rather
# than a hard failure on a shell without pipefail.
# shellcheck disable=SC3040
(set -o pipefail) 2> /dev/null && set -o pipefail || true

# Runs offline at install time inside org.freedesktop.Platform. Upstream ships
# Qoder as a plain FHS .deb: the whole Electron application tree lives under
# /usr/share/qoder-ide (Chromium, the VS Code-derived app resources, the bundled
# extensions and the `qoder-ide` CLI), plus desktop entries, a MIME definition
# and system files. Keep the application directory at /app/extra/qoder-ide, the
# stable path the wrapper execs.
#
# Not staged: bash-completion and zsh completion directories, which belong to
# the host shell. The desktop files, icon, MIME definition and AppStream
# metainfo are shipped by the manifest at *build* time, because extra-data is
# fetched later on the user's machine and anything Flatpak must export cannot
# come from here.

LC_ALL=C
export LC_ALL

extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"

deb="qoder-ide.deb"
[ -f "$deb" ] || { echo "missing extra-data: $deb" >&2; exit 1; }

# Select exactly one Debian data member, stage it temporarily, and validate
# every tar member before extraction. The helper rejects traversal, unsafe links
# and special files before writing any part of the application tree.
rm -rf stage qoder-ide
mkdir stage
data_member="$(bsdtar -tf "$deb" | awk '$0 ~ /^data[.]tar([.][A-Za-z0-9]+)?$/ { if (found) exit 2; found=$0 } END { if (!found) exit 1; print found }')"
data_archive="$(mktemp "$extra_root/data.tar.XXXXXX")"
trap 'rm -f "$data_archive"' EXIT
bsdtar -xOf "$deb" "$data_member" > "$data_archive"
python3 /app/bin/extract-data-tar "$data_archive" stage
rm -f "$data_archive"

# The launcher name and its directory are read out of the .deb's own desktop
# entry rather than hardcoded, so a rename upstream cannot ship a pin nobody can
# install. Skip the URL-handler entry, which points at the same binary but only
# ever with --open-url. The first token of Exec may be a quoted path containing
# spaces, which a plain awk split would break; handle the quoted form first.
desktop="$(ls stage/usr/share/applications/*.desktop 2>/dev/null | grep -v url-handler | head -n 1 || true)"
[ -n "$desktop" ] || { echo "no desktop entry found in .deb" >&2; exit 1; }
exec_line="$(sed -n 's/^Exec=//p' "$desktop" | head -n 1)"
case "$exec_line" in
  '"'*)
    app_path="$(printf '%s\n' "$exec_line" | sed -n 's/^"\([^"]*\)".*/\1/p')"
    ;;
  *)
    app_path="$(printf '%s\n' "$exec_line" | awk '{print $1}')"
    ;;
esac
case "$app_path" in
  /usr/share/qoder-ide/*) ;;
  *) echo "unexpected Qoder executable path in .deb: $app_path" >&2; exit 1 ;;
esac
case "$app_path" in
  *"/../"*|*/..|*\\*) echo "unsafe Qoder executable path in .deb: $app_path" >&2; exit 1 ;;
esac
app_dir="$(dirname "$app_path")"
launcher="$(basename "$app_path")"

[ "$app_dir" = "/usr/share/qoder-ide" ] && [ -x "stage$app_dir/$launcher" ] || { echo "Qoder binary not found in expected app tree: $app_path" >&2; exit 1; }
# The Electron app resolves its resources next to the executable, so the whole
# application directory moves as one.
mv "stage$app_dir" qoder-ide
rm -rf stage "$deb"
[ -x "qoder-ide/$launcher" ] || { echo "Qoder binary missing after stage" >&2; exit 1; }

# The .deb records chrome-sandbox setuid. Chromium goes through zypak here, so
# that helper is never used, and a system-wide install would otherwise write a
# setuid-root binary into the deploy tree. Clear the bits explicitly rather than
# via a tar option, which would put every mode at the mercy of the umask
# apply_extra happens to run under.
chmod -R a-s qoder-ide

# Record the launcher name for the wrapper, which cannot read the .deb itself.
printf '%s\n' "$launcher" > qoder-ide-launcher
