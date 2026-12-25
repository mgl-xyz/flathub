# Adding and Maintaining Applications

This repository uses the FlatPark packaging model. The application files and packaging conventions are sourced from the corresponding FlatPark app implementation, reviewed, and then maintained here. We do not reimplement a separate packaging system for every application, and we do not blindly trust upstream changes.

The first imported candidate is Cursor, using the existing hosted application ID `com.cursor.Cursor`. FlatPark's upstream ID is `co.anysphere.cursor`; this repository adapts the ID to preserve the existing OSTree ref and installed-app upgrade path.

The existing international Trae package (`com.trae.app`) is not migrated yet. FlatPark's available Trae entry is the separate China edition (`com.bytedance.TraeCN`), so it must not be substituted for the international product.

These are migration decisions, not a permanent allowlist. Additional applications may be added by following this document.

## 1. Core principles

1. **One repository, many independent apps.** Each app has its own directory, Flatpak manifest, FlatPark descriptor, updater, extraction/launcher helpers, desktop integration and metadata. Shared CI and repository publication logic should be reused. `scripts/build-apps.sh` builds all declared manifests into one OSTree repository; `build-publish-apps.yml` uploads that repository as an artifact, then calls the single `publish-pages.yml` signer/deployer. The build job never receives signing keys.
2. **Follow the FlatPark implementation.** Start from the corresponding app directory and shared files in the official [FlatPark repository](https://github.com/flatpark/flatpark), including its manifest format, descriptor conventions, helper scripts and update workflow. Record the exact upstream commit or release used as the reference. Do not replace the model with an unrelated custom packaging design.
3. **Review before adopting.** Every imported or updated file must be inspected. Upstream presence is not proof of safety. Review scripts, commands, network destinations, archive handling, permissions, runtime requirements, build steps and workflow changes before use.
4. **Keep vendor application payloads upstream-hosted.** Prefer Flatpak `extra-data` so the user's Flatpak installation downloads the vendor payload from the declared upstream URL and verifies the pinned SHA-256 and size. Do not commit proprietary application binaries or silently mirror them into this repository.
5. **Separate provenance from integrity.** A locally calculated SHA-256 proves that a later download matches the reviewed bytes; by itself it does not prove that those bytes came from the vendor. Record and verify vendor signatures/checksums when available. If the vendor provides no independently verifiable signature or checksum, state that limitation explicitly in the app's provenance record.
6. **Least privilege by default.** Every `finish-args` permission must have a concrete functional reason. Dangerous permissions must be called out in the FlatPark descriptor and explained to users. Never copy broad permissions merely because another app uses them.
7. **No silent trust expansion.** A changed download host, redirect target, update API, signing identity, app ID, architecture, runtime, permission, script, workflow or shared build helper requires explicit review. An updater must fail closed when an unexpected value is returned.

## 2. Required per-app layout

Use the FlatPark registry layout as the reference. Keep one directory per canonical Flatpak application ID:

```text
apps/
  <app-id>/
    flatpark.yml
    <app-id>.yml
    apply_extra.sh
    resolve-update.sh
    <app-wrapper>
    <app-id>.desktop
    <app-id>.metainfo.xml
    <app-id>.<icon-extension>
    ...other files required by the upstream FlatPark implementation...
```

The exact filenames may follow the upstream app's established convention where FlatPark expects a specific name. Shared files should live in a common directory and be referenced rather than copied into every app directory.

Each app must provide:

- A FlatPark descriptor identifying the app, website, source/download page, manifest, branch, packaging mode and supported architectures.
- A valid Flatpak manifest using the upstream FlatPark packaging model.
- An update resolver that obtains release metadata from the vendor's official update mechanism.
- An extraction script for the declared payload format, if required by the app.
- A launcher/wrapper that starts the vendor application within the Flatpak runtime.
- Desktop entry, AppStream metainfo, icon and MIME/URL-handler integration where applicable.
- A provenance and review record (see section 7).

Do not invent a generic manifest schema that diverges from FlatPark. Keep the actual Flatpak YAML manifest and FlatPark descriptor distinct: they serve different purposes.

## 3. Adding a new application

For every new application, follow this sequence:

1. **Identify the official product.** Confirm the vendor, product website, official Linux download page, supported Linux formats and application identity. Third-party Flatpak packaging is acceptable as an integration reference, but the application payload must still come from a vendor-controlled official release channel. A repack is not automatically disqualified: it must be reviewed to determine exactly what is changed and why.
2. **Find its FlatPark implementation.** Locate the app by its Flatpak ID in FlatPark's `registry/<app-id>/` directory. Inspect its descriptor, manifest, scripts, metadata and any shared dependencies it references.
3. **Pin the reference.** Record the FlatPark repository URL and exact commit SHA used for the import. Do not base a security review on a moving `main` branch alone.
4. **Review every imported file.** Compare the source files with the pinned upstream revision. Understand every executable line, command, permission and network request. Review shared helper scripts too.
5. **Verify the vendor payload path.** Confirm the update API and final download URL are controlled by the vendor. Constrain hosts, schemes, paths and redirects. Reject unexpected hosts, file types, versions and architecture mismatches.
6. **Pin payload metadata.** The manifest must contain fixed URL, SHA-256 and byte size values for every architecture. Verify vendor-provided signatures/checksums when available; otherwise document that the hash is an integrity pin, not independent source authentication.
7. **Audit sandbox permissions.** Start with the smallest possible `finish-args`. Test portals and narrow filesystem access before considering broad home access or host-command access. Document every unavoidable exception.
8. **Build and test in isolation.** Validate the manifest, build each supported architecture, install from a clean test environment, launch the app, test update/install/uninstall behavior, and inspect the exported repository. Do not publish a partially tested app.
9. **Add it to the catalog and shared CI.** Register the app using the same discovery/build/test conventions as existing apps. Do not add a new bespoke publishing workflow unless a documented technical requirement makes reuse impossible.
10. **Review and publish.** The app is not eligible for publication until its source, scripts, permissions, tests and provenance record have been reviewed.

## 4. Update policy

Updates are divided into two categories.

### Payload-only updates

An automated update check may propose changes to the explicitly managed payload metadata only:

- Vendor version and release date.
- Official download URL for an already-approved host and path pattern.
- SHA-256 and exact byte size.
- Architecture-specific payload entries.

The updater must not rewrite or modify scripts, descriptors, permissions, runtime/base versions, build commands, workflow files, shared helpers, signing configuration or publication configuration. The manifest must mark the updater-owned source block with `# BEGIN MANAGED EXTRA-DATA` and `# END MANAGED EXTRA-DATA`; no other manifest content is updater-managed.

The scheduled `update-apps.yml` workflow runs `scripts/update-apps.py` twice daily and runs `--verify-current` weekly to detect payload changes behind an unchanged vendor URL. The updater validates the resolver's static HTTPS endpoints against `allowed_update_api_hosts` and `allowed_download_hosts`, then validates the response schema, version format, architecture mapping, URL scheme/host and filename. On a new payload it downloads each architecture, computes SHA-256 and exact size, and runs the app's `apply_extra.sh` in an offline uid-0/no-capabilities bubblewrap sandbox before writing pins. It changes only the managed `extra-data` block and the top AppStream release entry, then opens a review-only PR. It never auto-merges. Missing, malformed or unexpected values stop the update. Updates to the vendor payload remain distinct from packaging changes: changing an update endpoint or disabling auto-update behavior requires code review.

### Packaging or behavior updates

Changes to any executable script, wrapper, manifest logic, permission, runtime, shared helper, update endpoint, workflow or signing/publication behavior require a separate code review and the full test suite. Such changes must not be smuggled into a routine version bump.

All updates must retain a reviewable diff against the currently approved files and the pinned FlatPark reference. Do not automatically merge or publish an update solely because the upstream version increased.

## 5. Security requirements

### Download and supply-chain controls

- Use HTTPS and an explicit allowlist of vendor-controlled hosts and URL patterns.
- Validate redirects; the final URL must remain within the approved host policy.
- Pin SHA-256 and exact size for every architecture in the Flatpak `extra-data` source.
- Prefer vendor signatures or independently published checksums and verify them when available.
- Do not treat TLS, a version string, a release API response or a self-calculated hash as proof of vendor authorship.
- Never execute an updater response, downloaded metadata, archive contents or vendor payload during metadata resolution.
- Do not use floating URLs or unpinned remote sources in a release manifest.

### Script and archive controls

- Use strict shell error handling and quote variable expansions.
- Validate every archive member path and file type before extraction, then validate the expected application path before moving it into the app payload.
- Reject path traversal, absolute paths, duplicate entries, escaping symlinks/hardlinks and unexpected special files.
- Extract into an isolated staging directory and retain only the application tree and required launcher metadata.
- Do not preserve setuid/setgid bits or vendor ownership in the app payload.
- Do not run vendor install scripts, package maintainer scripts or arbitrary post-install hooks.
- Keep extraction offline and deterministic; it must not fetch additional code.
- Do not modify the vendor application payload except where the reviewed FlatPark integration explicitly requires it. Prefer disabling the vendor's self-update mechanism through supported launch flags or configuration so updates are delivered through this signed Flatpak remote. Document every change. Any binary patching, code injection, replacement executable or downloaded secondary payload requires a separate security review.

### Sandbox and runtime controls

- Do not use `--filesystem=host`, unrestricted device access, broad D-Bus ownership or host execution without a demonstrated requirement.
- Treat `--filesystem=home`, `--talk-name=org.freedesktop.Flatpak`, host-command bridges, SSH access and credential/keyring access as high-risk permissions.
- Explain why each high-risk permission is needed and what data or host capabilities it exposes.
- Keep the Electron/Chromium sandbox enabled. Do not add `--no-sandbox` as a workaround.
- Use supported Flatpak runtimes and pin runtime/base versions consistently with the reviewed upstream implementation.

### CI and publication controls

- Pull-request validation must not receive signing keys, deployment tokens or other publication secrets.
- Never check out or execute untrusted pull-request code in a privileged `pull_request_target` workflow.
- Grant each workflow job only the GitHub permissions it needs.
- Pin third-party GitHub Actions to reviewed immutable commit SHAs.
- Separate validation/build jobs from the privileged publication job.
- Only protected, reviewed branch revisions may access signing and deployment secrets.
- Signing keys must remain in GitHub Secrets or an equivalent protected secret store; never commit private keys or passphrases.
- A missing signing key or signing failure must fail publication. Do not silently publish an unsigned repository.
- The publication job must publish only the repository output produced by the validated build, not arbitrary workspace files.
- Keep the repository's existing OSTree/GPG signing trust chain intact. App-level payload hashes and repository-level OSTree signatures solve different problems; both are required.

## 6. Shared CI and repository behavior

The shared pipeline should discover app directories and process each app using its FlatPark descriptor and manifest. It should not contain app-specific URLs, versions or extraction logic.

For each app, the common pipeline should:

1. Validate the app ID, descriptor and manifest relationship.
2. Check that all referenced files exist and are within the app/shared directories.
3. Check architecture declarations and pinned `extra-data` metadata.
4. Run shell/YAML/static security checks.
5. Build the app for each declared architecture.
6. Test installation from a clean local repository and verify the app can be launched where practical.
7. Verify the generated OSTree repository and metadata.
8. Publish only after all required checks pass.

An app-specific exception must be explicit, documented, narrowly scoped and tested. Do not weaken validation for all applications to accommodate one app.

## 7. Provenance and review record

Every app must have a maintained record containing at least:

- Flatpak application ID and product name.
- Vendor name, official website and official download page.
- FlatPark source repository and exact reference commit SHA.
- Date and reviewer of the initial import/review.
- List of imported files and any local changes.
- Vendor update API or release metadata source.
- Approved download hosts and URL patterns.
- Payload format, supported architectures, version, URL, SHA-256 and size.
- Vendor signature/checksum verification method, or an explicit note that none is available.
- Flatpak runtime, SDK and Electron BaseApp versions where applicable.
- All sandbox permissions, especially high-risk permissions, and their reasons.
- Build/install/launch/update test results.
- Known limitations and unresolved risks.

When syncing changes from FlatPark, record the new upstream commit and review the complete diff. Do not overwrite local files blindly.

## 8. Definition of done

An app is considered integrated only when all of the following are true:

- [ ] Its official vendor identity and download source are documented.
- [ ] Its FlatPark reference commit is pinned.
- [ ] All imported and locally modified files have been reviewed.
- [ ] Its manifest and descriptor pass validation.
- [ ] All payload URLs, hashes, sizes and architectures are pinned and checked.
- [ ] Its updater rejects unexpected hosts and malformed responses.
- [ ] Its extraction and launcher scripts pass static checks and functional tests.
- [ ] Its sandbox permissions are minimized and documented.
- [ ] Clean installation and launch tests pass.
- [ ] Its provenance/review record is complete.
- [ ] Shared CI builds and validates it without exposing publication secrets.
- [ ] Publication uses the existing signed OSTree repository process.

Until these checks pass, the app must remain unpublished.
