# Qoder FlatPark import: file-by-file review

Review date: 2026-12-25

## Source and vendor provenance

- FlatPark repository: https://github.com/flatpark/flatpark
- Pinned commit: 9371fe8947b54554440be5a0d32dcb356a7f3fa2
- Upstream app directory: registry/com.qoder.ide/
- Flatpak ID: com.qoder.ide (retained unchanged)
- Vendor: Alibaba Cloud / Qoder
- Official Linux guide: https://docs.qoder.com/qoder/install-linux
- Official download page: https://qoder.com/download
- Official payload URL pattern: https://download.qoder.com/release/<version>/qoder-ide_amd64.deb
- Imported version: 1.39.0, x86_64 only
- Imported SHA-256: 3d7dcb64bbaf9bbc67b419bfffe87eeca86d717a424a71fef017fb5d53bc33fa
- Imported size: 185708644 bytes

The official Qoder guide documents Linux DEB/RPM packages. The FlatPark entry repackages the official vendor DEB as Flatpak extra-data; it does not build Qoder from source.

## File-by-file disposition

| Local file | Source | Review |
|---|---|---|
| flatpark.yml | FlatPark descriptor | Retained com.qoder.ide; added exact download and update API host allowlists; retained the documented home-directory and Secret Service risk declarations. |
| com.qoder.ide.yml | FlatPark manifest | Retained Freedesktop SDK 26.08, Electron BaseApp 26.08, zypak and mise extension. Added shared safe extractor. Retained network, Wayland/X11, DRI, PulseAudio, notifications, Secret Service and home access. No host-command bridge or --no-sandbox grant is imported. |
| apply_extra.sh | FlatPark script | Replaced the unchecked bsdtar pipeline with exact single-member selection, staged extraction through the shared safe helper, and a strict executable path check under /usr/share/qoder-ide/. |
| extract-data-tar.py | Shared local helper | Pre-validates archive paths/types and uses Python's tarfile data filter; rejects traversal, absolute/duplicate paths, special files and escaping links; enforces entry-count and expanded-size limits. |
| resolve-update.sh | FlatPark resolver | Retained Qoder's version feed and version-pinned official download path. Removed API redirect following, restricted requests to HTTPS and added timeouts. Resolver hosts are checked against descriptor allowlists. |
| qoder-ide-wrapper | FlatPark wrapper | Retained zypak launch, Wayland hint, environment cleanup, mise extension setup and --disable-updates. The switch is intended to suppress Qoder's built-in updater, but its runtime effectiveness has not yet been verified. |
| Desktop, URL-handler, AppStream, MIME and PNG icon files | FlatPark app assets | Retained the upstream app ID, desktop actions, URL schemes, MIME definition, AppStream metadata and upstream icon. Changed support links to this repository and qualified the update-suppression claim. |
| PROVENANCE.md | New local record | Records source commit, upstream payload pins, permissions, local hardening and outstanding verification. |

## Verification status

- The app uses the official Qoder download host and the pinned FlatPark release metadata.
- The resolver is exercised in the shared CI dry-run; it does not download payloads during ordinary PR validation.
- The shared malicious-archive tests and synthetic .deb apply_extra tests cover the hardened extraction path, including quoted desktop Exec paths.
- The shared Flatpak build runner builds the Qoder manifest as part of CI.
- The imported SHA-256/size have not yet been independently recomputed from a fresh vendor download; the weekly pin verifier will do so after the update workflow is enabled.
- A real Qoder payload install, first launch, login, extension/terminal test and in-place upgrade test remain outstanding.
- Qoder's official documentation describes in-app update prompts. The wrapper passes --disable-updates, but we have not yet verified that the running application suppresses all update checks and downloads.
- --filesystem=home and Secret Service access remain explicit high-risk permissions.

This is a review candidate only; it is not approved for publication.
