# அவை — batch K Tamil copy decisions (rows 162–171)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #271** · **Rows: 162–171 (10)** · **Recorded: 2026-12-29**
**Scope:** pass 3 — the last two grammar topics (162–163), the discussion stage labels (164–166) and the rejection labels (167–171). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **One abstention phrase across the app.** Row 168 `சான்று போதாமையால் விலகி நின்றார்` is the reference sentence; rows 16, 47, 77, 168, 191 and 277 use it or its finite-verb form.
2. **Rejection labels are full statements**, not bare codes: each says what happened to that turn. They render as-is from the backend `TurnRejection` enum, never translated by the client.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 162 | `TOPIC_GROUPS[3].topics[1].text` | தோழியின் கூற்று: அகப்பாடல்களில் அவள் ஆற்றும் பங்கு | ok | Names the device and the role; `ஆற்றும் பங்கு` is idiomatic. |
| 163 | `TOPIC_GROUPS[3].topics[2].text` | உள்ளுறையும் இறைச்சியும்: மறைத்துச் சொல்லும் நுட்பம் | ok | Pairs the two devices the grammar poems use. |
| 164 | `STAGE_LABELS.opening` | தொடக்க உரை | ok | Stage label; matches 86 and 48. |
| 165 | `STAGE_LABELS.challenge` | மறுமொழிச் சுற்று | ok | Stage label; matches 87–88. |
| 166 | `STAGE_LABELS.summary` | நக்கீரர் தொகுப்புரை | ok | Names the convener and the summary (50). |
| 167 | `REJECTION_LABELS.no_own_evidence` | தம் பாடல்களில் சான்று கிட்டவில்லை | ok | States the cause (no evidence in the poet's own poems). |
| 168 | `REJECTION_LABELS.abstained` | சான்று போதாமையால் விலகி நின்றார் | ok | The reference abstention sentence (batch A rule 3). |
| 169 | `REJECTION_LABELS.harness_rejected` | முப்பால் நெறி இந்த உரையை ஏற்கவில்லை | ok | Names the முப்பால் check as the reason the turn was set aside. |
| 170 | `REJECTION_LABELS.not_own_poems` | தம் பாடலைச் சான்றாகக் காட்டவில்லை | ok | States the cause; matches 46. |
| 171 | `REJECTION_LABELS.speaker_error` | இம்முறை பேச இயலவில்லை | ok | Generic failure that claims no cause it does not know. |

Totals: **10 ok · 0 replace · 0 remove.**

## Replacements in code

None.

## Acceptance criteria for #271

- [x] Every row in 162–171 has a recorded decision.
- [x] No interpolation placeholders in this range.
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
