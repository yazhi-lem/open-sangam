# அவை — batch A Tamil copy decisions (rows 179–197)

**Status: decisions recorded** · **Issue: #261** · **Rows: 179–197 (19)** · **Recorded: 2026-12-21**
**Later note (2026-12-29):** the worksheet was signed in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) (`Reviewer: Preethi`, `Signed: 2026-12-29`) after batches B–M were recorded, so the "unsigned" sentences below describe the 2026-12-21 state. The decisions in this file stand.
**Follow-up note (2026-12-29, Kaappiyan review #214):** row 187 (`COPY.ta.offline`) was further refined from `அவை இப்போது விடையளிக்க இயலவில்லை…` to `அவையால் இப்போது விடையளிக்க இயலவில்லை…` for instrumental agreement with `இயலவில்லை`, matching rows 81 and 213. The 2026-12-21 batch A decision row below is kept verbatim as history.
**Scope:** one decision per row of [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § App surface strings, rows 179–197 — pass 1, "when nothing works": the floating launcher and the முப்பால் verdict labels. Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

This file records what the reviewer decided for one batch. It signs nothing:
the two sign-off fields stay in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md), the site
still deploys with `VITE_ENABLE_AVAI: 'false'`, and the APK gate still reads
those two fields. A batch record is not a worksheet and must never be read as
one.

## What the batch settles

Four rules, applied here and available to batches B–M:

1. **One name.** `சங்க அவை` is the long name and appears where the reader meets
   the app from outside — the launcher button (row 179). Inside the panel the
   short name `அவை` runs the copy (rows 181, 185, 187, 189), the same name
   `avaiCouncil.js` uses in rows 49 and 62.
2. **One answer verb.** `விடையளி` is the app's own word for answering (rows 42,
   46, 49, 188). The fallback prose uses `பதிலளி` (row 213); batch B owns that
   row and should move it to this rule.
3. **One abstention phrase.** `சான்று போதாமையால் விலகி நின்றார்` (row 136) is the
   sentence for a poet who abstains. Row 191 used a third variant and now
   matches 136.
4. **English stays only where it names a physical key.** `Enter` and
   `Shift + Enter` (row 190) are printed on the keyboard the reader is using;
   translating them would misdescribe the hardware. The other English token in
   the batch, `AI` (row 181), is dropped.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 179 | `COPY.ta.label` | சங்க அவையுடன் உரையாடு | ok | Long name at the first mention outside the panel; `உரையாடு` is the singular button imperative, the same form as `வினவு` (41) and `மூடு` (180). |
