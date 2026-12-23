# Family TV

[![Build and regression checks](https://github.com/DarkCodexUser999/family-tv/actions/workflows/checks.yml/badge.svg)](https://github.com/DarkCodexUser999/family-tv/actions/workflows/checks.yml)

A lightweight, family-oriented Fire TV launcher and Flutter companion remote, designed around an older Fire TV Stick and a small living-room television.

**Status: [v0.4.0-rc.1 unverified prerelease](https://github.com/DarkCodexUser999/family-tv/releases/tag/v0.4.0-rc.1).** The launcher is usable as a normal app. It is not a proven Amazon Home replacement, and the companion remote is not a system-wide remote. See [known limitations and test results](docs/TESTING.md) before installing.

## At a glance

| Component | Baseline |
|---|---|
| TV launcher | Fire TV Stick 2nd Gen; Fire OS 5.2.9.5; Android 5.1 / API 22 |
| Hardware tested | 32-bit ARM, approximately 1 GB RAM; limited free memory |
| Phone remote | Android 8.0 / API 26 or newer; broader device coverage remains unverified |
| Implementation | Java, native Android Views; no Compose or native libraries; pinned NanoHTTPD transport |
| Connectivity | Default-off HTTPS pairing/discovery; Pinned WSS controls plus cached app browsing/launches inside Family TV |
| Build | JDK 17, Android SDK 36, Build Tools 35.0.0; direct shell build |

## What is new in 0.4.0-rc.1

- The home screen draws from its last saved layout first, then checks installed apps.
- Arrange apps with the TV remote: hold OK or press Menu on a tile to move or hide it.
- "Hidden apps" and an optional "Open after restart" in Family TV settings.
- Pairing compares a short security code instead of typing 64 characters.
- The TV uses a stable port, and the phone looks for a TV whose address changed.

Checked on an Android 5.1 emulator, not yet on a Fire TV. No speed gain has been measured.
See the [current plan](docs/CLAUDE_PLAN.md), [setup guide](docs/SETUP.md) and
[release notes](docs/RELEASE.md).

## Screenshots

The two captures below are from the second-generation Fire TV Stick during the November 10 row-navigation test. They show the launcher build that ran that day. They are historical captures, not proof of the current prerelease.

| First row with Netflix focused | Second row after pressing Down |
|---|---|
| ![Fire TV first row showing Netflix, Prime Video, YouTube and JioHotstar](docs/media/fire-tv-row-1.png) | ![Fire TV second row showing Apps, Downloader, Internet and a moon tile](docs/media/fire-tv-row-2.png) |

The phone remote also has a [Flutter host render](docs/media/day5-remote-host-render.png) from its widget test.

### Current companion: labeled host-render tour

Actual Flutter widgets with **simulated TV data**; this is a slideshow, not a
phone/TV recording. See [reproduction and acceptance limits](docs/RELEASE.md).

![Companion host-rendered screen tour with simulated TV](docs/media/companion-host-tour.gif)

## What it does

- Discovers installed apps through `LEANBACK_LAUNCHER`, falling back to `LAUNCHER` activities.
- Opens installed apps without clearing their data or replacing their accounts.
- Presents banner-based tiles in configurable rows with D-pad navigation, per-row selection memory and saved last-app focus (latest focus changes await TV verification).
- Uses pre-rendered artwork, a reusable small backdrop cache, clear focus outlines and simple scale/translation/alpha effects.
- Supports local tile and backdrop overrides, with generated artwork as a fallback.
- Hides unwanted tiles through an editable asset list without uninstalling their packages.
- Supports per-app task flags rather than forcing one launch strategy on every app.
- Includes legacy Android companion source and Flutter Android/iOS source; The Flutter companion provides the foreground-only pad, editing, artwork and status screens. The TV accepts only the opt-in HTTPS/WSS companion.

## What it does not promise

- The physical HOME button opens Amazon Home. The launcher has no accessibility service. Restore can still clean up earlier experimental installs.
- BACK is controlled partly by the launched app. A single press does not consistently return to Family TV.
- The optional in-process server supports pairing, foreground controls and authenticated configuration/artwork endpoints. It cannot navigate Netflix, YouTube or other apps system-wide.
- Volume/mute buttons are disabled. TV power and IR volume control are not implemented.
- No bundled streaming apps, subscription access, account bypass, content scraping or app-data migration.
- No proven frame-time or speed advantage over Amazon Home.

## Start here

1. Read [setup, build and installation](docs/SETUP.md).
2. Customize [rows, hidden tiles and artwork](docs/CONFIGURATION.md).
3. Review [architecture and pairing](docs/ARCHITECTURE.md).
4. Check [development history and device observations](docs/TESTING.md).
5. See [automated checks](docs/CI.md) for build and regression results.
6. Use [restore instructions](docs/SETUP.md#restore-and-uninstall) if you want to remove Family TV.

## Repository layout

```text
launcher/          TV activity, app catalog, artwork, local remote server
remote/            Legacy native Android phone companion
mobile/            Flutter pairing, pad, searchable apps and TV row editor
protocol/          Versioned contracts, fixtures and security notes
shared/            HMAC challenge-response protocol
launcher/src/main/assets/
  rows.json        Row membership
  hidden-apps.txt  Launcher-only exclusions
  own-task-apps.txt  Per-app task strategy
build-launcher.sh  Direct build and development signing
restore.sh         Remove Family TV Home handling / uninstall Family TV
phase-2-launch-audit.md  Earlier, historical device trials
docs/              Setup, design, configuration and verification notes
```

## Development principles

Keep API 22 compatibility and memory use in mind. Do not disable Amazon launcher, Settings, System UI, Bluetooth or input packages. Do not clear streaming-app data to diagnose navigation. Make changes reversible, preserve user configuration, and validate using physical-style D-pad/OK events as well as activity inspection.

The project intentionally keeps SDKs, signing keys, APKs, device logs and local backups outside version control. A public repository does not contain the original developer's signing key or device configuration.

## References and ownership

The project brief used FireFrame, dumbtv, firedtvlauncher, FTVLaunchX, tvOS-Launcher, AerioTV-Android and Debrify as launcher/design research references. See [reference notes](docs/REFERENCES.md). These are independent projects; this repository does not claim affiliation with Apple, Amazon or streaming providers. App logos/banners are loaded from installed packages at runtime and belong to their respective owners.

**License:** no redistribution license has been selected for this repository yet. Public source visibility is not an open-source license. Do not assume referenced projects share one license or that their code can be copied here without review.

## Movie and series artwork

Family TV reads the optional TMDB credential from `/sdcard/FamilyTV/tmdb_key.txt` on the stick. Supply a TMDB API key or API Read Access Token there. Keep this file off GitHub. The launcher resolves streaming providers for India and downloads artwork in the background. Local package artwork overrides take priority. A tinted dark gradient covers missing artwork.

This product uses the TMDB API but is not endorsed or certified by TMDB.
