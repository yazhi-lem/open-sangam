# அவை — batch J Tamil copy decisions (rows 132–161)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #270** · **Rows: 132–161 (30)** · **Recorded: 2026-12-29**
**Scope:** pass 3 — the five poets' names and roles (132–141) and the topic groups (142–161). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **Poet names and roles match the corpus and the roster.** நக்கீரர் · ஔவையார் · கபிலர் · பரணர் · தொல்காப்பியர், with the role strings of `avaiCouncil.js`. Each role is two nouns joined by `-உம்`: what that poet speaks to.
2. **Topic sentences are full questions** a reader can send as-is, each pointing at a poet who has poems on that tiṇai (checked against the corpus `poet` field, 2026-12-07).

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 132 | `COUNCIL.nakkirar.name` | நக்கீரர் | ok | Convener's name as the corpus spells it. |
| 133 | `COUNCIL.nakkirar.role` | அவைத் தலைவர் | ok | Convener role; matches the launcher's `தலைமைப் புலவர்` chip (178) as a role label. |
| 134 | `COUNCIL.avvaiyar.name` | ஔவையார் | ok | Name. |
| 135 | `COUNCIL.avvaiyar.role` | அறமும் வாழ்வும் | ok | Aram and life; matches her topics. |
| 136 | `COUNCIL.kapilar.name` | கபிலர் | ok | Name. |
| 137 | `COUNCIL.kapilar.role` | குறிஞ்சியும் இயற்கையும் | ok | Tiṇai and nature; matches his topics (145, 156, 157). |
| 138 | `COUNCIL.paranar.name` | பரணர் | ok | Name. |
| 139 | `COUNCIL.paranar.role` | வரலாறும் காட்சியும் | ok | History and scene; matches his topics (148, 153, 158). |
| 140 | `COUNCIL.tholkappiyar.name` | தொல்காப்பியர் | ok | Name. |
| 141 | `COUNCIL.tholkappiyar.role` | இலக்கணமும் மரபும் | ok | Grammar and convention; matches his topics (144, 161, 162, 163). |
| 142 | `TOPIC_GROUPS[0].title` | அகம் | ok | Group name. |
| 143 | `TOPIC_GROUPS[0].hint` | காதலும் பிரிவும் | ok | Names what akam covers. |
| 144 | `TOPIC_GROUPS[0].topics[0].text` | முல்லையில் காத்திருத்தல்: தலைவி எப்படி ஆற்றியிருக்கிறாள்? | ok | Tiṇai's uripporul (இருத்தல் → காத்திருத்தல்) and a question. |
| 145 | `TOPIC_GROUPS[0].topics[1].text` | குறிஞ்சியில் களவுக் காதல்: இரவுக் குறியும் அதன் அச்சமும் | ok | Names களவு and the nightly sign. |
| 146 | `TOPIC_GROUPS[0].topics[2].text` | நெய்தலில் இரங்கல்: கடலும் கானலும் துயரைப் பேசுவது எப்படி? | ok | Correct uripporul (இரங்கல்) and a question. |
| 147 | `TOPIC_GROUPS[0].topics[3].text` | பாலையில் பிரிவு: வெம்மையும் வழியும் சொல்லும் பொருள் | ok | Correct uripporul (பிரிவு); names the wasteland. |
| 148 | `TOPIC_GROUPS[0].topics[4].text` | மருதத்தில் ஊடல்: தலைவியின் சினம் எப்படி வெளிப்படுகிறது? | ok | Correct uripporul (ஊடல்) and a question. |
| 149 | `TOPIC_GROUPS[1].title` | புறம் | ok | Group name. |
| 150 | `TOPIC_GROUPS[1].hint` | உறவும் மானமும் புகழும் வாழ்க்கை நெறியும் | ok | Updated for the மண்டபம்; covers the five puram topics. |
| 151 | `TOPIC_GROUPS[1].topics[2].text` | கொடை: பாரியும் கபிலரும் — புலவர்க்கும் வள்ளலுக்கும் உள்ள உறவு | ok | Names the two figures and the theme; dative `புலவர்க்கும்` correct. |
| 152 | `TOPIC_GROUPS[1].topics[3].text` | பதிற்றுப்பத்து: சேர மன்னரைக் கபிலரும் பரணரும் பாடிய முறை | ok | Names the work and both poets. |
| 153 | `TOPIC_GROUPS[1].topics[4].text` | போர்க்களமும் மறமும்: பரணர் பாடிய வெற்றியும் இழப்பும் | ok | Names the theme and the poet. |
| 154 | `TOPIC_GROUPS[2].title` | இயற்கை | ok | Group name. |
| 155 | `TOPIC_GROUPS[2].hint` | நிலமும் கருப்பொருளும் | ok | Land and its imagery. |
| 156 | `TOPIC_GROUPS[2].topics[0].text` | மழையும் அருவியும்: குறிஞ்சி மலையில் கார் காலம் | replace: `மழையும் அருவியும்: குறிஞ்சி மலையில் கூதிர் காலம்` | `கூதிர் காலம்` is குறிஞ்சி's classical பெரும்பொழுது, replacing `கார் காலம்`. |
| 157 | `TOPIC_GROUPS[2].topics[1].text` | யானையும் வேங்கை மலரும்: குறிஞ்சிப் பாடல்களின் உள்ளுறை | ok | Names two classic images and the device (உள்ளுறை). |
| 158 | `TOPIC_GROUPS[2].topics[2].text` | நெல்லும் நீர்த்துறையும்: மருத நில மக்களின் வாழ்க்கை | ok | Names மருதம்'s paddy and bathing-ghat imagery. |
| 159 | `TOPIC_GROUPS[3].title` | இலக்கணம் | ok | Group name. |
| 160 | `TOPIC_GROUPS[3].hint` | பொருளும் கூற்றும் | ok | Meaning (porul) and speaker (kūṟṟu); matches the grammar topics. |
| 161 | `TOPIC_GROUPS[3].topics[0].text` | முதல், கரு, உரி: ஒரு பாடலை எப்படிப் பிரித்துப் பார்ப்பது? | ok | Names the three divisions of முப்பொருள் and a question. |

Totals: **29 ok · 1 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 156 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].topics[0].text` |

## Acceptance criteria for #270

- [x] Every row in 132–161 has a recorded decision.
- [x] No interpolation placeholders in this range.
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
