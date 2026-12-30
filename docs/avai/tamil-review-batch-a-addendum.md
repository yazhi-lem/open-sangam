# அவை — batch A addendum: lettered launcher rows (192a–192i)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Parent: #261** · **Rows: 192a–192i (9)** · **Recorded: 2026-12-29**
**Scope:** the lettered rows `192a`–`192i` of [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § App surface strings — the Nakkirar welcome brief and the heading above the three palm-leaf suvadi prompts in `FloatingAvai.jsx`. They were added to the worksheet after [`tamil-review-batch-a.md`](tamil-review-batch-a.md) recorded rows 179–197 (which stay as recorded) and sit in batch A's range, so they are recorded here rather than in a new batch. Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md); batch A's four rules apply.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 192a | `COPY.ta.nakkirarBadge` | நக்கீரரின் வரவேற்பு | ok | Names the welcome badge; genitive `நக்கீரரின்` correct. |
| 192b | `COPY.ta.nakkirarName` | நக்கீரர் · அவைத் தலைவர் | ok | Name and role, as rows 132–133 and the launcher chip 178. |
| 192c | `COPY.ta.welcomeHome` | அவை மண்டபத்திற்கு வருக! சங்கப் புலவர் அவையில் உங்களை வரவேற்கிறேன். | ok | First-person greeting from the convener; dative sandhi correct. |
| 192d | `COPY.ta.welcomeBook` | நூலகப் பாடலை வாசிக்கும் உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | ok | Names where the reader came from; same sentence frame as 192c. |
| 192e | `COPY.ta.welcomeWorld` | ஐந்திணை உலகிலிருந்து வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | ok | As 192d, for the world. |
| 192f | `COPY.ta.welcomeArticles` | ஆய்வுக் கட்டுரைகள் வழி வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | ok | As 192d, for the essays; sandhi `ஆய்வுக்` correct. |
| 192g | `COPY.ta.briefAssembly` | ஐந்து புலவர்களும் ஓரணியில் கூடியுள்ளோம். தொடங்கிடக் கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொடுங்கள். | ok | States the five are convened and gives the next action; `ஓரணியில்` is native. |
| 192h | `COPY.ta.briefPoet` | இப்போது நீங்கள் தேர்ந்த புலவர் உங்களோடு உரையாடக் காத்திருக்கிறார். கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொட்டுத் தொடங்குங்கள். | replace: `இப்போது நீங்கள் தேர்ந்தெடுத்த புலவர் உங்களோடு உரையாடக் காத்திருக்கிறார். கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொட்டுத் தொடங்குங்கள்.` | Single-poet variant of 192g; honorific third person for the poet. |
| 192i | `COPY.ta.suvadisTitle` | தொடங்கிட மூன்று ஓலைச் சுவடிகள் | ok | Heading above the three prompts; matches 192g/192h. |

Totals: **8 ok · 1 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 192h | `frontend/src/components/avai/FloatingAvai.jsx` | `COPY.ta.briefPoet` |

## Acceptance criteria

- [x] Every lettered row 192a–192i in the launcher range has a recorded decision.
- [x] No interpolation placeholders in this range.
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
