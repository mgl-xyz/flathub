# Cursor FlatPark import: file-by-file review

Review date: 2026-12-25

## Source pin and identity

- Upstream repository: https://github.com/flatpark/flatpark
- Upstream commit: `9371fe8947b54554440be5a0d32dcb356a7f3fa2`
- Upstream app directory: `registry/co.anysphere.cursor/`
- Local app directory: `apps/com.cursor.Cursor/`
- Upstream Flatpak ID: `co.anysphere.cursor`
- Local Flatpak ID: `com.cursor.Cursor`

The local ID intentionally preserves the existing hosted OSTree ref `app/com.cursor.Cursor/x86_64/stable` and the installed-app update path. This is an explicit local compatibility adaptation, not an upstream identity claim.

## Imported files and dispositions

| Local file | Upstream source | Disposition |
|---|---|---|
| `flatpark.yml` | `registry/co.anysphere.cursor/flatpark.yml` | Adapted ID and manifest filename; removed the `host-command` packaging declaration and the Flatpak host-command permission; added explicit download/API host allowlists. Kept whole-home and Secret Service grants documented as high-risk. |
| `com.cursor.Cursor.yml` | `registry/co.anysphere.cursor/co.anysphere.cursor.yml` | Adapted app ID and installed resource names; retained Freedesktop SDK 26.08, Electron base 26.08, zypak, mise extension, and required desktop/network/device/audio/notification access. Removed `org.freedesktop.Flatpak` D-Bus access and both host-shim installs. Added the safe data extractor. Replaced upstream PNG icon install with the repository SVG. |
| `apply_extra.sh` | `registry/co.anysphere.cursor/apply_extra.sh` | Replaced the unchecked `bsdtar | bsdtar` pipeline with exact single-member selection, temporary archive staging, safe extraction, and validation that the desktop entry resolves to an executable under `/usr/share/cursor/`. |
| `extract-data-tar.py` | New local helper | Pre-validates the full archive before writing; uses Python's `tarfile` `data` filter; rejects absolute/parent-traversal paths, duplicates, special files and escaping links; caps entry count and expanded size. |
| `cursor-wrapper` | `registry/co.anysphere.cursor/cursor-wrapper` | Removed `cursor-setup-host-bin` invocation and host PATH fallback. Retained `ELECTRON_RUN_AS_NODE` cleanup, SDK-extension setup, zypak launch and `--disable-updates`. |
| `resolve-update.sh` | `registry/co.anysphere.cursor/resolve-update.sh` | Retained official Cursor feed resolution for x86_64 and aarch64. Removed automatic redirect following for API requests, constrained protocol to HTTPS and added connect/total timeouts. Download URLs are checked against the descriptor allowlist. |
| `com.cursor.Cursor.desktop` | `co.anysphere.cursor.desktop` | Renamed and remapped icon name to the local app ID; launch command remains the packaged `cursor` wrapper. |
| `com.cursor.Cursor.url-handler.desktop` | `co.anysphere.cursor.url-handler.desktop` | Renamed and remapped icon name; retains Cursor URL scheme handling. |
| `com.cursor.Cursor.metainfo.xml` | `co.anysphere.cursor.metainfo.xml` | Remapped component ID, desktop launchable ID and Flatpak command examples. Removed user-facing claims about the host-command bridge. Retained vendor attribution, licensing, release history and update-channel description. |
| `com.cursor.Cursor.xml` | `co.anysphere.cursor.xml` | Renamed for the local app ID; MIME definition content retained. |
| `com.cursor.Cursor.svg` | Existing repository SVG asset | Uses the repository's existing SVG rather than importing FlatPark's PNG. |
| `PROVENANCE.md` | New local file | Records source commit, payload pins, local ID mapping, permissions, modifications and verification status. |

The upstream `cursor-host-shim` and `cursor-setup-host-bin` files are intentionally not imported. The local manifest does not install them, the local wrapper does not invoke them, and the local descriptor does not grant `org.freedesktop.Flatpak` D-Bus access.

The shared `apps/_shared/sdk-extension-launcher.sh` helper is sourced from the same pinned FlatPark commit and is used only to activate SDK extensions; it is not a host-command bridge.

## Central repository changes

- `scripts/build-apps.sh`: one shared Flatpak build runner for every declared app.
- `scripts/validate-apps.py`: validates descriptors, app IDs, manifests, local source paths, payload pins, download hosts and resolver endpoint allowlists.
- `scripts/update-apps.py`: resolves vendor versions; for changed payloads downloads each architecture, computes exact SHA-256/size, runs the app's `apply_extra` in an offline uid-0/no-capabilities sandbox, and edits only the marked payload block plus the AppStream release entry.
- `scripts/test-safe-extract.py` and `scripts/test-apply-extra-fixture.py`: adversarial archive and synthetic Debian package tests.
- `validate-apps.yml`: unprivileged PR/dispatch validation; no signing or deployment secrets.
- `build-publish-apps.yml`: main-branch build, uploads one complete OSTree artifact, and calls one publisher.
- `publish-pages.yml`: reusable signed Pages publisher; signing secrets are isolated from build steps and gated by the `flatpak-production` environment.
- `update-apps.yml`: twice-daily vendor update check plus weekly re-download verification of unchanged pins; opens review-only PRs and never auto-merges.

## Verification and remaining limits

Passed in GitHub Actions on the refactor branch: descriptor/payload validation, ShellCheck, AppStream validation, actionlint, malicious archive fixtures, synthetic `.deb` execution of the real `apply_extra.sh` in a uid-0/no-capabilities/offline bubblewrap sandbox, and the shared Flatpak build.

Not yet verified: installation using the actual vendor DEB, first launch/login/extensions/terminal, in-place upgrade/data preservation, runtime effectiveness of `--disable-updates`, and independent vendor signature/checksum evidence. The current version 3.36.4 hashes were imported from the pinned FlatPark manifest; they have not been independently recomputed from fresh vendor downloads in this review. Whole-home access and Secret Service access remain explicit high-risk permissions.

This candidate is not approved for publication. The publisher also requires the repository's `flatpak-production` environment to be configured with required reviewers and main-branch protection to require reviewed changes and validation checks.
