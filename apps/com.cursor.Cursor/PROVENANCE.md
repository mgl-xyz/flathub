# Cursor package provenance and review record

- Flatpak ID: `com.cursor.Cursor`
- Product/vendor: Cursor / Anysphere
- Official product/download page: https://cursor.com/download
- Vendor update API: https://cursor.com/api/download?platform=linux-x64&releaseTrack=stable (aarch64 uses `platform=linux-arm64`)
- FlatPark source: https://github.com/flatpark/flatpark
- Pinned FlatPark commit: `9371fe8947b54554440be5a0d32dcb356a7f3fa2`
- Review date: 2026-12-25
- Status: candidate only; not approved for publication

## Payload pins imported from the pinned FlatPark manifest

| Architecture | Vendor version | URL host | SHA-256 | Size (bytes) |
|---|---:|---|---|---:|
| x86_64 | 3.36.4 | `downloads.cursor.com` | `d2a02b428b7b0ec73a6b3910dd07a67d884ed2a0837e8b4816ddbce8478e63b3` | 193001664 |
| aarch64 | 3.36.4 | `downloads.cursor.com` | `183fa63bfa20d6e4bd243a35d4d5d480e15fa88f4b5d461cee34824629c8dbe2` | 168030604 |

The hashes and sizes above were imported from the pinned FlatPark manifest. They have not yet been independently recomputed from fresh vendor downloads in this review. No independent vendor signature or vendor-published checksum has been verified. These pins provide byte-integrity checking against the reviewed manifest values, not independent proof of vendor authorship.

## Packaging changes relative to FlatPark

- Retained the Flatpak `extra-data` model and zypak-based launcher.
- Retained `--disable-updates` so Cursor's application binary updates are intended to flow through Flatpak.
- Removed the FlatPark host-command bridge, its shim scripts and `--talk-name=org.freedesktop.Flatpak`; the package no longer intentionally forwards arbitrary commands to the host.
- Used the existing repository SVG icon instead of importing the upstream PNG.
- Added a safe Debian `data.tar` extractor that pre-validates archive members, applies Python's `tarfile` `data` filter, rejects traversal/absolute/duplicate/special/escaping-link entries, and limits entry count and expanded size.
- Retained broad `--filesystem=home` and Secret Service access; both remain high-risk permissions requiring functional review.

## Runtime and architecture

- Runtime/SDK: `org.freedesktop.Sdk//26.08`
- Electron base: `org.electronjs.Electron2.BaseApp//26.08`
- Architectures: x86_64, aarch64
- Payload format: vendor Debian package via Flatpak `extra-data`

## Verification state

- Descriptor, manifest, payload URL/hash/size and source-path validator: passed in GitHub Actions.
- ShellCheck: passed.
- AppStream metadata validation: passed.
- Flatpak build: passed in GitHub Actions without publication secrets.
- Clean install, first launch, login, extension/terminal behavior, update suppression and Flatpak upgrade behavior: not yet tested.
- Adversarial archive tests: passed for parent traversal, absolute paths, symlink escape, special files and duplicate members.
- The actual `apply_extra.sh` was exercised with a synthetic `.deb` inside a uid-0, no-capabilities, offline bubblewrap sandbox.
- The existing hosted app ID `com.cursor.Cursor` is preserved. FlatPark's upstream ID `co.anysphere.cursor` is adapted locally to keep the existing OSTree ref and intended in-place update path; a real installed-app upgrade test remains outstanding.
