# Avai APK — device checklist

Status: current · Owner: Tyson-444 · Verified: not run (first run due 2026-12-19)

A build that passes CI is a build that compiled. This is the list that decides
whether it is *installable by a real reader on a real phone*. Run it on the
device the app is meant for — a low-cost Android phone, not a flagship and not
an emulator — before any APK is called shipped, attached to a release or given
to a tester.

Every row is pass or fail. A row you skipped is a fail you have not found yet.

## Before you start

- The artifact and its download link (an `avai-debug-…` or `avai-release-…` file
  from the Actions run or the GitHub release).
- The `sha256` of that file — inside the artifact it is `app-debug.apk` or
  `app-release.apk`: `sha256sum <that .apk>` (Linux) or `Get-FileHash <that
  .apk>` (Windows PowerShell).
- Whether the build is expected to have அவை **on** — that is decided by
  `docs/avai/TAMIL_REVIEW.md`, not by the build type. An unsigned build shows the
  English "switched off" notice; that is correct behaviour, not a defect.
- About 1 hour 20 minutes — step 12 waits an hour — and the phone's battery
  above 30%.

## Run record

| Field | Value |
|---|---|
| Date (IST) | |
| Tester | |
| Device model / RAM | |
| Android version | |
| Artifact name | |
| `sha256` | |
| Commit | |
| Tamil sign-off state (signed / unsigned) | |
| Tamil rows (5, 15) judged by (native speaker) | |
| APK size, MB (from the run's job summary) | |

## The steps

| # | Do this | Pass looks like | Fail means |
|---|---|---|---|
| 1 | Enable "install unknown apps" for the file manager or browser, open the APK, install | Install completes; the அவை icon appears in the launcher | Refused install, "invalid package", or a signature conflict with an older build |
| 2 | Reboot the phone, then open the app cold | Tamil splash, then the app; no crash | Crash, white screen, or a system "app has stopped" dialog |
| 3 | Time the cold start (stopwatch is fine) | Recorded, and ≤ 5 s on this device | Over 5 s, or a frozen first screen |
| 4 | Look at where it opens | Signed: the அவை home. Unsigned: the English switched-off notice, never "Not Found" | Not Found / blank route in either case |
| 5 | Read the Tamil on screen: ழ, ள, ன, ண, ஸ, pulli clusters (க், ச்), one long sandhi word, and a date or number | Every letter renders; clusters stay joined; nothing looks letter-spaced | Tofu boxes, split clusters, or Latin fallback inside Tamil words |
| 6 | Ask a question the corpus answers | Answer arrives with a visible citation; the cited verse can be opened | Answer with no source, or a citation that does not open |
| 7 | Ask something the corpus cannot answer | An honest abstention (வில்லை / "I do not know"), not a guess | An invented answer, or a fabricated verse number |
| 8 | Turn on airplane mode and ask again | A clear offline message; no hang | An infinite spinner, a crash, or an answer that reads as live |
| 9 | Answer once with the network on, save it, then force-stop the app and reopen | The saved answer is still there | Records vanish on restart (this is open-sangam #216; record it, do not paper over it) |
| 10 | Use the Android back gesture from the home screen, then from a thread | Back goes up one screen; it does not leave the app from the first screen | Back exits the app from the first screen, or loops |
| 11 | Rotate to landscape and back while an answer is on screen | Layout reflows; no Tamil is clipped or cut mid-cluster | Clipped text, overlapping controls, or a lost answer |
| 12 | Leave the app in the background for an hour, then resume from recents | The app returns to the same screen | Blank screen, reload to another route, or crash |
| 13 | Start a question on Wi-Fi and switch to mobile data mid-answer | The answer completes, or a retry is offered | Stuck spinner, duplicate answer, or silent failure |
| 14 | Uninstall, reinstall, open | Clean install works; no stale-state crash | Crash on first launch after reinstall |
| 15 | With TalkBack on, focus the main buttons and one answer | The Tamil labels are read aloud and make sense | Unlabelled controls, or English-only labels where Tamil is shown. A Tamil label read letter-by-letter because the phone has no Tamil voice installed is the device, not the app: record the TTS engine and do not file it as a bug |

## Stop and report immediately (P0)

Any of these ends the run: do not "continue and note it".

- A crash or white screen on launch or on resume.
- Tamil that does not render, or a cluster split by spacing.
- An answer presented as sourced with no citation, or a citation that does not
  resolve to a real verse.
- A live-looking answer that is actually an offline fallback.
- An install that cannot replace the previous build.

## What this does not cover

- Play Store review, listing, content rating or data-safety forms — a build on a
  GitHub release or a sideloaded APK has none of those.
- Model quality. This checklist says the app works; the cited-answer rate is
  measured in `docs/avai/avai-readiness.md` and open-sangam #200.
- Signing identity beyond step 1. A release APK that cannot update over the
  previous install is caught here; the keystore itself is documented in
  [`README.md`](README.md) § Signed release build.
