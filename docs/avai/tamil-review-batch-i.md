# அவை — batch I Tamil copy decisions (rows 104–131)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #269** · **Rows: 104–131 (28)** · **Recorded: 2026-12-29**
**Scope:** pass 3 — the records screen: list, download formats, notes, cache notice (104–131). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **One name for the records screen.** Row 104 is `பதிவுகள்` — the same word as the tab bar (7) and `COPY.records.back` (128). The `ஆய்வுப் பதிவுகள்` variant no longer exists in code; the concern cell described an older draft. The stray leading space in the worksheet cell was a typo, corrected here, not copy.
2. **Number agreement holds for one.** Rows 110 and 111 are functions: `turns(1)` renders `1 உரை`, `verses(1)` renders `1 பாடல்`, and both pluralise from two upward. The old "1 உரைகள்" sample no longer exists.
3. **Format names carry the extension only.** `(.md)` / `(.json)` / `(.bib)` (113–115) are file-format identifiers like a printed key cap (batch A rule 4): the extension stays in Latin, the Tamil word names the export.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 104 | `COPY.records.title` | பதிவுகள் | ok | One name with rows 7 and 128; worksheet cell cleaned of its stray leading space. |
| 105 | `COPY.records.lead` | ஒவ்வொரு வினாவும் அவையும் சான்றுகளுடன் இங்குச் சேரும். | ok | Says what the screen collects. |
| 106 | `COPY.records.empty` | இன்னும் பதிவு இல்லை. ஒரு வினா கேளுங்கள் அல்லது அவையைக் கூட்டுங்கள். | ok | Empty state with two actionable next steps. |
| 107 | `COPY.records.kindAsk` | வினா | ok | Kind chip; same word as 129. |
| 108 | `COPY.records.kindDiscuss` | அவை | ok | Kind chip; short name as in 6. |
| 109 | `COPY.records.local` | பதிவுகள் இந்தக் கருவியிலேயே சேமிக்கப்படுகின்றன. | ok | States that records are device-local. |
| 110 | `COPY.records.turns` | 1 உரை | ok | Function handles singular/plural correctly; sample is singular. |
| 111 | `COPY.records.verses` | 1 பாடல் | ok | As 110. |
| 112 | `COPY.records.download` | பதிவிறக்கு | replace: `பதிவிறக்குங்கள்` | Button imperative; row 279 stayed `பதிவிறக்கு`. |
| 113 | `COPY.records.formats.markdown` | எழுத்து (.md) | ok | Settled word `எழுத்து` (#184 table); extension is a format identifier. |
| 114 | `COPY.records.formats.json` | தரவு (.json) | ok | Same shape as 113. |
| 115 | `COPY.records.formats.bibtex` | நூற்பட்டியல் (.bib) | ok | Same shape; native word for the bibliography. |
| 116 | `COPY.records.citeAs` | இப்படிச் சுட்டுக | replace: `இப்படிச் சுட்டுங்கள்` | Label for the shareable citation line. |
| 117 | `COPY.records.copy` | படியெடு | replace: `படியெடுங்கள்` | Button imperative; pairs with 118. |
| 118 | `COPY.records.copied` | படியெடுத்தாயிற்று | ok | Perfect form reporting the completed copy. |
| 119 | `COPY.records.notes` | குறிப்புகள் | ok | Section label. |
| 120 | `COPY.records.noNotes` | இன்னும் குறிப்பு இல்லை. | ok | Empty state; same shape as 106. |
| 121 | `COPY.records.notePlaceholder` | உங்கள் குறிப்பு… | ok | Placeholder; honorific plural. |
| 122 | `COPY.records.noteAuthor` | உங்கள் பெயர் (விருப்பம்) | ok | Says optional in parentheses. |
| 123 | `COPY.records.noteVerse` | எந்தப் பாடல் பற்றி? (விருப்பம்) | ok | Question form; names the field. |
| 124 | `COPY.records.addNote` | குறிப்பைச் சேர் | replace: `குறிப்பைச் சேருங்கள்` | Button imperative; matches 125. |
| 125 | `COPY.records.noteFailed` | குறிப்பைச் சேர்க்க இயலவில்லை. | ok | States the failure; same `இயலவில்லை` as 95/131. |
| 126 | `COPY.records.noServerCopy` | அவையின் நிலையான பதிவு இன்னும் கிடைக்கவில்லை. இந்தக் கருவியில் சேமித்த படியைக் காட்டுகிறோம். | ok | Says which copy is shown and why. |
| 127 | `COPY.records.remove` | இந்தக் கருவியிலிருந்து நீக்கு | replace: `இந்தக் கருவியிலிருந்து நீக்குங்கள்` | Names the scope of the delete; does not imply a server delete. |
| 128 | `COPY.records.back` | பதிவுகள் | ok | Back label; one name with 7 and 104. |
| 129 | `COPY.records.question` | வினா | ok | Leaf heading; same as 107/276. |
| 130 | `COPY.records.answer` | விடை | ok | Answer noun, as row 20. |
| 131 | `COPY.records.notFound` | இந்தப் பதிவு கிடைக்கவில்லை. | ok | Same `கிடைக்கவில்லை` as 272. |

Totals: **23 ok · 5 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 112 | `frontend/src/data/avaiCouncil.js` | `COPY.records.download` |
| 116 | `frontend/src/data/avaiCouncil.js` | `COPY.records.citeAs` |
| 117 | `frontend/src/data/avaiCouncil.js` | `COPY.records.copy` |
| 124 | `frontend/src/data/avaiCouncil.js` | `COPY.records.addNote` |
| 127 | `frontend/src/data/avaiCouncil.js` | `COPY.records.remove` |

Row 104's code value was already `பதிவுகள்`; only the worksheet cell changed.

## Acceptance criteria for #269

- [x] Every row in 104–131 has a recorded decision.
- [x] Interpolation placeholders preserved (`turns`/`verses` take `n`; samples rendered).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
