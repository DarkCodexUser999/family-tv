# Remaining seven work sessions — Days 16–22

Baseline: [v0.3.0-rc.1](https://github.com/DarkCodexUser999/family-tv/releases/tag/v0.3.0-rc.1).
Days 14–15 published and re-downloaded the signed Android packages, verified the
release files and completed host/CI acceptance. Physical acceptance is still open.
These are seven work sessions, not a promise that unavailable hardware can be
validated on seven consecutive calendar dates. This plan authorizes no background
automation: each session still needs the owner's briefing/go.

## Rules for this week

- Keep API 22/ARM32, tiny in-process LAN service, default-off access, bounded work,
  plain TV Views and existing launch/focus/restore/config behavior.
- No root, accessibility takeover, system key injection, package disabling, device
  reset, account/data clearing or signing-key replacement. Phone control remains
  limited to Family TV. Volume/power and controlling streaming apps are out of scope.
- Keep source, builds and caches on ExSSD as far as practical; document unavoidable
  host temporary files. No paid tools, new hardware purchases or Xcode install on
  the owner's Mac without separate approval.
- Prefer 2–4 cohesive commits when real changes/evidence justify them; no quota,
  empty commits or retesting unchanged work. Targeted tests per change, one final
  relevant gate. Push approved work, update progress/board, stop project tools and
  eject only after clean local/remote equality. Never eject unpushed work.
- A simulator/host render cannot close a physical gate. If hardware is unavailable,
  complete only the available preparation and mark device acceptance blocked.

## Day 16 — complete the executable API contract (host work)

**Why:** the OpenAPI introduction still describes a foundational subset while the
server now implements rows, hidden apps, artwork, provider and refresh routes.
Bring the contract up to the actual implementation without changing the wire API.

Files: `protocol/openapi.yaml`, schemas/fixtures, `tests/check-protocol.py`, relevant
LAN endpoint tests and a short progress entry. Read only those endpoints/callers.

Logical commits: `docs: specify implemented configuration and artwork routes`;
`test: validate real endpoint responses against complete contracts`;
`test: cover auth bounds conflicts and invalid upload/job requests`.

Acceptance: every implemented route has its actual method, body/header limits,
auth, status/errors and examples; real Java responses validate; secrets never
appear in GET examples. Existing clients and version-1 behavior stay compatible.
Demo: readable API map plus passing contract/integration output. Estimate 2–3 h.
No TV required; **Ready**.

## Day 17 — improve build/release repeatability (host work)

**Why:** today's ARM runner capacity failure and repeated builds are concrete
maintenance issues; the phone build also reports an nsd_android Kotlin-plugin
forward-compatibility warning. Current builds pass; this is not a claimed exploit.

Files: `.github/workflows/checks.yml`, release/build scripts and relevant tests;
mobile dependency lock only if a small, reviewed compatible plugin update is needed.

Logical commits: `chore: scope CI builds and cache non-secret dependencies`;
`fix: address verified plugin toolchain compatibility` (only if reproduced/tested);
`feat: automate gated prerelease packaging with signing continuity checks`.

Acceptance: docs-only updates avoid APK rebuilds; relevant code still requires
all platform gates; no secret/signing material enters caches/artifacts; a release
cannot publish unverified files or claim stable acceptance. A dependency change
must pass analyzer, targeted tests, interop and affected Android/iOS builds. Keep
working pins if no verified replacement exists. Demo: one-command dry run and CI.
Estimate 2–3 h. No TV required.

## Day 18 — family Android phone compatibility

Prerequisites: owner-controlled OnePlus Nord CE4, Redmi Note 13, Samsung and older
Oppo when available; record actual Android versions (minimum supported API 26).
A real TV/LAN is needed for end-to-end control; host fixtures remain supplementary.

Files: device acceptance matrix, native picker/secure-store/lifecycle code only
where a failure is reproduced, and targeted regression tests.

Logical commits: `test: record family Android installation and permission matrix`;
`fix: resolve reproduced phone lifecycle or picker failure`;
`test: cover the diagnosed compatibility regression`.

Acceptance: same-key install/update, launch, pairing storage/forget, background and
reconnect without replay, large text/TalkBack, photo cancel, upload/cancel/reset and
clear unavailable-control states. Do not log PINs/keys or clear data to force an
update. Demo: each available phone runs the same checklist. Estimate 2–3 h; keep
unavailable phones and TV-dependent cases blocked rather than inventing results.

## Day 19 — Fire TV functional acceptance

Prerequisite: the actual 2nd Gen stick on trusted Wi-Fi, physical remote and owner
approval to interrupt viewing. Confirm current IP/model/API; do not reuse old IPs.

Files: sanitized device matrix/evidence; per-app route/config only if a regression
is reproduced; existing restore tests as appropriate.

Logical commits: `test: record Fire OS pairing and launcher acceptance`;
`fix: repair the reproduced per-app or lifecycle regression`;
`docs: record verified account and BACK behavior limits`.

Acceptance: explicit remote opt-in, discovery/manual fallback, certificate/PIN,
pad only in foreground, installed-app launches, rows/hidden defaults, artwork,
restart and listener shutdown. Use real D-pad/OK and inspect foreground packages.
Leave Sony LIV hidden and do not retest its servers. Netflix opening without a
subscription is not playback acceptance; only the owner confirms accounts. Physical
Home/streaming-app BACK behavior is reported honestly. No disabled packages/data
clearing. Demo: phone + TV walkthrough with the physical remote. Estimate 2–3 h.

## Day 20 — physical iPhone acceptance

Prerequisite: an owner-authorized iPhone and an available Mac/Xcode/signing setup;
CI simulator compilation already passes but cannot replace this check. Do not
buy developer access or install large tools on the Mac without approval.

Files: iOS setup/acceptance, relevant Swift picker/permissions and secure-store
configuration only when a failure is demonstrated, plus regression tests.

Logical commits: `test: record physical iPhone permission and pairing matrix`;
`fix: resolve the reproduced iOS lifecycle or photo-picker failure`;
`docs: clarify verified signing and distribution steps`.

Acceptance: Local Network deny/recover, Bonjour/manual fallback, exact TLS pin,
Keychain save/forget, revoked access, picker cancel/replace/reset, Wi-Fi loss and
background return with no replay. Never distribute a simulator app as a phone IPA.
Demo: same Family TV workflow on a physical iPhone. Estimate 2–3 h. If no iPhone or
signing environment is available, retain this gate as blocked.

## Day 21 — measure resource use and fix measured bottlenecks

Prerequisite: same-build physical stick baseline, identical TV state and a quiet
LAN. Record what each tool actually measures; do not infer input latency from
`am start -W` or an empty graphics report.

Files: resource evidence, focus/transport/artwork code only at the measured cost,
and regression checks for any change.

Logical commits: `test: record same-build remote-off and remote-on resource baseline`;
`perf: remove the measured bottleneck without changing behavior`;
`test: verify resource bounds and regression acceptance`.

Acceptance: disabled listeners/threads stop; compare enabled/disabled PSS, idle CPU,
focus and launch timings and repeated artwork use. Existing architecture aims for
≤5 MiB incremental idle PSS; >8 MiB requires review. Preserve bounded peers, images
and jobs; verify memory recovers after close/revoke. Report actual frame/latency
numbers and limitations, not a stock-home speed promise. Optimize only if evidence
justifies it, then repeat the affected measurement once. Estimate 2–3 h.

## Day 22 — resilience, remaining fixes and release decision

Prerequisites: results from the prior sessions, with explicit unresolved blockers.
No force reset, surprise disconnect during viewing or credential/data wipe.

Files: targeted failure tests, release acceptance/migration docs, version metadata
only for the resulting candidate and the project board.

Logical commits: `test: verify failure recovery and signing-safe updates`;
`fix: close the highest-priority reproduced release blocker`;
`docs: publish acceptance matrix and the justified release decision`.

Acceptance: trusted-LAN outage/reconnect, wrong pin/certificate, revoke/disable,
concurrent edits/uploads, interrupted confirmation and reversible restore/update
are exercised at the appropriate host/device level. All changed paths pass their
checks and the final candidate passes CI/download verification. Tag stable v1.0
only if the required physical matrix passes and scope is agreed; otherwise publish
another clearly limited prerelease and retain blockers. Do not silently drop iOS
or unsupported family phones to turn a red gate green. Demo: reproducible handoff
and an honest list of verified/unverified behavior. Estimate 2–3 h.

## Evidence to keep

Per session: source commit, device/OS/build identity when relevant, exact scope and
expected/actual result, sanitized failure evidence, targeted test/CI links and open
blockers. Never include raw tokens, fingerprints paired with personal network data,
private keys, account screens or TMDB credentials in public media/logs. A contribution
is a working change or real evidence, not a manufactured daily count.
