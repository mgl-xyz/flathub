# Qoder provenance and review record

- FlatPark source repository: https://github.com/flatpark/flatpark
- Pinned source commit: `9371fe8947b54554440be5a0d32dcb356a7f3fa2`
- Upstream app ID: `com.qoder.ide` (retained locally)
- Vendor: Alibaba Cloud / Qoder
- Official Linux installation guide: https://docs.qoder.com/qoder/install-linux
- Official download page: https://qoder.com/download
- Upstream payload: `https://download.qoder.com/release/1.39.0/qoder-ide_amd64.deb`
- Imported payload SHA-256: `3d7dcb64bbaf9bbc67b419bfffe87eeca86d717a424a71fef017fb5d53bc33fa`
- Imported payload size: `185708644` bytes
- Declared architecture: x86_64 only (the upstream official page lists additional architectures, but this imported manifest only packages x86_64).

## Packaging changes

- Retained the official Debian payload as Flatpak `extra-data`; no vendor binary patch is applied.
- Added the shared safe Debian data archive extractor and hardened `apply_extra.sh` to select exactly one `data.tar`, pre-validate it, and require the executable to be under `/usr/share/qoder-ide/`.
- Retained the upstream zypak wrapper and `--disable-updates` switch. This switch is intended to suppress the vendor's in-app update path; its runtime effectiveness has not yet been verified.
- Added HTTPS update API and download host allowlists.
- Retained `--filesystem=home` and Secret Service access as documented high-risk permissions; no host-command bridge or `--no-sandbox` permission is imported.

## Verification status

- The official Qoder guide confirms Linux DEB/RPM distribution and documents in-app update prompts.
- The current FlatPark resolver pins a version-specific URL on the official `download.qoder.com` host.
- The imported SHA-256/size have not yet been independently recomputed from a fresh vendor download. The shared weekly verifier will re-download and compare them after the update workflow is enabled.
- The safe extraction helper and generic synthetic `.deb` tests are covered by the shared CI suite; a Qoder-specific synthetic desktop-entry fixture is still required.
- A real Qoder payload install, launch, login, extension/terminal test, in-place upgrade test and verification that `--disable-updates` suppresses the in-app updater remain outstanding.

This is a review candidate only; it is not approved for publication.
