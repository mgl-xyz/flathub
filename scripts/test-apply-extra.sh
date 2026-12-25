#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "usage: test-apply-extra.sh APP_DIR PAYLOAD_FILENAME DEB_FILE" >&2
  exit 2
fi
app_dir="$(realpath "$1")"
payload_name="$2"
deb="$(realpath "$3")"
case "$payload_name" in ""|*/*|*..*|*[!A-Za-z0-9._+-]*) echo "invalid extra-data filename: $payload_name" >&2; exit 2 ;; esac
[ -f "$app_dir/apply_extra.sh" ] || { echo "missing apply_extra.sh in $app_dir" >&2; exit 1; }
extractor="$app_dir/extract-data-tar.py"
if [ ! -f "$extractor" ]; then extractor="$(dirname "$app_dir")/_shared/extract-data-tar.py"; fi
[ -f "$deb" ] || { echo "missing Debian payload: $deb" >&2; exit 1; }
command -v bwrap >/dev/null
command -v bsdtar >/dev/null
command -v sudo >/dev/null

work="$(mktemp -d)"
cleanup() {
  sudo -n chown -R "$(id -u):$(id -g)" "$work" >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT
mkdir -p "$work/bin" "$work/extra"
if [ -f "$extractor" ]; then
  install -m755 "$extractor" "$work/bin/extract-data-tar"
fi
install -m755 "$app_dir/apply_extra.sh" "$work/extra/apply_extra.sh"
install -m644 "$deb" "$work/extra/$payload_name"
sudo -n chown -R root:root "$work/extra"

# Match Flatpak's system-install apply_extra sandbox: uid 0, no capabilities,
# no network, a read-only runtime-like /usr and a private writable /app/extra.
sudo -n bwrap \
  --unshare-pid --unshare-net --die-with-parent --cap-drop ALL \
  --ro-bind /usr /usr \
  --ro-bind /etc /etc \
  --symlink usr/bin /bin \
  --symlink usr/lib /lib \
  --symlink usr/lib64 /lib64 \
  --dir /app --dir /app/bin --dir /app/extra \
  --ro-bind "$work/bin" /app/bin \
  --bind "$work/extra" /app/extra \
  --proc /proc --dev /dev --tmpfs /tmp \
  --chdir /app/extra \
  /bin/sh -c 'sh /app/extra/apply_extra.sh'
sudo -n chown -R "$(id -u):$(id -g)" "$work/extra"

[ ! -e "$work/extra/$payload_name" ] || { echo "apply_extra did not remove consumed extra-data" >&2; exit 1; }
[ ! -d "$work/extra/stage" ] || { echo "apply_extra left its staging directory behind" >&2; exit 1; }
rm -f "$work/extra/apply_extra.sh"
[ -n "$(find "$work/extra" -mindepth 1 -maxdepth 1 -print -quit)" ] || { echo "apply_extra produced no output" >&2; exit 1; }
echo "apply_extra passed in a uid-0, no-capabilities, offline sandbox"
