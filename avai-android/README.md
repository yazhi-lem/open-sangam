# அவை — native Android app

Status: first slice · Owner: valav-lem · Copy: **signed** (see § Tamil review)

A pure-Tamil Jetpack Compose app for the அவை: the மண்டபம் (an interactive plan
of the 300-pillar hall), a courtyard with the day's Sangam verse, debate rooms where pulavar personas answer each other, a thinai-guided
poetry studio with a யாப்பு workbench, and an on-device archive. No sign-in;
everything the reader writes stays in a Room database on the phone, and the
pulavars speak through a language model that runs **on the phone** (llama.cpp),
so nothing leaves the device.

It sits beside the Capacitor shell in [`../mobile`](../mobile) (app id
`dev.yazhi.avai`, which wraps the web `/avai`). This app is
`dev.yazhi.avai.app`, so both can be installed while we decide which one ships.

## Layout

| Module | What it holds | Needs |
|---|---|---|
| `core/` | Corpus model and retrieval, pulavar personas, thinai catalogue, room presets, யாப்பு analyser (அசை, சீர், தளை, எதுகை, மோனை, form faults), prompts, the `ChatModel` seam and `OnDeviceModel`, debate orchestrator, poetry studio, மண்டபம் plan | a JDK |
| `app/` | Compose UI (Material 3, adaptive nav), theme and fonts, Room entities/DAOs, ViewModels, llama.cpp JNI bridge (`src/main/cpp`) | the Android SDK, NDK and CMake |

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

## மண்டபம் — the hall

The first tab draws the அவை மண்டபம் from above with Compose Canvas, from the
same numbers as the web hall (`frontend/.../mandapam/mandapamPlan.js`), kept in
`core/.../mandapam/MandapamPlan.kt` and unit-tested: the lotus plinth, three
layers of 140 + 100 + 60 pillars, and six திணை grounds around it.

| Tap | Goes to |
|---|---|
| a திணை ground | பாடல் புனைவு, composer open on that thinai |
| the centre | the அவை மேடை (zoomed peak): five pulavar seats round the lamp |
| a seat | convene a room with that pulavar and a second voice |
| the lamp | முற்றம், the day's verse |

Every target is also a chip under the drawing, for TalkBack.

## On-device model

`OnDeviceModel` (`:core`) is a `ChatModel` over a `LocalEngine`; the app's
`LlamaEngine` is llama.cpp over JNI (`app/src/main/cpp`). llama.cpp **v1.2.0**
is fetched by CMake at build time and checked against its SHA-256; for an
air-gapped build, unpack the same tarball and pass `-PllamaCppDir=/path`.
CPU only, `arm64-v8a` and `x86_64` (emulator).

- **No model is bundled or downloaded.** In the app: மண்டபம் → the chip under
  the title → சாதன அறிவு → «மாதிரிக் கோப்பைச் சேர்» picks a `.gguf` from the
  phone's storage. Or over USB:
  `adb push adhan.gguf /sdcard/Android/data/dev.yazhi.avai.app/files/models/`
- The chosen model loads at start if it is under ~45% of the phone's RAM.
  Context is 8192 tokens on phones with ≥ 7 GB RAM, else 4096.
- The intended model is Adhan (Qwen3 4B base) as a Q4_K_M GGUF, about 2.5 GB,
  so phones with 8 GB RAM. `/no_think` is added to the last user turn and any
  `<think>` block is stripped from the stream.
- Pieces from llama.cpp are raw UTF-8 and often end mid-letter (in a host test,
  24 of 36 Tamil pieces did); `Utf8Stream` joins them before display.
- Citation grounding is unchanged: ids are checked against the bundled corpus
  on the phone, whichever model speaks.

Verified on a Linux host (not yet on a phone): the JNI bridge built with this
CMakeLists against v1.2.0 loads a GGUF, streams, stops early when the app stops
listening, reports an over-long prompt, and frees.

## The model seam

`core/.../model/ChatModel.kt` is the only interface the app calls. Besides
`OnDeviceModel` above, it ships `OpenAiCompatibleModel` (streams `/v1/chat/completions` from a
self-hosted endpoint, e.g. yazhi-api's HTTP shim) and `FailoverModel`
(primary → fallback on error or no first token in 8 s). The app stores no key.

Build-time settings (Gradle property or environment variable):
`AVAI_MODEL_URL`, `AVAI_MODEL_PRIMARY` (default `avai`), `AVAI_MODEL_FALLBACK`.
The endpoint is optional and off by default; it is used only while no
on-device model is loaded. With neither, the app runs fully for reading,
reflection, meter and archive, and every pulavar action says in Tamil that no
model is running, with a retry.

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
server can use to drop a resend. Only a rejection of one report's own payload
(400, 413, 415, 422) drops that row, so it cannot block newer reports; every
other failure (network, timeout, redirect, 5xx, and 401, 403, 404, 405, 408,
429, which fail every row alike) keeps all rows for the next pass. At most
64 KB of a response is read. Filing and each link's state live in the app
container (`ReportFilings`), so leaving the screen, rotating or scrolling an
item away mid-send neither cuts the report short nor leaves the link stuck.

A report carries only: `id` (random, per report), `surface`, `reason`,
`pulavar`, `content` (the flagged text), `citations`, `note`, `appVersion` and
`createdAt`. Never the reader's question, a name or a device identifier;
`ReportTest` pins the field set. Text is cut on grapheme boundaries, so a Tamil
letter is never split.

Build-time setting `AVAI_REPORT_URL`: a Yazhi-run endpoint that accepts the
JSON with a POST. A non-empty value that is not an absolute `https://` URL
fails the build. Without it, reports stay on the phone and the reader is told
that this build cannot send them yet. The endpoint does not exist yet; it must
before a Play submission.

Room schema JSON is not committed for this module (neither v1 nor v2); export
it from a local build (`app/schemas/`) before adding a migration test.

Firebase AI Logic (Gemini + App Check) is **not wired**: it would be a second
`ChatModel` implementation and needs a Firebase project decision first.

## Tamil review

Reviewer: Preethi
Signed: 2026-12-23

All app copy is developer-written and has been reviewed by a native speaker. It lives in:

- `app/src/main/kotlin/dev/yazhi/avai/app/ui/Ta.kt` — every UI string (incl. மண்டபம் and சாதன அறிவு)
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
- Pulavar replies stream token by token; there is no server-side record of
  native-app debates (they stay on the device).
- On-device speed and memory are untested on real phones. The build targets
  baseline armv8-a; dotprod/i8mm variants (much faster on recent phones) are not
  enabled yet.
- The manifest still asks for INTERNET for the optional endpoint. A build with
  no endpoint could drop it; not done in this slice.
- `llama_batch_get_one`/`llama_decode` are deprecated in llama.cpp 1.2 in
  favour of the extended batch API; they work, and moving is a follow-up.
- Quality depends on the model. A general 1.5B model produced fluent-looking
  but meaningless Tamil in the host test; Adhan's own evals decide if it ships.
