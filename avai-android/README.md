# அவை — native Android app

Status: first slice · Owner: valav-lem · Copy: **unsigned** (see § Tamil review)

A pure-Tamil Jetpack Compose app for the அவை: a courtyard with the day's Sangam
verse, debate rooms where pulavar personas answer each other, a thinai-guided
poetry studio with a யாப்பு workbench, and an on-device archive. No sign-in;
everything the reader writes stays in a Room database on the phone.

It sits beside the Capacitor shell in [`../mobile`](../mobile) (app id
`dev.yazhi.avai`, which wraps the web `/avai`). This app is
`dev.yazhi.avai.app`, so both can be installed while we decide which one ships.

## Layout

| Module | What it holds | Needs |
|---|---|---|
| `core/` | Corpus model and retrieval, pulavar personas, thinai catalogue, room presets, யாப்பு analyser (அசை, சீர், தளை, எதுகை, மோனை, form faults), prompts, the `ChatModel` seam, debate orchestrator, poetry studio | a JDK |
| `app/` | Compose UI (Material 3, adaptive nav), theme and fonts, Room entities/DAOs, ViewModels | the Android SDK |

`./gradlew :core:test` runs anywhere; pass `-PcoreOnly` on a machine without
the Android SDK so `:app` is not configured.

## Grounding: no invented verses

- `packCorpus` (root `build.gradle.kts`) reads 3,079 verses of குறுந்தொகை,
  நற்றிணை, அகநானூறு, கலித்தொகை, புறநானூறு and திருக்குறள் from
  `../data/texts/<work>/normalized` at build time and writes
  `assets/corpus.json`. Nothing is typed into the app by hand.
- Each pulavar turn gets up to five verses as evidence and must cite them as
  `[kurunthokai_040]`, never by writing lines. The app replaces each id with a
  citation pill that opens the verse **from the corpus**. An id that is not in
  the corpus is shown as «சான்று கிடைக்கவில்லை», not hidden.
- Meter facts in the workbench come from the local analyser, never from the
  model; தொல்காப்பியர்/நக்கீரர் cards only explain them and suggest revisions.

## The model seam

`core/.../model/ChatModel.kt` is the only interface the app calls. This slice
ships `OpenAiCompatibleModel` (streams `/v1/chat/completions` from a
self-hosted endpoint, e.g. yazhi-api's HTTP shim) and `FailoverModel`
(primary → fallback on error or no first token in 8 s). The app stores no key.

Build-time settings (Gradle property or environment variable):
`AVAI_MODEL_URL`, `AVAI_MODEL_PRIMARY` (default `avai`), `AVAI_MODEL_FALLBACK`.
With no URL the app runs fully for reading, reflection, meter and archive, and
every pulavar action shows a plain Tamil "not connected" message with a retry.

## Reporting model output

Google Play's AI-Generated Content policy requires a way to report offensive
model output without leaving the app. Every pulavar turn, composed poem and
critique card carries a «புகாரளி» link that opens a short form: one reason
(offensive, false claim, citation does not fit, other) and an optional note.

`core/.../report/Report.kt` holds the report, the `ReportSink` seam and the
`ReportDesk`. Every report is written to a Room outbox (`content_reports`,
database v2) first and its row is deleted once delivered, so a report made
offline is not lost. The outbox keeps at most 50 reports (oldest dropped) and
is read 10 rows at a time. One mutex guards filing and flushing, so a report is
never posted twice by two passes; each report also carries a random `id` the
server can use to drop a resend. A network error, timeout, 5xx, 408, 429 or
redirect keeps every row for the next pass; any other 4xx drops that one row,
so it cannot block newer reports. Filing runs on the app container's scope, so
leaving the screen mid-send does not cut it short.

A report carries only: `id` (random, per report), `surface`, `reason`,
`pulavar`, `content` (the flagged text), `citations`, `note`, `appVersion` and
`createdAt`. Never the reader's question, a name or a device identifier;
`ReportTest` pins the field set. Text is cut on grapheme boundaries, so a Tamil
letter is never split.

Build-time setting `AVAI_REPORT_URL`: a Yazhi-run endpoint that accepts the
JSON with a POST. Only an absolute `https://` URL is used; anything else is
treated as unset. Without it, reports stay on the phone and the reader is told
that this build cannot send them yet. The endpoint does not exist yet; it must
before a Play submission.

Room schema JSON is not committed for this module (neither v1 nor v2); export
it from a local build (`app/schemas/`) before adding a migration test.

Firebase AI Logic (Gemini + App Check) is **not wired**: it would be a second
`ChatModel` implementation and needs a Firebase project decision first.

## Tamil review

Reviewer: (unfilled)
Signed: (unfilled)

All app copy is developer-written and unsigned. It lives in:

- `app/src/main/kotlin/dev/yazhi/avai/app/ui/Ta.kt` — every UI string
- `core/.../pulavar/Pulavar.kt` — names, fields, voices
- `core/.../corpus/Thinai.kt` — முதல்/கரு/உரிப் பொருள் cards
- `core/.../corpus/Courtyard.kt` — halls, room presets, reflection questions
- `core/.../yaappu/Yaappu.kt` — form-fault messages
- `core/.../debate/Prompts.kt`, `core/.../studio/Studio.kt` — the model's instructions

CI builds debug APKs only. Do not add release signing for this app until the
fields above are filled by the native reviewer.

## Known limits of this slice

- Meter counts every written letter: குற்றியலுகரம், குற்றியலிகரம், ஐகாரக்
  குறுக்கம் and அளபெடை are not discounted (the app says so on the report).
- Retrieval is keyword overlap on the first four letters of each word; the
  Open Sangam retriever is the production path.
- Pulavar replies stream token by token from the endpoint; there is no
  server-side record of native-app debates (they stay on the device).
