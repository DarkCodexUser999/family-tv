# Setup, build and installation

## 1. Prepare storage and tools

The tested development host is macOS. Use an external SSD for the checkout, SDK and output if internal storage is limited. Keep the drive attached throughout builds.

Suggested layout:

```text
FamilyTVWorkspace/
  repo/                  this checkout
  tools/android-sdk/     Android SDK
  tools/android-user/    Android tool preferences
  tools/signing/         generated private development key (never commit)
```

Install JDK 17 and Android SDK Command-line Tools from their official distributions. Put the command-line tools under `tools/android-sdk/cmdline-tools/latest/` (with its `bin` and `lib` directories). Java must be available to `sdkmanager`.

From the workspace directory:

```sh
export JAVA_HOME="$(/usr/libexec/java_home -v 17)"
export ANDROID_HOME="$PWD/tools/android-sdk"
export ANDROID_USER_HOME="$PWD/tools/android-user"
export GRADLE_USER_HOME="$PWD/tools/gradle-cache"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"
"$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$ANDROID_HOME" \
  "platform-tools" "platforms;android-36" "build-tools;35.0.0"
```

Review and accept the SDK licenses when prompted. Tool downloads require internet; launcher artwork does not. JDK installation, macOS temporary files and application caches may still use internal storage. These environment variables do not guarantee zero internal writes.

## 2. Build

From the repository directory, with the environment above still set:

```sh
sh build-launcher.sh
sh build-launcher.sh remote
```

Outputs:

- `launcher/build/local/family-tv-debug.apk`
- `remote/build/local/family-tv-remote-debug.apk`

The direct script uses `javac`, `aapt2`, `d8`, `zipalign` and `apksigner`. Gradle project files are included, but no Gradle wrapper is bundled and the direct script is the documented device-tested build path. On non-macOS hosts set `JAVA_HOME` explicitly; that path has not been verified here.

The script generates a development signing key in the workspace's `tools/signing/` directory if absent. Its `android` password is a development default, not a production secret. Keep the key private and back it up securely. Updates require the same signing key. A different key produces an incompatible update; do not uninstall automatically to work around this, because uninstall removes Family TV's preferences and pairing records.

### Native build parity and release signing

Both native builds use JDK 17 with Java 8 source and class-file compatibility. The direct build uses `javac --release 8` and D8. The parity check compares Gradle and shell settings for application ID, compile/minimum/target SDK, version, Build Tools and Java level. After building both APKs, run `python3 tests/check-build-parity.py --apks` to check the packaged SDK and version fields, class-file versions and absence of Flutter assets or native libraries in the TV launcher.

Use the original private development key for updates on the existing stick. Compare the candidate APK's certificate SHA-256 digest against a known installed-build APK with `apksigner verify --print-certs`. CI uses an ephemeral development key. A future production distribution needs its own private signing credentials and an explicit installation or migration plan for devices running development builds. Keep passwords and signing keys outside Git.

The shipping build continues to use D8. A local API 22 R8 size probe used the same launcher classes and NanoHTTPD input, retained the manifest Activity and Service constructors, and disabled obfuscation and optimization. Shrinking reduced the uncompressed DEX from 188,164 to 161,124 bytes (14.4%). This measures code size only. Enabling R8 for distribution requires testing the shrunk APK on Fire OS, including app discovery, focus/launch, restore and TLS/WSS pairing.


## 3. Prepare the Fire TV

1. Verify the device model and Fire OS version under Settings → My Fire TV → About.
2. Locate Developer Options. On firmware that hides it, selecting the device name repeatedly under About may reveal it.
3. Enable ADB debugging. Keep the Mac and TV on the same trusted local network.
4. Read the TV's current IPv4 address from its Network page.

Use your device address, not an example address copied from a log:

```sh
TV_IP='REPLACE_WITH_TV_IP'
adb connect "$TV_IP:5555"
```

Approve the debugging prompt on your own TV, then run:

```sh
adb devices
adb -s "$TV_IP:5555" shell getprop ro.product.model
adb -s "$TV_IP:5555" shell getprop ro.build.version.sdk
adb -s "$TV_IP:5555" shell wm size
adb -s "$TV_IP:5555" shell wm density
adb -s "$TV_IP:5555" install -r launcher/build/local/family-tv-debug.apk
adb -s "$TV_IP:5555" shell am start -n app.firetvremote.launcher/.LauncherActivity
```

The APK installs alongside Amazon Home. The current launcher contains no accessibility takeover service and requires no secure-settings grant. Do not disable stock Home.

## 4. Current remote access status

Day 3 extends Day 2's OFF-by-default server with pairing and discovery. With Family TV open, press Menu/Options, enable **Remote access**, and open **Remote connection details** for the private HTTPS address, certificate fingerprint and discovery status. Compare and explicitly pin the displayed SHA-256 fingerprint in your developer client; never globally disable certificate validation.

