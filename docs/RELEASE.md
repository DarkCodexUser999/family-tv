# Family TV Remote — v0.4.0-rc.1 (UNVERIFIED prerelease)

This is a development prerelease, not stable v1.0 or device-certified software.
The release tag covers the monorepo; component versions are intentionally distinct:
TV launcher `0.10-rc.1` / code 10, Flutter phone `0.4.0-rc.1` / code 6.
The legacy `/remote` APK is incompatible with this protocol and is not distributed.

## New since 0.3.0-rc.1

The home screen draws from its saved layout before reading the app list; apps can be
moved or hidden with the TV remote; optional "Open after restart"; TV and phone tile
caches no longer delete each other; the top picture loads after the selection rests.
Pairing compares a short security code, the server keeps a stable port, the phone
looks for a moved TV, and the reply timeout is 1.5 s. The phone APK is now a release
build rather than a debug build, so it is much smaller and starts faster.

**None of this has been run on a Fire TV or a physical phone.** The launcher was checked
on an Android 5.1 emulator; the phone app's network code paired with it through a test
build that skips the Wi-Fi check. A phone paired with 0.3.0-rc.1 may need to be paired
again once.

## Included

Default-off authenticated LAN HTTPS/WSS; TV PIN/certificate confirmation; per-phone
secure pairing; foreground Family TV pad; installed-app browsing/launch requests;
revision-safe row/hidden-app edits; bounded atomic artwork uploads and reset;
phone-owned TMDB artwork; cached connection/capability/job status.

The phone cannot inject keys into other apps or take over physical Amazon Home.
TV power, IR volume/mute, subscriptions, sign-in and DRM are not provided. App BACK
behavior varies; keep the physical remote. Existing streaming accounts/data are
not reset or migrated. Sony LIV remains in the configured hidden policy.

## Install, update and migration

Read [SETUP.md](SETUP.md) first. Verify the published SHA256SUMS and APK signature,
package, SDK and versions before installing. Hashes prove download consistency,
not that development signing makes a stable or independently audited release.

Development APKs use the existing local development certificates; CI creates
its own disposable keys and is not an update source for existing installations.
Compare certificate digests against your installed-build APKs. Stop on a signing
mismatch; do not uninstall/clear data to force an update. Updating the same package
with a compatible certificate retains its private state; verify this on devices.
Legacy native-phone pairings do not migrate to the Flutter phone. Each family
phone must pair independently; TV stores token hashes, not retrievable tokens.

Normal rollback may reject a lower versionCode; do not force downgrade or data
loss. Disable Remote access to stop the listener. Revoke all phones to invalidate
TV access, then pair chosen phones again. Forgetting only the phone record does
not revoke it at the TV. [Restore script](../restore.sh) remains unchanged.

## Acceptance matrix

| Gate | Evidence / status |
|---|---|
| Java, protocol, auth, restore/config host checks | Required host gate; recorded in progress/CI |
| Flutter analyzer, widgets and real Dart/Java TLS/WSS | Required host/CI gate |
| Android APK builds, SDK/version and signatures | Required for downloadable APKs |
| iOS simulator compilation | CI gate; no installable iPhone IPA supplied |
| Physical TV/Android/iPhone pairing, permissions and secure storage | **UNVERIFIED** |
| Streaming-app foreground, login continuity, playback and BACK | **UNVERIFIED on current candidate** |
| Server OFF/ON PSS, focus/launch latency, leak/long-session checks | **UNVERIFIED** |
| Live owner-key TMDB results and artwork/codec on Fire OS | **UNVERIFIED** |
| Crash/power-loss replacement and physical reset/revoke/restart | **UNVERIFIED** |

Historical TV screenshots are historical. New phone captures and GIF are actual
Flutter host renders with simulated TV data, not device recordings or proof of LAN
operation. No secret, PIN or live provider key is included in the media.

## Reproduce the host demo

Mount the SSD-backed tools image, then run:

```sh
FAMILYTV_RELEASE_RENDER="$PWD/docs/media" sh scripts/flutter.sh test test/release_preview_test.dart
swift scripts/make-host-demo.swift docs/media/companion-host-tour.gif \
  docs/media/companion-remote-host.png docs/media/companion-apps-host.png \
  docs/media/companion-status-host.png
```

On the storage-constrained Mac, pass `-module-cache-path` pointing to an SSD folder
to Swift. The GIF is a screen slideshow, not a recorded interaction sequence.

## Release gate

Keep this release marked prerelease until all physical gates pass. Do not tag
v1.0.0 or claim a speed advantage from build/widget evidence. Current CI results,
publication hashes and download-verification evidence are linked from
[PROGRESS.md](PROGRESS.md) and the public project board.

## Published candidate — 2026-12-23

[v0.4.0-rc.1 prerelease and APK downloads](https://github.com/DarkCodexUser999/family-tv/releases/tag/v0.4.0-rc.1).
Tag/source: `79df39129615781fb23a8f6ae769b290e9e126a9`.
[All CI jobs passed](https://github.com/DarkCodexUser999/family-tv/actions/runs/51300699055) on that commit.

Before upload, both APKs passed the package, SDK, version, size, SHA-256 and signer
checks of `verify-release.py`, with the same certificates as 0.3.0-rc.1. After upload,
the SHA-256 digests GitHub reports for all four assets matched the local files; the
assets were not downloaded again. The files are kept under
`FireTvRemote/tools/releases/v0.4.0-rc.1/`. `package-release.py` cannot finish on that
ExFAT drive (no atomic no-replace rename): package into an APFS folder, then copy.

## Published candidate and download verification — 2026-11-30

[Public prerelease and APK downloads](https://github.com/DarkCodexUser999/family-tv/releases/tag/v0.3.0-rc.1).
Tag/source: `3b412aeeb99194fff6c4bac7e2ff8d46e5066c34`.
[All three CI jobs passed](https://github.com/DarkCodexUser999/family-tv/actions/runs/46431313305):
Java/native APKs, Flutter analyzer/tests/real Java interop/phone APK and unsigned
iOS simulator compilation. ARM macOS runner capacity canceled an earlier queued
job; the runner-only Intel correction retained the build gate. APK application
inputs were verified unchanged across that correction; no rebuild was invented.

Both local APKs and freshly downloaded public assets passed package, SDK, version,
size, SHA-256 and signature verification. Public certificate digests matched the
previous local APKs. Private signing keys were neither uploaded nor committed.
Dependency notices were confirmed inside both APKs. These checks do not establish
physical installation compatibility with an unknown installed-build certificate.

From a clean checkout of this release tag, download the four assets into a new
folder and run (JDK 17 and Android Build Tools 35.0.0 required):

```sh
gh release download v0.3.0-rc.1 --repo DarkCodexUser999/family-tv --dir /PATH/TO/NEW_DOWNLOAD_FOLDER
python3 scripts/verify-release.py /PATH/TO/NEW_DOWNLOAD_FOLDER --android-sdk "$ANDROID_HOME"
```

The verifier never installs anything. It rejects missing/truncated/changed files,
unsafe names, duplicate/legacy packages, incorrect SDK/versions/signing metadata,
invalid checksum lists and a falsely stable manifest. Six fixture tests run in
`tests/check-all.sh`. Match the checkout/tag when checking older releases.
Local builds, release staging and verified downloads remain on ExSSD under
`FireTvRemote/tools/releases/v0.3.0-rc.1/`. iOS simulator compilation is not an IPA.
The known nsd_android Kotlin-plugin forward-compatibility warning is not a build
failure; review a compatible pinned update in the remaining-work plan.
