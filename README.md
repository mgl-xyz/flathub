# mgl-xyz Flatpak Remote

`mgl-xyz/flathub` is the single source repository and hosted Flatpak remote for applications maintained by mgl-xyz.

`mgl-xyz/flathub` 同时承担应用维护源仓库和统一 Flatpak 远程仓库的职责。应用构建、验证、签名和发布由本仓库集中管理。

## Add the remote / 添加远程仓库

```bash
flatpak remote-add --user --if-not-exists mgl-xyz \
  https://mgl-xyz.github.io/flathub/flathub.flatpakrepo
```

## Install applications / 安装应用

After adding the remote, install an application by its Flatpak application ID:

```bash
flatpak install --user mgl-xyz <app-id>
```

The published catalog is the authoritative list of applications. An app is not available until its source review, payload pinning, build, installation tests and signed publication have all succeeded.

## Repository layout / 仓库结构

- `apps/<app-id>/`: application descriptor, Flatpak manifest, updater, launcher, extraction helpers, desktop metadata and provenance record.
- `scripts/`: shared validation, build, test and publication helpers.
- `.github/workflows/`: unprivileged PR validation, one main-branch build job, and one reusable signed Pages publisher.
- `repo/`: generated OSTree repository content. Do not edit generated objects by hand.
- `site/`: GitHub Pages landing page.

## Security and update policy / 安全与更新策略

- Vendor application binaries remain hosted by the vendor and are installed through pinned Flatpak `extra-data` sources where practical.
- Repackaging is allowed only after review. It may adapt desktop integration and disable vendor self-updaters so application updates are controlled by this Flatpak remote.
- Every payload must have a pinned URL, SHA-256 and exact size. A locally computed hash is an integrity pin, not independent proof of vendor authorship.
- Every script, archive extraction step, launcher, permission and update endpoint is reviewed.
- Broad filesystem, host-command and credential permissions require explicit justification.
- Pull-request validation builds every declared app without signing or deployment secrets. The main-branch build job also has no signing key: it uploads the complete OSTree repository as a short-lived artifact, then calls the single Pages publisher.
- The publisher runs in the `flatpak-production` GitHub Environment and receives the signing secrets only after the build job succeeds. Configure this environment with required reviewers, and configure main-branch protection to require reviewed PRs and the validation check; these repository settings are not created by workflow files.
- Required repository secrets: `FLATPAK_SIGN_PRIVATE_KEY_ASC` and `FLATPAK_SIGN_PW`. Missing signing credentials or signing failures block publication.
- The hosted OSTree repository must be GPG-signed. The publisher deploys the complete artifact once to `gh-pages`; app workflows do not deploy Pages independently.
- `update-apps.yml` checks vendor feeds twice daily and re-downloads all current payloads weekly to detect same-URL repacks. It follows only declared HTTPS hosts, computes SHA-256/size, runs each app's `apply_extra` in an offline no-capabilities sandbox, and opens a review-only PR only when metadata or bytes change. It never auto-merges or edits scripts/permissions.

See [Adding and Maintaining Applications](docs/ADDING-APPS.md), the [Cursor file-by-file import review](docs/CURSOR-FILE-REVIEW.md), the [Qoder file-by-file import review](docs/QODER-FILE-REVIEW.md), the [WorkBuddy domestic edition review](docs/WORKBUDDY-DOMESTIC-REVIEW.md), and the [Cursor / Trae security review](docs/SECURITY-REVIEW-CURSOR-TRAE.md).

## Maintenance status

Cursor is an imported but unapproved migration candidate. The existing international Trae package is under separate security review because FlatPark's available Trae CN entry is a different edition. Old standalone repositories remain untouched during migration and are not the publication authority for this shared remote.