Choose **Pair a phone** on TV. During the two-minute window, GET `/v1/info` includes `pairingSessionId`. POST `/v1/pair` with `Content-Type: application/json` and a correctly calculated Content-Length (1–1024 UTF-8 bytes):

```json
{"sessionId":"COPY_FROM_INFO","pin":"COPY_TV_PIN","deviceName":"My phone"}
```

The example contains placeholders, not working credentials. Pairing returns a deviceId and one-time plaintext token; phone software must keep it in secure storage. Protected requests use `Authorization: Bearer <token>` over pinned TLS. Tokens must never enter URLs, Git, screenshots or logs. The TV stores only hashes. Five failed guesses close the window; reopening does not reset address throttling. At most eight phones can be paired. Use **Revoke all phone access** and confirm to remove tokens; re-pair the phones you want to keep. No per-phone management UI exists yet.

Discovery uses `_familytv._tcp.` and the HTTPS port (48322, or a free one if that is taken), with no advertised secrets. If unavailable, manually enter the address shown on TV. Switching access OFF stops the service/listener and requests discovery removal. Physical Fire OS discovery/TLS/shutdown acceptance is pending.

The Flutter remote uses authenticated HTTPS/WSS for foreground navigation. The legacy native phone APK remains buildable. Family TV settings can erase its saved pairings with **Forget legacy phones**. See the [companion implementation review](DAY_5_REVIEW.md) for tests and physical-device acceptance.

## 5. Configure and verify

Edit asset files as described in [configuration](CONFIGURATION.md), rebuild, and install with `-r`. Existing streaming-app data is untouched. New packages are discovered on launcher startup; simply resuming an existing activity may not refresh the catalog.

A minimal navigation check:

```sh
adb -s "$TV_IP:5555" shell input keyevent 22
adb -s "$TV_IP:5555" shell input keyevent 23
adb -s "$TV_IP:5555" shell dumpsys activity activities
adb -s "$TV_IP:5555" shell input keyevent 4
adb -s "$TV_IP:5555" shell dumpsys activity activities
```

RIGHT is 22, OK is 23, BACK is 4. Verify the foreground package, not just that an intent was sent. Do not infer account login or playback success from activity names.

## Restore and uninstall

Set `ADB` when platform-tools is not in the original sibling `platform-tools` directory:

```sh
ADB="$ANDROID_HOME/platform-tools/adb" sh restore.sh "$TV_IP:5555" --home-only
```

This removes Family TV's accessibility entry and revokes its secure-settings grant if detected, while keeping the app installed. It is intended to preserve other accessibility services.

To also uninstall Family TV (which removes its pairing records/preferences):

```sh
ADB="$ANDROID_HOME/platform-tools/adb" sh restore.sh "$TV_IP:5555"
```

Neither command uninstalls streaming apps. The phone companion can be removed through the phone's app settings. Local artwork under `/sdcard/FamilyTV/` is not removed by the script.

## Troubleshooting

| Symptom | Check |
|---|---|
| ADB unauthorized | Accept the debugging prompt on the TV |
| ADB cannot connect | Current IP, shared network, debugging enabled, network isolation |
| App absent | Installed activity categories, hidden list, full launcher restart |
| App asks for login | The installed app's own account state; launcher does not supply credentials |
| BACK stays inside app | App-specific navigation; universal interception is not implemented |
| HOME opens Amazon Home | Expected on the tested firmware |
| Legacy phone cannot connect | Use the Flutter HTTPS/WSS companion. The launcher no longer hosts the legacy TCP server. |
| APK signature mismatch | Use the original private signing key; do not clear data as a shortcut |

## Remote build toolchain — Day 1

GitHub CLI 2.104.0 is installed under the external workspace's `tools/github-cli/`. Flutter 3.50.0 / Dart 3.14.0 bootstrap passed; stable checkout is pinned at `ab2912035e160d9cad6306df307576da6128ebdb`; analytics are disabled and evidence is tracked in PROGRESS.md. That was the Day 1 baseline; `/mobile` now contains the Flutter pairing, pad and app grid. Current build/test commands are in WEEK_1_ALPHA.md.

The workspace SSD is ExFAT. Flutter's macOS hard-link startup lock does not work directly on ExFAT. An SSD-backed 16 GiB-capacity sparse APFS image (`tools/flutter-tools.sparseimage`, grows with use) stores the tool checkout; mount it at `/Volumes/FamilyTVTools` with `hdiutil attach` before using it. Its backing data stays on ExSSD. This does not reformat the drive. Some macOS preferences and temporary files can still use internal storage. Detach the image before ejecting the SSD.

