# FlatPark upstream source and local security deltas

## Pinned source

- Repository: https://github.com/flatpark/flatpark
- Commit: `9371fe8947b54554440be5a0d32dcb356a7f3fa2`
- Commit URL: https://github.com/flatpark/flatpark/commit/9371fe8947b54554440be5a0d32dcb356a7f3fa2

Application packaging files in this repository are imported from that immutable revision, then reviewed and selectively hardened. The upstream commit is the source baseline; it is not a trust decision and it is not a source of prebuilt application payloads.

## Application source mapping

| Local app | FlatPark source directory | Local treatment |
|---|---|---|
| `apps/com.cursor.Cursor/` | `registry/co.anysphere.cursor/` | Retains the FlatPark manifest/extra-data design. Adapts the app ID to the existing local OSTree ref and removes the host-command bridge. |
| `apps/com.qoder.ide/` | `registry/com.qoder.ide/` | Retains the FlatPark manifest/extra-data design and official Qoder DEB source. Adds strict archive extraction and update URL validation. |
| `apps/_shared/sdk-extension-launcher.sh` | `registry/_shared/sdk-extension-launcher.sh` | Shared launcher helper imported from the pinned source. |
| `apps/_shared/extract-data-tar.py` | No direct upstream equivalent | Local security helper. Validates the complete Debian data archive before extraction and rejects unsafe paths, links, duplicate entries and special files. |

The application metadata, desktop integration, wrappers, update resolvers, descriptors and Flatpak manifests are maintained alongside each app under `apps/<id>/`. Their upstream counterparts are in the mapped FlatPark directory at the pinned commit.

## Deliberate local deltas

These differences are intentional and must not be overwritten by a blind upstream sync:

1. **Cursor application ID:** FlatPark uses `co.anysphere.cursor`; this repository keeps `com.cursor.Cursor` to preserve its existing app ref and intended in-place update path.
2. **Cursor host-command integration removed:** the upstream Cursor package includes `--talk-name=org.freedesktop.Flatpak`, host-command shim scripts and host forwarding. The local package removes these because they allow app processes to invoke arbitrary host commands with the logged-in user's privileges.
3. **Archive extraction hardened:** upstream `apply_extra.sh` pipelines the Debian data member directly into `bsdtar`. Local scripts select exactly one `data.tar*` member, stage it, and pass it through the shared validating extractor before moving the application tree into place. This is a security hardening delta, not a replacement packaging design.
4. **Update resolvers hardened:** local resolvers enforce HTTPS, explicit vendor host allowlists and bounded network timeouts. These changes protect the automated payload-pin update path.
5. **Local catalog/policy metadata:** the `allowed_download_hosts`, `allowed_update_api_hosts` and documented dangerous-permission fields support this repository's independent validation and update controls.

Every future import or update must compare the changed files against the pinned or newly reviewed FlatPark revision. Review the upstream diff and the local delta separately. Never replace local security hardening merely to make a file byte-identical to upstream.

## What remains project-owned

The following are intentionally not copied wholesale from FlatPark because this repository has a different trust boundary and publication model:

- `scripts/build-apps.sh`: builds all reviewed local manifests into one unsigned staging OSTree repository. It does not receive the publication signing key.
- `scripts/update-apps.py`: accepts only allowlisted vendor payload metadata changes, downloads and hashes the vendor payload, tests the app extraction script, and leaves changes for review.
- `scripts/validate-apps.py` and the test scripts: enforce this repository's app policy and extraction tests.
- `.github/workflows/*`: run validation/build without signing secrets, then pass the build artifact to a separate protected signing and publication job.

FlatPark's own `scripts/build/build-app.sh` is not copied verbatim: it depends on FlatPark's registry/configuration helpers and signing model, and signs during each app build. This project deliberately keeps signing isolated in the protected publisher job. Reusing FlatPark's app manifests and packaging files does not require importing its entire CI and signing architecture.

## WorkBuddy domestic edition

The pinned upstream source contains `registry/com.tencent.WorkBuddy/`. It is not yet imported into the local app catalog. Its current packaging/update path remains under review: the archive extraction pipeline needs the same hardening, and the domestic update API's reported version and changelog version have not yet been reconciled. Do not add it to the build until those review gates are resolved.

## Required update procedure

1. Select and record a specific FlatPark commit SHA; do not use a moving branch as the source baseline.
2. Compare the complete app directory and every referenced shared helper at that commit.
3. Import the upstream changes into the local app directory.
4. Reapply only the documented local deltas above, updating this record when a delta changes.
5. Review new permissions, commands, network hosts, updater behavior and archive handling.
6. Run descriptor/manifest validation, archive adversarial tests, the real `apply_extra.sh` fixture, ShellCheck, AppStream validation and a clean Flatpak build.
7. Keep the vendor payload as `extra-data`: the build must download it from the approved vendor source and verify the pinned digest and size. Never substitute FlatPark's published build artifact.
