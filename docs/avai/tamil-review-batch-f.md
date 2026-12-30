# அவை — batch F Tamil copy decisions (rows 70–81 and 172–178)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #266** · **Rows: 70–81, 172–178 (19)** · **Recorded: 2026-12-29**
**Scope:** pass 2 — the ask screen (70–81) and the launcher's routing-reason labels (172–178). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **One abstention phrase.** Row 77 was the last screen with its own abstention wording (`விடை தவிர்க்கப்பட்டது`). It now uses batch A's rule 3 phrase — `சான்று போதாமையால் புலவர் விலகி நின்றார்` — the same sentence as rows 168 and 191.
2. **Route labels are nouns, not sentences.** 172–178 are chips rendering the backend's `routing_reason` code; each names the reason and stays short.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 70 | `COPY.ask.title` | புலவரிடம் கேள் | replace: `புலவரிடம் கேளுங்கள்` | Screen title; same verb as the button (73). |
| 71 | `COPY.ask.choose` | யாரிடம் கேட்கலாம்? | ok | Question inviting the poet picker. |
| 72 | `COPY.ask.placeholder` | உங்கள் வினாவை எழுதுங்கள்… | ok | Honorific plural, as the rest of the app. |
| 73 | `COPY.ask.send` | வினவு | replace: `வினவுங்கள்` | The house button imperative for asking (batch A rule 2). |
| 74 | `COPY.ask.thinking` | 1 சான்று தேடுகிறார்… | ok | Rendered with the poet's name as the first argument; the sentence reads "«name» searches for evidence…". |
| 75 | `COPY.ask.empty` | 1 உங்கள் வினாவுக்குக் காத்திருக்கிறார். | ok | Rendered with the poet's name; verb-final. |
| 76 | `COPY.ask.tryThese` | இவற்றில் ஒன்றைக் கேட்கலாம் | ok | Invites the suggested-topic list below it. |
| 77 | `COPY.ask.abstained` | சான்று போதாமையால் விடை தவிர்க்கப்பட்டது | replace: `சான்று போதாமையால் புலவர் விலகி நின்றார்` | Blocker — a second abstention phrase where rows 168 and 191 already use this one (batch A rule 3). |
| 78 | `COPY.ask.cited` | சான்றுகள் | ok | Same word as the launcher's `COPY.ta.cited` (`FloatingAvai.jsx`). |
| 79 | `COPY.ask.newThread` | புதிய உரையாடல் | ok | Matches the records list wording (101 says புதிய தலைப்பு for a discussion). |
| 80 | `COPY.ask.toRecord` | பதிவாகக் காண் | replace: `பதிவாகக் காணுங்கள்` | Same `காண்` verb as 57 and 69. |
| 81 | `COPY.ask.offline` | அவை இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள். | replace: `அவையால் இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.` | Kaappiyan review (2026-12-29, #214): instrumental `அவையால்` with `இயலவில்லை`. Reference sentence for offline copy; rows 187 and 213 match it. |
| 172 | `ROUTE_LABELS.explicit_pulavar_selected.ta` | நேரடித் தேர்வு | ok | Names the reason: the reader picked a poet. |
| 173 | `ROUTE_LABELS.explicit_workflow_selected.ta` | தேர்ந்த பணிப்பாதை | replace: `தேர்ந்தெடுத்த பணிப்பாதை` | Names the reason: a workflow was picked. |
| 174 | `ROUTE_LABELS.greeting_or_meta.ta` | வாழ்த்து / தகவல் | ok | Greeting or meta message; the slash is a label separator, not prose. |
| 175 | `ROUTE_LABELS.verse_search_intent.ta` | பாடல் தேடல் | ok | Names the intent. |
| 176 | `ROUTE_LABELS.imagery_intent.ta` | காட்சிப் படிமம் | replace: `காட்சிப் படிமம்` | `படிமம்` replaces `உருவகம்` for imagery; mandatory sandhi `காட்சிப்`. |
| 177 | `ROUTE_LABELS.qa_commentary_intent.ta` | விளக்க உரை | ok | `உரை` is the project's word for commentary. |
| 178 | `ROUTE_LABELS.default_convener.ta` | தலைமைப் புலவர் | ok | Names the convener's default route. |

Totals: **12 ok · 7 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 70 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.title` |
| 73 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.send` |
| 77 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.abstained` |
| 80 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.toRecord` |
| 81 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.offline` |
| 173 | `frontend/src/components/avai/FloatingAvai.jsx` | `ROUTE_LABELS.explicit_workflow_selected.ta` |
| 176 | `frontend/src/components/avai/FloatingAvai.jsx` | `ROUTE_LABELS.imagery_intent.ta` |

## Acceptance criteria for #266

- [x] Every row in 70–81 and 172–178 has a recorded decision.
- [x] Interpolation placeholders preserved (`thinking`/`empty` take `name`; samples rendered).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