Protocol validators live in the workspace's `tools/protocol-venv/`. Reproduce with Python 3 and `pip install -r protocol/requirements-dev.txt` inside an SSD-hosted virtual environment. Requirements are development tooling only, never shipped in the launcher. GitHub CLI commands use existing credentials only via a process environment, without committing or writing a token to this repository. Daily issue: https://github.com/DarkCodexUser999/family-tv/issues/1.

## Current Flutter Android/iOS companion

Use `/mobile`; the buildable legacy `/remote` APK is incompatible with HTTPS/WSS.
The launcher needs API 22; the phone needs Android 8/API 26+. iOS targets 15+
and has simulator compilation evidence, not physical iPhone acceptance.

### Install or update on Android

1. Build the TV with `sh build-launcher.sh` and the phone with
   `sh scripts/build-mobile.sh` (mount FamilyTVTools first on this Mac).
2. Verify candidate APK signatures and compare their certificate digests with
   previously installed-build APKs. Use the same private development keys to
   preserve update compatibility. Release/CI keys are not interchangeable.
3. Install the TV APK as shown above; copy `mobile/build/app/outputs/flutter-apk/app-release.apk`
   to your own phone and approve installation from that source. Alternatively,
   select the phone's own ADB serial and run `adb -s PHONE_SERIAL install -r PATH_TO_PHONE_APK`.
   Never use the TV serial for the phone APK.
4. If Android reports an incompatible signing certificate, stop. Do not uninstall
   or clear data to force an update; export needed configuration and decide on
   migration separately. These instructions never reset streaming-app data.

### Pair once, then use it

1. Connect phone/TV to trusted home Wi-Fi; avoid guest/client-isolated networks.
2. Open Family TV → Menu/Options → enable Remote access (default OFF). Show
   Remote connection details and Pair a phone. Keep the physical remote nearby.
3. In the phone app discover Family TV, or enter the private address and port
   shown on TV (the port is 48322 unless another app holds it). Compare the
   16-character security code on both screens before confirming. Discovery alone
   is not identity verification.
4. Enter the fresh TV PIN. The phone saves its bearer token in device secure
   storage; each family phone pairs separately. Never photograph or publish PINs,
   tokens, private keys or TMDB credentials.
5. The pad controls foreground Family TV only. TV apps opens the installed-app
   grid; after launching another app, use the physical remote to return. Phone
   Home/Back do not inject keys into Netflix/YouTube or Amazon Home. Power/IR
   volume/mute are unsupported.
6. Edit rows/hidden apps in the app-grid tools. Hiding never uninstalls apps;
   read named confirmations, including default-hidden apps. Revision conflicts
   require reloading; unsaved changes are not silently forced onto another phone.
7. TV artwork selects an installed app, tile/backdrop, PNG/JPEG and crop. Upload
   uses authenticated staging then atomic replacement; interrupted staging keeps
   the old image. A lost final confirmation can be uncertain: inspect the TV before
   retrying. Reset removes the uploaded override; TV-local artwork still wins.
8. Optional movie artwork needs your own TMDB Read Access Token in phone secure
   storage, plus explicit phone-artwork enable on TV. Search/select a movie;
   a foreground phone downloads/uploads it. Every phone needs its own setup;
   no key is copied from another phone or read from the TV. Review TMDB credits.
9. Connection status is a snapshot of foreground/busy, supported capabilities,
   catalog revision and job state. Refresh manually; backgrounding cancels work.
   It is not a live memory/latency monitor or proof of playback/account status.

### iOS developer build

A Mac with Xcode, simulator SDK and the pinned Flutter SDK can run
`sh scripts/flutter.sh build ios --simulator --debug --no-codesign`.
A simulator build is not an installable iPhone IPA. For your own physical iPhone,
open `mobile/ios/Runner.xcworkspace`, select your signing team/device in Xcode,
and follow Apple's signing requirements. The project does not supply certificates
or promise free permanent distribution. Allow Local Network access when prompted;
Bonjour/manual-address fallback and Keychain behavior still need physical testing.

### Disconnect and recover safely

- Leaving the phone app cancels in-flight controls; it does not replay old input.
  Reopen/reconnect explicitly after network loss. A new TV address/port may need
  discovery again. Never bypass a changed certificate; compare it on the TV.
- Switching Remote access OFF on TV stops the listener. Revoke all phone access
  invalidates TV token records; re-pair only phones you want to keep. Forgetting
  a phone's saved connection alone is not revocation on TV.
- An older native phone client must be replaced with `/mobile`; its credentials
  do not migrate. Keep the physical remote and installed Amazon Home available.
- Use the restore/uninstall instructions above. Normal rollback must retain a
  matching signing certificate; do not assume a lower versionCode will install
  over a newer version. Never force an uninstall/data wipe to resolve this.

Full acceptance and release limitations: [release notes](RELEASE.md).
