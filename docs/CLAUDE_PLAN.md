# Family TV: architecture, problems and daily plan

Written 2026-12-23 from a review of the code Codex left. No project source was changed during the review.

## 1. The short truth

- **What you have:** a custom home screen (launcher) for your Fire TV Stick, plus a phone app.
- **Netflix, Prime and the other apps are not inside your APK.** They are installed separately. Your launcher only shows tiles and opens them.
- **The phone controls only Family TV.** Once Netflix or Prime is open, you need the physical remote. No volume, power, Back or Home.
- **There is no laptop remote.** The laptop is only used to build and install.
- **HOME on the physical remote still opens Amazon Home.** Family TV does not replace it.
- **The "slow TV" problem is not proven fixed.** Nothing was measured on your stick.
- **The hardware limit is real.** The stick is a Fire TV Stick 2nd Gen (1 GB RAM, Fire OS 5.2.9.5). A lighter launcher cannot make Netflix or Prime themselves run faster. The 20-year-old Samsung is only the screen.

## 2. Architecture

```
 Phone app (Flutter)                     Fire TV Stick (Java, API 22)
 ├ find TV (NSD)          HTTPS + WSS    ├ LauncherActivity   home screen, rows, focus
 ├ pair (PIN + cert)  ───────────────▶   │  ├ AppCatalog      installed apps → tiles
 ├ D-pad, open apps       home Wi-Fi     │  ├ TileArt, ArtCache, ArtworkLoader
 ├ edit rows / hidden                    │  └ TopShelf, TmdbShelf   pictures at the top
 └ upload artwork                        └ LanService (OFF by default)
                                            ├ Transport       web server
                                            ├ pairing, tokens, TLS certificate
                                            └ LauncherBridge  hands commands to the screen
```

| Folder | What it is | State |
|---|---|---|
| `launcher/` | TV app, 0.9-rc.1. Built by `build-launcher.sh` | Main product |
| `mobile/` | Phone app, 0.3.0-rc.1 (Android, iOS source) | iOS only compiled for simulator |
| `remote/`, `shared/` | Old first phone app | **Dead.** The TV no longer has its server |
| `protocol/` | Written description of the phone↔TV messages | Half-updated (see 3) |
| `tests/` | Checks that run on a computer with fake Android parts | Not device tests |
| `docs/` | Codex's plans and reviews | Parts are stale |

Outside `repo/`: `tools/` (31 GB, includes the **signing key** `tools/signing/family-tv-debug.jks`), and about 2.5 GB of old `batch*` and `review-day*` copies.

## 3. Where Codex stopped, and what I ran

Codex stopped halfway through "Day 16, finish the API contract". **Those changes are not committed**: 6 changed files and 5 new ones. They exist only on your SSD.

Run on a copy of the project:

| Check | Result |
|---|---|
| `tests/check-all.sh` | Pass |
| `build-launcher.sh` | APK builds and verifies (with a throwaway key) |
| `check-contract.sh`, then `check-protocol.py` | Pass, including 39 real responses |
| Release, packaging and CI-scope tests | Pass (29 tests) |
| `check-protocol.py` without `check-contract.sh` | **Fails.** CI does exactly this, so committing as is would break CI |
| Phone app analyze/tests | Not run (Flutter disk image not mounted) |
| iOS build | Not possible here (full Xcode not installed) |
| Anything on the TV or a phone | **Not done** |

I read the app and server source and the config. Tests, the large API description and old day notes I only skimmed. The bundled third-party file `NanoWSD.java` I did not review.

## 4. Claims that are wrong or unproven

| Claim or impression | Reality |
|---|---|
| Version 0.3.0 release, so it works | A prerelease. Every physical check in `RELEASE.md` says UNVERIFIED |
| Tests pass | They run on a computer with fake Android parts; some only search the source text |
| Lag is fixed | `FIX_LOG.md` says publishing does not prove it |
| `ARCHITECTURE.md` API list | Lists endpoints that do not exist (`/v1/actions`, `/v1/settings/tmdb`, `/v1/backdrops/refresh`, `/v1/pairings/{id}`) |
| Upload limit 4096×4096, backdrop 640×240 | Code checks 8 megapixels; backdrops are 1280×480 |
| `TESTING.md` "open work" | Old version numbers and old animation behaviour |
| About screen version | Hard-coded `0.1.0` (`pairing_screen.dart:117`) |
| "Release" phone APK | Signed with a debug key (`build.gradle.kts:37`) |

## 5. Problems, most important first

**Confirmed** means I can point to the code. **Suspected** needs the TV.

