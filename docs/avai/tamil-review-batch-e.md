# அவை — batch E Tamil copy decisions (rows 45–60)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #265** · **Rows: 45–60 (16)** · **Recorded: 2026-12-29**
**Scope:** pass 2 — the second half of அறிமுகம்: the rules scene, the summary scene and the player controls. Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 45 | `COPY.intro.scenes[4].title` | அவையின் நெறிகள் | ok | `நெறி` is the house word for a rule of the council. |
| 46 | `COPY.intro.scenes[4].rules[0]` | ஒவ்வொருவரும் தம் பாடல்களையே சான்றாகக் காட்டுவர். | ok | States the own-poem rule; `காட்டுவர்` matches 170. |
| 47 | `COPY.intro.scenes[4].rules[1]` | சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார். | ok | Same phrase as row 16; one abstention wording. |
| 48 | `COPY.intro.scenes[4].rules[2]` | ஒன்று முதல் மூன்று சுற்றுகள்: முதலில் தொடக்க உரை, பின் மறுமொழிகள். | ok | Matches the round selector (86–88). |
| 49 | `COPY.intro.scenes[4].rules[3]` | தூய தமிழ்: பிறமொழிச் சொல் கலவாத உரை. | ok | States the pure-Tamil contract without a loan. |
| 50 | `COPY.intro.scenes[5].title` | தொகுப்புரை | ok | Matches the stage label (166). |
| 51 | `COPY.intro.scenes[5].body` | இறுதியில் நக்கீரர், அவையில் காட்டிய பாடல்களை மட்டுமே கொண்டு தொகுத்துரைப்பார். ஒவ்வொரு அவையும் சான்றுகளுடன் பதிவாகும். | ok | Says the summary is limited to the poems shown; matches the saved-record claim. |
| 52 | `COPY.intro.skip` | தவிர் | replace: `தவிருங்கள்` | Button imperative; distinct from 53/54. |
| 53 | `COPY.intro.pause` | நிறுத்து | replace: `நிறுத்துங்கள்` | Pairs with 54. |
| 54 | `COPY.intro.play` | தொடர் | replace: `தொடருங்கள்` | The continue verb that pairs with `நிறுத்து`. |
| 55 | `COPY.intro.prev` | முந்தைய காட்சி | ok | Scene navigation; matches 56. |
| 56 | `COPY.intro.next` | அடுத்த காட்சி | ok | Matches 55. |
| 57 | `COPY.intro.replay` | மீண்டும் காண் | replace: `மீண்டும் காணுங்கள்` | Same `காண்` verb as 69 and 80. |
| 58 | `COPY.intro.start` | அவையைத் தொடங்கு | replace: `அவையைத் தொடங்குங்கள்` | Names what starts (the அவை). |
| 59 | `COPY.intro.sceneOf` | காட்சி 1 / 3 | ok | Western digits, house rule (packet decision 3). |
| 60 | `COPY.intro.open` | அவை அறிமுகத்தைக் காண் | replace: `அவை அறிமுகத்தைக் கேளுங்கள்` | Names 29's introduction. (Note: `AvaiIntro.jsx` is visual-only SVG/CSS with HTML captions and no audio.) |

Totals: **10 ok · 6 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 52 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.skip` |
| 53 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.pause` |
| 54 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.play` |
| 57 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.replay` |
| 58 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.start` |
| 60 | `frontend/src/data/avaiCouncil.js` | `COPY.intro.open` |

## Acceptance criteria for #265

- [x] Every row in 45–60 has a recorded decision.
- [x] Interpolation placeholders preserved (`sceneOf` takes `(n, total)`; sample rendered).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
