# அவை — batch M Tamil copy decisions (rows 246–282)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #273** · **Rows: 246–282 (37)** · **Recorded: 2026-12-29**
**Scope:** pass 4, "lore" part 2 — the remaining world zones (246–261), the pre-read library (262–272) and the ஓலைச் சுவடி rows 273–282 (added 2026-12-18, after the batches were split, and reviewed here). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **Tiṇai uripporul terms match the corpus.** Each zone's theme carries its own tiṇai's uripporul: ஊடல் (மருதம் 247, final), இரங்கல் (நெய்தல் 249, final), பிரிதல் (பாலை 253, followed by தாங்குதல்), புணர்தல் (குறிஞ்சி 257, followed by மலைச் சூழல்), இருத்தல் (முல்லை 261, followed by பொறுமை).
2. **The சுவடி lead is true for an ask session too.** Row 274 said `அவை நிறைவுற்றது`, but the same leaf renders on a record where only one poet answered. It now says `உரையாடல் நிறைவுற்றது` with `உரைகளும் தொகுப்புரையும்`, which is true for both sessions.
3. **`மணித்துளி` for minute** (265) and `ஏடு` for one leaf (275), `படம்` for the saved image (279): native words, no loan.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 246 | `COPY.world.zones.marutham.name` | மருதம் | ok | Tiṇai name. |
| 247 | `COPY.world.zones.marutham.theme` | வயலும் நீரும், ஊர் வாழ்வு, ஊடல் | ok | Ends on மருதம்'s uripporul. |
| 248 | `COPY.world.zones.neithal.name` | நெய்தல் | ok | Tiṇai name. |
| 249 | `COPY.world.zones.neithal.theme` | கடற்கரை, கலம், இரங்கல் | ok | Ends on நெய்தல்'s uripporul. |
| 250 | `COPY.world.zones.puram.name` | புறக் கூடம் | ok | Gallery name; `கூடம்` = hall inside the world (batch L). |
| 251 | `COPY.world.zones.puram.theme` | தலைமை, கொடை, போர், புகழ் | ok | Four puram themes. |
| 252 | `COPY.world.zones.palai.name` | பாலை | ok | Tiṇai name. |
| 253 | `COPY.world.zones.palai.theme` | வறண்ட வழி, பிரிதல், தாங்குதல் | ok | Includes பாலை's uripporul (`பிரிதல்`). |
| 254 | `COPY.world.zones.commons.name` | கற்றல் முற்றம் | ok | Names the learning courtyard. |
| 255 | `COPY.world.zones.commons.theme` | நூலகம், கற்றல், படைப்பு | ok | Three activities of the commons. |
| 256 | `COPY.world.zones.kurinji.name` | குறிஞ்சி | ok | Tiṇai name. |
| 257 | `COPY.world.zones.kurinji.theme` | மலை வழிகள், புணர்தல், மலைச் சூழல் | ok | Includes குறிஞ்சி's uripporul (`புணர்தல்`). |
| 258 | `COPY.world.zones.agam.name` | அகக் கூடம் | ok | Gallery name; as 250. |
| 259 | `COPY.world.zones.agam.theme` | காதல், உணர்வு, உள்ளம் | ok | Three akam themes. |
| 260 | `COPY.world.zones.mullai.name` | முல்லை | ok | Tiṇai name. |
| 261 | `COPY.world.zones.mullai.theme` | காடும் மேய்ச்சலும், இருத்தல், பொறுமை | ok | Includes முல்லை's uripporul (`இருத்தல்`). |
| 262 | `COPY.library.title` | சங்க அறிவு நூலகம் | ok | Library name. |
| 263 | `COPY.library.lead` | மூன்று நாளுக்கு ஒரு முன்வாசிப்பு. அவைக்கு வருமுன் படித்து வாருங்கள். | replace: `மூன்று நாள்களுக்கு ஒரு முன்வாசிப்பு. அவைக்கு வருமுன் படித்து வாருங்கள்.` | States the cadence and the purpose. Kaappiyan review (2026-12-29, #214): plural agreement `நாள்களுக்கு` after `மூன்று`. |
| 264 | `COPY.library.next` | அடுத்த முன்வாசிப்பு 1 அன்று | ok | Rendered with the date argument; `அன்று` after the date is correct. |
| 265 | `COPY.library.minutes` | 1 மணித்துளி வாசிப்பு | ok | Rendered with the count; `மணித்துளி` is the native unit. |
| 266 | `COPY.library.all` | எல்லா முன்வாசிப்புகளும் | ok | Link label. |
| 267 | `COPY.library.empty` | இன்னும் முன்வாசிப்பு இல்லை. | ok | Empty state; same shape as 120. |
| 268 | `COPY.library.back` | நூலகம் | ok | Back label naming the destination. |
| 269 | `COPY.library.verses` | இதில் பேசப்படும் பாடல்கள் | ok | Section label for the cited poems. |
| 270 | `COPY.library.discuss` | இதைப் பற்றி அவையைக் கூட்டு | ok | CTA; same `கூட்டு` as 82. |
| 271 | `COPY.library.draft` | வரைவு: தமிழ் மீள்பார்வைக்குக் காத்திருக்கிறது | ok | Honest draft badge; `மீள்பார்வை` native. |
| 272 | `COPY.library.notFound` | இந்த முன்வாசிப்பு கிடைக்கவில்லை, அல்லது அதன் நாள் இன்னும் வரவில்லை. | ok | Names both reasons. |
| 273 | `COPY.suvadi.title` | ஓலைச் சுவடி | ok | Names the palm-leaf bundle. |
| 274 | `COPY.suvadi.lead` | அவை நிறைவுற்றது. அதன் சுருக்கம் இதோ ஓலைச் சுவடியாக: ஒவ்வொரு புலவரின் இறுதி உரையும் தொகுப்புரையும் சான்றுப் பாடல்களும். | replace: `உரையாடல் நிறைவுற்றது. அதன் சுருக்கம் இதோ ஓலைச் சுவடியாக: உரைகளும் தொகுப்புரையும் சான்றுப் பாடல்களும்.` | Blocker — the same lead renders on an ask record where no அவை sat; `உரையாடல்` and `உரைகள்` are true for both an அவை and a single-poet ask. |
| 275 | `COPY.suvadi.leaves` | 1 ஏடு கொண்ட சுவடி | ok | Function handles `ஏடு` / `ஏடுகள்`; `ஏடு` is the leaf word. |
| 276 | `COPY.suvadi.question` | வினா | ok | Leaf heading; one word with 107/129. |
| 277 | `COPY.suvadi.silent` | சான்றுடன் பேச இயலாமையால் விலகி நின்றார். | ok | Row 168 `சான்று போதாமையால் விலகி நின்றார்` is the reference sentence; rows 77 and 191 follow it, rows 16 and 47 use the same verb `விலகி நில்`, and row 277 shares the ending `விலகி நின்றார்`. |
| 278 | `COPY.suvadi.colophon` | சங்கப் பாடல்களைச் சான்றாகக் கொண்டு, செயற்கை நுண்ணறிவுப் புலவர்கள் உரைத்தவை இவை. ஆய்வுக்கு மூலப் பாடலைப் படித்து உறுதிசெய்க. | ok | States the text is machine-made and points to the source poem. |
| 279 | `COPY.suvadi.download` | சுவடியைப் படமாகப் பதிவிறக்கு | ok | `படம்` is the plain word for the saved image. |
| 280 | `COPY.suvadi.share` | சுவடியைப் பகிர் | ok | Button imperative. |
| 281 | `COPY.suvadi.drawing` | சுவடி எழுதப்படுகிறது… | ok | Present progress while the image draws. |
| 282 | `COPY.suvadi.failed` | சுவடியைப் படமாக்க இயலவில்லை. மீண்டும் முயலுங்கள். | ok | States the failure and the retry step. |

Totals: **35 ok · 2 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 263 | `frontend/src/data/avaiCouncil.js` | `COPY.library.lead` |
| 274 | `frontend/src/data/avaiCouncil.js` | `COPY.suvadi.lead` |

## Acceptance criteria for #273

- [x] Every row in 246–282 has a recorded decision, including the ஓலைச் சுவடி rows 273–282.
- [x] Interpolation placeholders preserved (`next`/`minutes`/`leaves` take arguments; samples rendered).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
