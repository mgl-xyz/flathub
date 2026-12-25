# WorkBuddy domestic edition: import decision

Review date: 2026-12-25

## Product identity and official feed

- Domestic Flatpak ID: com.tencent.WorkBuddy
- International edition ID: com.tencent.WorkBuddyAI — not interchangeable with the domestic edition.
- FlatPark source commit reviewed: 9371fe8947b54554440be5a0d32dcb356a7f3fa2
- Official update API: https://copilot.tencent.com/v2/update?platform=workbuddy-linux-x64-deb
- The official API currently returns a Linux DEB URL on download.codebuddy.cn and a vendor-supplied sha256hash.
- The resolver in the FlatPark entry rewrites the official download URL to a Tencent COS acceleration hostname. That rewrite is not required by the official API response and needs separate justification; prefer the vendor-returned URL and verify its vendor SHA-256 against downloaded bytes.

## Security and packaging findings

1. The application has an in-app updater. Official WorkBuddy documentation describes a Settings/About “Check for updates” flow that downloads an update and restarts the application. The Linux UOS/Kylin guides route updates through the system application store.
2. FlatPark's domestic WorkBuddy wrapper does not pass --disable-updates or another verified update-disable setting. Therefore its current packaging does not establish that updates are controlled exclusively by this Flatpak remote.
3. The FlatPark apply_extra.sh uses an unchecked bsdtar pipeline. It must be replaced with the shared pre-validating Debian extractor and tested against the actual package.
4. The package grants only its declared WorkBuddy data directories rather than the whole home directory, which is narrower than the IDE packages. It also requests network, IPC, display, audio, notifications, Secret Service and StatusNotifierWatcher access; each needs to remain justified.
5. The official API response observed during this review reported Linux DEB version 5.11.8.45417984, while the official changelog listed a newer desktop release 5.14.0 dated 2026-12-23. This may be a Linux-channel lag, but the version discrepancy must be understood before importing.
6. The official API supplies sha256hash; any updater must compare the downloaded bytes against this vendor-provided hash as well as computing its own SHA-256 and size.

## Decision

**Do not import WorkBuddy domestic yet.** It is not rejected merely because it is a repackaged DEB. The blocker is that the current FlatPark wrapper does not disable the documented in-app update path, and there is no verified local suppression mechanism yet.

Reconsider after:
- a reliable, tested way to disable the app's in-app update/check/download flow is identified;
- the official API's Linux version and vendor checksum are used directly and verified;
- the COS URL rewrite is removed or independently justified;
- apply_extra is hardened with the shared extractor and actual payload tests;
- the app's permissions and update behavior pass review.

No WorkBuddy files are imported into the application catalog in this branch.