| # | Problem | How we fix it |
|---|---|---|
| P1 | Confirmed. The server takes a random port each time it starts (`Transport.java:36`), and the phone saves the old one. After a restart or IP change you must forget and pair again (a phone test expects this) | Fixed port; phone finds the TV again by its installation ID, keeping the certificate check |
| P2 | Confirmed. The server starts only when Family TV is opened, not after a reboot | Start on boot when Remote access is ON; test on Fire OS |
| P3 | Confirmed. Pairing needs you to type a 64-character fingerprint | Phone shows the fingerprint it received; you compare a part of it with the TV |
| P4 | Confirmed in code. With Remote access ON, TV tiles and phone thumbnails delete each other's saved picture (`TileArt.java:72`), so they are redrawn on every start | Delete only old files of the same size; add a test |
| P5 | Confirmed. Phone control stops at Family TV | See Day 12 |
| P6 | Confirmed. Rows and hidden apps can be changed only from the phone | Add a long-press menu on the TV |
| P7 | Suspected. Short timeouts (450 ms reply, 500 ms expiry) may drop commands on a slow stick | Measure real delay, then set limits |
| P8 | Suspected. Phone loads up to 64 icons one by one, each with a new secure connection; slow | Cache icons on the phone |
| P9 | Confirmed. A failed movie-picture fetch is not retried for 24 hours (`TmdbShelf.java:82`) | Record success, not attempt |
| P10 | Confirmed, low. The certificate lasts 5 years and is never renewed | Renew and ask to pair again |
| P11 | Project risk. Uncommitted work and the signing key are on one ExFAT SSD | Day 1 |
| P12 | Check. The default rows include old apps (for example JioCinema, since merged into JioHotstar). Many apps are also dropping Android 5 | Day 2: open each app and note which still play |

## 6. How we work each day

1. You say **"Day N"**. I read this file, then explain the goal in a few lines.
2. One goal per day, about 1–2 hours. A day is a session, not a date.
3. Fix, add a test, run the checks, show you the result, commit when you agree.
4. **Done** means seen working on your TV, when the change affects the TV.
5. Rules: keep API 22 and 1 GB RAM; do not disable Amazon Home or system apps; do not uninstall or clear data; do not change or publish the signing key or any tokens.

## 7. Daily plan

### Week 1: make it safe and find out what is true

| Day | Goal | You do | Done when |
|---|---|---|---|
| 1 | Save the work. Commit Codex's changes on a branch with the CI step fixed; back up the signing key | Choose a second place for the key (another drive) | Branch committed; key has two copies |
| 2 | Connect to the stick with ADB. Record the installed version, open every app, measure memory, start time and key delay with Remote OFF | Turn on ADB debugging; be near the TV; try Amazon's free Fire TV phone app | A written baseline |
| 3 | Decide direction (below) | Answer three questions | Plan adjusted |
| 4 | Install the current build over the old one (same key). Check focus, launch, Back, login, Remote ON/OFF | Use the physical remote and report | Pass/fail list, new measurements |

**Day 3 questions:** Is Family TV now faster than Amazon Home for your family? Do you need the phone remote at all if Amazon's app works? Would you rather replace the stick than tune it? If a new stick is likely, we skip stick-specific tuning (Days 5–6).

### Week 2: speed and daily comfort

| Day | Goal | Done when |
|---|---|---|
| 5 | Fix P4 (tile cache) | Second start reuses saved tiles |
| 6 | Fix the biggest delay found on Day 2 or 4 | Before/after numbers on the TV |
| 7 | Fixed port (first half of P1) | Still connected after TV restart |
| 8 | Phone finds the TV again (second half of P1) | Still connected after router gives a new IP |
| 9 | Easy pairing (P3) | A family member pairs without help |
| 10 | Start after reboot (P2) | Restart stick, phone connects, or we record that Fire OS blocks it |

### Week 3: control and editing

| Day | Goal | Done when |
|---|---|---|
| 11 | Timeouts and icon loading (P7, P8) | 100 key presses with no false disconnect |
| 12 | Control inside other apps (P5). Cheapest first: Amazon's phone app, plus a small laptop script using `adb` keys (works in all apps, but can be slow, and ADB debugging must stay on, which lets others on your Wi-Fi try to connect) | You can pause Netflix without the stick remote |
| 13 | Edit rows and hide apps with the TV remote (P6) | Done using only the remote |
| 14 | Small fixes: P9, P10, About version, remove dead `remote/` app | Checks pass |

### Week 4: finish

| Day | Goal | Done when |
|---|---|---|
| 15 | Make docs match reality | Section 4 has no open rows |
| 16 | Test your family's Android phones (needs the Flutter disk image) | Each phone passes or has a note |
| 17 | iPhone, only if needed. Needs full Xcode; a free Apple account install expires after 7 days | Installed, or dropped on purpose |
| 18 | Stress: Wi-Fi off, stick restart, long use, memory | No crash; memory recorded |
| 19 | Release or stay prerelease; delete old copies after you approve the list | Honest release notes |
