# அவை — batch H Tamil copy decisions (rows 1–12 and 61–69)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #268** · **Rows: 1–12, 61–69 (21 numbered, 19 live)** · **Recorded: 2026-12-29**
**Scope:** pass 3, "names and labels" part 1 — the app name, tabs, status line and the home screen (1–12, 61–69). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **Short name and long name.** `சங்க அவை` is the long name (1, 13, 43, 179 and the outside-facing notices); `அவை` is the short name inside the app (2, 6, tabs, buttons). Both are the same app, never a third name.
2. **Rows 8 and 9 stay removed.** They were replaced by the அகம் / புறம் switch (§ அவை மண்டபம் strings).

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 1 | `COPY.appName` | சங்க அவை | ok | Long name; used in the window title (217). |
| 2 | `COPY.appShort` | அவை | ok | Short name inside the app. |
| 3 | `COPY.home` | திறந்த சங்கம் | ok | Screen-reader label for the library link; the brand name of the reader. |
| 4 | `COPY.tabs.home` | முகப்பு | ok | Tab label. |
| 5 | `COPY.tabs.ask` | கேள் | replace: `கேளுங்கள்` | Single-word tab; answers to the ask screen title (70). |
| 6 | `COPY.tabs.discuss` | அவை | ok | Short name as the tab; matches 2. |
| 7 | `COPY.tabs.records` | பதிவுகள் | ok | Same word as the records screen title (104). |
| 8 | `COPY.theme.dark` | (removed) | ok | Removed; replaced by the அகம் / புறம் switch. |
| 9 | `COPY.theme.light` | (removed) | ok | Removed; replaced by the அகம் / புறம் switch. |
| 10 | `COPY.status.checking` | அவையின் நிலை பார்க்கப்படுகிறது | ok | Says what is being checked. |
| 11 | `COPY.status.live` | அவை கூடியுள்ளது | ok | Present perfect "the அவை has convened"; matches the convener's line (92). |
| 12 | `COPY.status.offline` | அவை இப்போது கூடவில்லை | ok | Pairs with 11 without claiming a cause. |
| 61 | `COPY.homeView.greeting` | இன்று எதைப் பற்றிப் பேசலாம்? | ok | Invites a topic; inclusive plural. |
| 62 | `COPY.homeView.lead` | ஒரு தலைப்பைத் தொடுங்கள், அல்லது உங்கள் சொற்களில் எழுதுங்கள். | ok | Names both ways in. |
| 63 | `COPY.homeView.council` | அவையோர் | ok | The council as a group; reused on the discuss screen (89). |
| 64 | `COPY.homeView.topics` | தலைப்புகள் | ok | Section label. |
| 65 | `COPY.homeView.askOne` | புலவரிடம் கேள் | replace: `புலவரிடம் கேளுங்கள்` | Same as 70. |
| 66 | `COPY.homeView.convene` | அவையைக் கூட்டு | ok | Rows 82/91 now use polite plural `அவையைக் கூட்டுங்கள்`; row 66 stayed short `அவையைக் கூட்டு`. |
| 67 | `COPY.homeView.recent` | அண்மைப் பதிவுகள் | ok | Section label for recent records. |
| 68 | `COPY.homeView.allRecords` | எல்லாப் பதிவுகளும் | ok | Link label; `எல்லா` + doubling `ப்` correct before `பதிவுகளும்`. |
| 69 | `COPY.homeView.guide` | வழிகாட்டியை மீண்டும் காண் | replace: `வழிகாட்டியை மீண்டும் காணுங்கள்` | Same `காண்` verb as 57 and 80. |

Totals: **16 live ok · 3 replace · 2 removed (marked ok, already out of code).**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 5 | `frontend/src/data/avaiCouncil.js` | `COPY.tabs.ask` |
| 65 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.askOne` |
| 69 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.guide` |

Rows 8 and 9 were removed from `avaiCouncil.js` before this review.

## Acceptance criteria for #268

- [x] Every row in 1–12 and 61–69 has a recorded decision.
- [x] No interpolation placeholders in this range.
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
