# Cursor and Trae migration security review

Review date: 2026-12-25

## Scope and references

- FlatPark repository: https://github.com/flatpark/flatpark
- Reviewed reference commit: `9371fe8947b54554440be5a0d32dcb356a7f3fa2`
- Existing package repositories:
  - https://github.com/mgl-xyz/flatpak-cursor
  - https://github.com/mgl-xyz/flatpak-trae

This is a source-level review plus GitHub Actions validation. Metadata, ShellCheck, AppStream, workflow syntax, adversarial archive tests, synthetic `apply_extra` sandbox tests and a Flatpak build have passed. It is not a real vendor-payload installation, application runtime/launch, in-place upgrade, or vendor-signature verification.

## Identity and migration compatibility

| App | Existing standalone package ID | FlatPark canonical ID | Finding |
|---|---|---|---|
| Cursor | `com.cursor.Cursor` | `co.anysphere.cursor` | The candidate deliberately retains `com.cursor.Cursor` in its local descriptor and manifest to update the existing hosted ref in place. The upstream FlatPark ID is recorded in provenance. |
| Trae (old repository) | `com.trae.app` | `com.bytedance.TraeCN` | The old repository resolves the international Trae feed, while FlatPark's entry is specifically Trae CN. Do not silently treat them as the same app. |

The hosted OSTree repository contains the existing `com.cursor.Cursor` ref. The candidate keeps that ID so Flatpak can update the existing installation rather than creating a second Cursor app. Clean upgrade/data-preservation behavior still needs an installation test.

## Cursor findings

- FlatPark's current manifest uses `extra-data` for vendor-hosted DEB payloads, with fixed URL, SHA-256 and byte size per architecture.
- The FlatPark wrapper invokes `zypak-wrapper` and passes `--disable-updates`, routing application updates through Flatpak.
- The current FlatPark descriptor explicitly declares `--filesystem=home`, `--talk-name=org.freedesktop.Flatpak` and `--talk-name=org.freedesktop.secrets` as dangerous permissions.
- `--talk-name=org.freedesktop.Flatpak` enables a host-command bridge via `flatpak-spawn`; this is a substantial host-execution capability. The associated shim dynamically exposes host commands. It must not be copied into this remote without a separate decision and an explicit user-facing warning.
- `--filesystem=home` grants read/write access to the user's entire home, including sensitive files. This remains a high-risk permission even when technically convenient for IDE workflows.
- The FlatPark reference uses `co.anysphere.cursor`; the unified candidate adapts it to `com.cursor.Cursor` so it updates the existing hosted ref rather than creating a second app.

## Trae edition boundary and old-package findings

- FlatPark's available entry is `com.bytedance.TraeCN`, using the China-region API and `lf-cdn.trae.com.cn`. It is a reference for the China edition only and is not imported.
- The old `mgl-xyz/flatpak-trae` repository is the international edition (`com.trae.app`) and resolves an international feed.
- The old international manifest uses `--no-sandbox`; its workflow resolves a moving download URL and extracts it in CI without a pinned SHA-256/size gate. It also grants unrestricted home access.
- The old international Trae package must be redesigned against its own vendor feed. Do not rename or replace it with Trae CN.

## Release gates before either app is published

1. Verify the preserved `com.cursor.Cursor` app ID with a clean upgrade test, including user-data preservation.
2. Preserve a complete file-level diff against the pinned FlatPark commit.
3. Keep Cursor's host-command bridge excluded; do not reintroduce the host execution permission without a separate security decision.
4. Evaluate whether project access can use portals and narrowly scoped paths instead of unrestricted home access.
5. Keep the safe archive extractor and its adversarial fixtures; these now cover parent traversal, absolute paths, symlink escape, special files and duplicate members. The actual `apply_extra.sh` has also passed a synthetic `.deb` test in a uid-0, no-capabilities, offline bubblewrap sandbox.
6. Verify vendor payload hashes and sizes independently against exact downloaded bytes. A locally computed hash pins bytes but does not independently prove vendor authorship.
7. Test that vendor self-update is disabled and Flatpak update is the only application-binary update path.
8. Run clean install, launch, update and uninstall tests for each declared architecture.
9. Require main-branch review/status protection and configure the `flatpak-production` GitHub environment with required reviewers before enabling signed publication.
10. Publish through the single signed OSTree publisher called after the unprivileged build job.

## Migration state on the refactor branch

- FlatPark source files for Cursor have been copied into `apps/com.cursor.Cursor/` from the pinned commit above; the local Flatpak ID is adapted to the existing hosted ID.
- Cursor's FlatPark host-command bridge was deliberately not imported. The manifest permission and helper references were removed, and the wrapper still uses zypak while passing `--disable-updates`.
- Cursor uses the existing checked-in SVG artwork rather than importing the upstream PNG asset.
- A static validator, ShellCheck, AppStream validation, actionlint, malicious-archive tests, a synthetic `.deb` `apply_extra` sandbox test and the shared multi-app build runner have all passed in GitHub Actions for the local `com.cursor.Cursor` ID. The build ran without signing or publication secrets.
- The candidate adapts FlatPark's upstream ID `co.anysphere.cursor` to the existing hosted ID `com.cursor.Cursor`, preserving the current OSTree ref and intended in-place update path.
- The old standalone Trae repository uses the international product/feed and `com.trae.app`. FlatPark's available entry is Trae CN (`com.bytedance.TraeCN`), which is a different edition. The Trae CN files were removed from this branch rather than silently substituting the Chinese edition.
- The old international Trae implementation has material issues: it downloads a moving URL and extracts it directly in CI without a pinned SHA-256/size, uses `--no-sandbox`, and grants unrestricted home access. It must be redesigned against the international vendor feed; it is not being migrated unchanged.
- Cursor still requests unrestricted `--filesystem=home` and Secret Service access. Home access remains a documented high-risk exception pending functional tests of narrower access.

## Current decision

Cursor is imported as an **unapproved, unpublished candidate**. Repackaging is permitted under review. Remaining blockers include unrestricted home access, a real vendor-payload install/launch test, runtime verification that Cursor's built-in updater is disabled, independent verification of the current pinned payload hashes, and a separate secure migration design for the international Trae app.
