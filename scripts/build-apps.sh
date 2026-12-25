#!/usr/bin/env bash
set -euo pipefail

repo_dir="${FLATPAK_REPO_DIR:-${RUNNER_TEMP:-/tmp}/mgl-flatpak-repo}"
flatpak_branch="${FLATPAK_BRANCH:-stable}"
build_root="${FLATPAK_BUILD_ROOT:-${RUNNER_TEMP:-/tmp}/mgl-flatpak-build}"

command -v flatpak-builder >/dev/null 2>&1 || { echo "flatpak-builder is required" >&2; exit 127; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is required" >&2; exit 127; }

mkdir -p "$repo_dir" "$build_root"
shopt -s nullglob
descriptors=(apps/*/flatpark.yml)
(("${#descriptors[@]}" > 0)) || { echo "No apps/*/flatpark.yml descriptors found" >&2; exit 1; }

for descriptor in "${descriptors[@]}"; do
  app_dir="$(dirname "$descriptor")"
  manifest_name="$(python3 -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1], encoding="utf-8"))["build"]["manifest"])' "$descriptor")"
  app_id="$(python3 -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1], encoding="utf-8"))["id"])' "$descriptor")"
  manifest="$app_dir/$manifest_name"

  echo "Building $app_id from $manifest"
  flatpak-builder --user --install-deps-from=flathub --force-clean \
    --repo="$repo_dir" \
    --default-branch="$flatpak_branch" \
    "$build_root/$app_id" "$manifest"
done

# OSTree ref enumeration expects the remote-ref namespace to exist even when
# this repository only contains local app refs. flatpak-builder may leave it
# absent in a freshly-created repository, causing static-delta generation to
# fail with: opendir(refs/remotes): No such file or directory.
mkdir -p "$repo_dir/refs/remotes"

flatpak build-update-repo "$repo_dir" --generate-static-deltas
echo "All declared applications built into $repo_dir"
