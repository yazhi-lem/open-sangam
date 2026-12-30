# அவை — batch G Tamil copy decisions (rows 82–103)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #267** · **Rows: 82–103 (22)** · **Recorded: 2026-12-29**
**Scope:** pass 2 — the discuss screen: the round picker, member picker, progress and failure states (82–103). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 82 | `COPY.discuss.title` | அவையைக் கூட்டு | replace: `அவையைக் கூட்டுங்கள்` | Same verb as the start button (91); home button (66) stayed `அவையைக் கூட்டு`. |
| 83 | `COPY.discuss.lead` | ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம் பாடல்களைச் சான்றாகக் காட்டி உரையாடுவர். | ok | Same shape as onboarding 22; verb-final. |
| 84 | `COPY.discuss.placeholder` | அவை முன் வைக்கும் தலைப்பு… | replace: `அவையில் முன்வைக்கும் தலைப்பு…` | Reads as "a topic to put before the அவை"; locative `அவையில்` with closed `முன்வைக்கும்`. |
| 85 | `COPY.discuss.rounds` | சுற்றுகள் | ok | Field label; matches 86–88 and 99. |
| 86 | `COPY.discuss.roundsHint[0]` | தொடக்க உரை மட்டும் | ok | Names the opening-only option; matches the stage label (164). |
| 87 | `COPY.discuss.roundsHint[1]` | ஒரு மறுமொழிச் சுற்று | ok | One challenge round; matches 165. |
| 88 | `COPY.discuss.roundsHint[2]` | இரண்டு மறுமொழிச் சுற்றுகள் | ok | Two challenge rounds. |
| 89 | `COPY.discuss.members` | அவையோர் | ok | Same word as the home screen (63). |
| 90 | `COPY.discuss.membersHint` | குறைந்தது இருவர் வேண்டும் | ok | States the real minimum. |
| 91 | `COPY.discuss.start` | அவையைக் கூட்டு | replace: `அவையைக் கூட்டுங்கள்` | As 82. |
| 92 | `COPY.discuss.convening` | நக்கீரர் அவையைக் கூட்டுகிறார்… | ok | Third-person honorific for the convener; matches 44. |
| 93 | `COPY.discuss.patience` | ஒவ்வொரு புலவரும் தம் பாடல்களில் சான்று தேடுகிறார். இது ஓரிரு மணித்துளிகள் ஆகலாம். | ok | Sets the wait expectation; `மணித்துளி` is the native unit (row 265). |
| 94 | `COPY.discuss.notOpen` | அவை கூடும் முறை இன்னும் இங்குத் திறக்கப்படவில்லை. அதுவரை ஒரு புலவரிடம் கேட்கலாம். | ok | Says the state and offers the working next step. |
| 95 | `COPY.discuss.failed` | அவை கூட இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள். | replace: `அவையைக் கூட்ட இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள்.` | States the failure and the retry step. |
| 96 | `COPY.discuss.allSilent` | எந்தப் புலவரும் சான்றுடன் பேச இயலவில்லை. தலைப்பை வேறு சொற்களில் முன்வையுங்கள். | replace: `எந்தப் புலவராலும் சான்றுடன் பேச இயலவில்லை. தலைப்பை வேறு சொற்களில் முன்வையுங்கள்.` | States the outcome and gives an actionable retry. |
| 97 | `COPY.discuss.setAside` | ஒதுக்கப்பட்டது | ok | One word for a rejected turn. |
| 98 | `COPY.discuss.respondsTo` | 1 உரைக்கு மறுமொழி | ok | Rendered with the speaker's name; dative `உரைக்கு` is correct. |
| 99 | `COPY.discuss.round` | சுற்று 1 | ok | Western digit, house rule. |
| 100 | `COPY.discuss.citedAll` | அவையில் காட்டிய பாடல்கள் | ok | Names the union of cited poems. |
| 101 | `COPY.discuss.again` | புதிய தலைப்பு | ok | Button for starting another topic. |
| 102 | `COPY.discuss.saved` | இந்த அவை பதிவுகளில் சேமிக்கப்பட்டது | ok | States where the record went. |
| 103 | `COPY.discuss.openRecord` | பதிவைத் திற | replace: `பதிவைத் திறவுங்கள்` | Same `திற` as the records screen. |

Totals: **16 ok · 6 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 82 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.title` |
| 84 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.placeholder` |
| 91 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.start` |
| 95 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.failed` |
| 96 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.allSilent` |
| 103 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.openRecord` |

## Acceptance criteria for #267

- [x] Every row in 82–103 has a recorded decision.
- [x] Interpolation placeholders preserved (`respondsTo`/`round` take arguments; samples rendered).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