| 180 | `COPY.ta.close` | உரையாடலை மூடு | ok | Same button convention; the accusative `உரையாடலை` is correct. |
| 181 | `COPY.ta.title` | அவை – சங்க இலக்கிய AI | replace: `அவை – சங்க இலக்கியம்` | Blocker — English `AI` inside Tamil copy (packet decision 1). Dropped, not coined: the header renders `truncate` at `text-sm` in a 26rem panel, so `அவை – சங்க இலக்கியச் செயற்கை நுண்ணறிவு` would be cut off. `செயற்கை நுண்ணறிவு` stays the house term where the sentence has room (row 278). |
| 182 | `COPY.ta.subtitle` | ஐந்து புலவர்கள் • ஒரே அவை | ok | `ஐந்து` matches the five poets `agents/avai/health.py` serves today. Note: the roster is backend-owned and a sixth poet would falsify the numeral — a follow-up, not a Tamil decision. |
| 183 | `COPY.ta.fullPage` | முழுப் பக்கத்தைத் திற | ok | Correct sandhi (முழு + பக்கம் → முழுப் பக்கம்) and the same button imperative. |
| 184 | `COPY.ta.council` | புலவரைத் தேர்ந்தெடுங்கள் | ok | Honorific plural `தேர்ந்தெடுங்கள்`, the form the sentence-level copy uses (`உங்கள்`, 189). |
| 185 | `COPY.ta.assemblyHint` | அவை — வினாவுக்கு ஏற்ற புலவரை இயங்குதளம் தானே தேர்ந்தெடுக்கும் | replace: `உங்கள் வினாவுக்கு ஏற்ற புலவரை அவையே தேர்ந்தெடுக்கும்` | `இயங்குதளம்` is machine vocabulary for the thing the reader knows as the அவை; `அவையே` keeps the meaning ("the Avai itself") and `உங்கள்` matches the surrounding register. |
| 186 | `COPY.ta.thinking` | புலவர் சிந்திக்கிறார்… | ok | Honorific third person for the poet, as row 60 (`நக்கீரர் அவையைக் கூட்டுகிறார்…`). |
| 187 | `COPY.ta.offline` | சங்க அவை இப்போது பதிலளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள். | replace: `அவை இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.` | Blocker — two names (`சங்க அவை` here, `அவை` in rows 1 and 49) and two answer verbs (`பதிலளிக்க` here, `விடையளிக்க` in 49). The replacement is identical to row 49. _(Updated 2026-12-29, Kaappiyan review #214: `அவை` → `அவையால்` to match rows 81 and 213; see `TAMIL_REVIEW.md`.)_ |
| 188 | `COPY.ta.answeredBy` | விடையளித்தவர் | ok | Uses the answer verb fixed by rule 2. |
| 189 | `COPY.ta.empty` | இந்த அவையில் உங்கள் வினாவைத் தொடங்குங்கள். | ok | Short name inside the panel; honorific plural `தொடங்குங்கள்` as row 184. |
| 190 | `COPY.ta.hint` | Enter — வினவு · Shift + Enter — புதிய வரி | ok | `Enter` / `Shift + Enter` are physical key caps (rule 4); the Tamil around them is correct. |
| 191 | `COPY.ta.abstained` | சான்று போதாததால் புலவர் விடை தவிர்த்தார் | replace: `சான்று போதாமையால் புலவர் விலகி நின்றார்` | Blocker — a third abstention phrasing (`போதாததால்` + `விடை தவிர்த்தார்`) where rows 45 and 136 already use `போதாமையால்` and `விலகி நின்றார்`. |
| 192 | `COPY.ta.locallyAnswered` | உள்ளூர் நூலகச் சான்று | remove | No render site: the key is defined in `FloatingAvai.jsx` and never read, here or anywhere else. Dead copy; delete the key and mark the row `(removed)`. |
| 193 | `MUPPAL_GATES[0].ta` | அறம் | ok | Gate name; the அறம் / பொருள் / இன்பம் triad is the corpus's own vocabulary. |
| 194 | `MUPPAL_GATES[0].questionTa` | உண்மையும் நேர்மையும் | ok | Names the two things the அறம் gate checks; `நேர்மை` is native, not a loan. |
| 195 | `MUPPAL_GATES[1].questionTa` | பொருண்மை நிறைவு | ok | `பொருண்மை` (பொருள் + -மை) is native and carries "substance". `பொருள் நிறைவு` was rejected: it repeats the gate name and reads as "fullness of meaning". |
| 196 | `MUPPAL_GATES[2].ta` | இன்பம் | ok | Gate name, as row 193. |
| 197 | `MUPPAL_GATES[2].questionTa` | இயல்பான நடை | ok | The house phrase for natural style; no English calque. |

Totals: **14 ok · 4 replace · 1 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 181 | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.title` |
| 185 | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.assemblyHint` |
| 187 | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.offline` |
| 191 | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.abstained` |
| 192 | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.locallyAnswered` (delete, and the unused `en` twin) |

Rows 193–197 need no code change. Each replacement also goes into its row's
`Current text` cell in `TAMIL_REVIEW.md`, because nothing regenerates that
table and the coverage test only checks that a string appears somewhere in it.

## Acceptance criteria for #261

- [x] Every row in 179–197 has a recorded decision.
- [x] Interpolation placeholders preserved — no row in this batch carries one
      (`{status}`, `{detail}` and `${COPY.appName}` start at row 203).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It does not sign `TAMIL_REVIEW.md`, does not set `Reviewer:` / `Signed:`, and
does not touch `VITE_ENABLE_AVAI` or the APK gate. Those stay with the sign-off
PR described in [`tamil-review-packet.md`](tamil-review-packet.md), which is one
commit and one revert for every live row.
