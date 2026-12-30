# அவை — batch L Tamil copy decisions (rows 218–245 and 236a–236r)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #272** · **Rows: 218–245 + 236a–236r (42)** · **Recorded: 2026-12-29**
**Scope:** pass 4, "lore" part 1 — the அகம் / புறம் mode copy (218–226), the மண்டபம் (227–236), the lettered மண்டபம் rows added with ஔவை உலகம் (236a–236r) and the world buttons (240–245). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## What the batch settles

1. **One word for the hall: மண்டபம்.** It is attested in முல்லைப்பாட்டு; `மன்றம்` was the alternative and is not used anywhere in the app, so there is no second name to drift.
2. **`கூடம்` names a zone gallery** (`அகக் கூடம்`, `புறக் கூடம்`) — a hall inside the world; the main hall stays மண்டபம்.
3. **`ஊர்` in the புறம் traits** carries the public world the sketch meant by "common"; `பொது` already says "public", so nothing is lost.
4. **One return label.** Row 241 was `மண்டபத்தருகே செல்` ("go near the mandapam"); the button returns into the hall, so it is `மண்டபத்திற்குச் செல்லுங்கள்`.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 218 | `COPY.modes.label` | அகமா புறமா | ok | Screen-reader label of the switch; the two room names. |
| 219 | `COPY.modes.agam.name` | அகம் | ok | Room and theme name. |
| 220 | `COPY.modes.agam.traits` | இருள் · உள் · மறை · தன்னுள் | ok | Four traits from the sketch; all native. |
| 221 | `COPY.modes.agam.lead` | அகம் உங்கள் உள்ளத்தைத் தாங்கும். தனிவாழ்விலும் காதலிலும் சங்க அகப்பாடல்கள் துணை நிற்கும். | ok | Says what the room holds; honorific plural. |
| 222 | `COPY.modes.agam.switchTo` | அகத்துக்குச் செல் | replace: `அகத்துக்குச் செல்லுங்கள்` | Dative sandhi correct; tooltip only. |
| 223 | `COPY.modes.puram.name` | புறம் | ok | Room and theme name. |
| 224 | `COPY.modes.puram.traits` | ஒளி · வெளி · பொது · ஊர் | ok | Light, outer, public, the common world (see above). |
| 225 | `COPY.modes.puram.lead` | புறம் வெளியுலகின் அவை. உறவு, மானம், புகழ், வாழ்க்கைத் திறன் எல்லாம் சங்கப் பாடல்களிலிருந்து எடுத்து, அன்றாட வாழ்வுக்கு வழி காட்டும். | replace: `புறம் வெளியுலகின் அவை. உறவு, மானம், புகழ், வாழ்க்கைத் திறன் ஆகியவற்றைச் சங்கப் பாடல்களிலிருந்து எடுத்து, அன்றாட வாழ்வுக்கு வழி காட்டும்.` | Names the domain and the purpose; clean sandhi. |
| 226 | `COPY.modes.puram.switchTo` | புறத்துக்குச் செல் | replace: `புறத்துக்குச் செல்லுங்கள்` | As 222. |
| 227 | `COPY.mandapam.title` | அவை மண்டபம் | ok | `மண்டபம்` attested in முல்லைப்பாட்டு; one word for the hall. |
| 228 | `COPY.mandapam.motto` | உணர்ந்து வாழ் | replace: `உணர்ந்து வாழுங்கள்` | Renders the sketch's "Experience & Live" as two imperatives. |
| 230 | `COPY.mandapam.sceneLabel` | முப்பது கல் தூண்கள் இரு நிலைக் கூரைகளைத் தாங்கும் அவை மண்டபம். உச்சித் தாமரையின் மேல் ஒளிபுகும் குமிழி மிதக்கிறது. சுற்றிலும் ஐந்திணை நிலங்கள். | ok | Screen-reader description; matches the built scene's counts. |
| 231 | `COPY.mandapam.enter` | மண்டபத்துள் நுழை | replace: `மண்டபத்துள் நுழையுங்கள்` | Locative `மண்டபத்துள்` correct. |
| 232 | `COPY.mandapam.back` | முகப்புக்குத் திரும்பு | replace: `முகப்புக்குத் திரும்புங்கள்` | Names the destination. |
| 233 | `COPY.mandapam.dragHint` | இழுத்துச் சுற்றிப் பாருங்கள் · விசைகளால் நகரலாம் | ok | Two ways to move; honorific plural. |
| 234 | `TOPIC_GROUPS[1].topics[0].text` | நல்ல ஊர் எது? “எவ்வழி நல்லவர் ஆடவர்” — ஔவை சொல்லும் வாழ்க்கை நெறி | ok | Quote and traditional attribution stated as tradition. |
| 235 | `TOPIC_GROUPS[1].topics[1].text` | தன்மானம்: “எத்திசைச் செல்லினும் அத்திசைச் சோறே” — தலைநிமிர்ந்து வாழ்வது எப்படி? | replace: `தன்மானம்: “எத்திசைச் செலினும் அத்திசைச் சோறே” — தலைநிமிர்ந்து வாழ்வது எப்படி?` | As 234; matches `purananooru_206.json` (`செலினும்`). |
| 236 | `COPY.mandapam.pillars` | முப்பது கல் தூண்கள் | ok | Count matches the scene (20 outer + 10 inner). |
| 236a | `COPY.mandapam.views.mandapam` | மண்டபம் | ok | Camera preset name. |
| 236b | `COPY.mandapam.views.peak` | அவை உச்சி | ok | Names the debate circle at the top. |
| 236c | `COPY.mandapam.views.gopuram` | தாமரைக் கோபுரம் | ok | Sandhi `தாமரைக்` correct before `கோபுரம்`. |
| 236d | `COPY.mandapam.views.world` | உலகம் | ok | Preset name. |
| 236e | `COPY.mandapam.controls.up` | மேலே செல் | replace: `மேலே செல்லுங்கள்` | Control label. |
| 236f | `COPY.mandapam.controls.down` | கீழே செல் | replace: `கீழே செல்லுங்கள்` | Pairs with 236e. |
| 236g | `COPY.mandapam.controls.zoomIn` | அருகே காண் | replace: `அருகே காணுங்கள்` | Same `காண்` verb as the other camera labels. |
| 236h | `COPY.mandapam.controls.zoomOut` | தொலைவில் காண் | replace: `தொலைவில் காணுங்கள்` | Pairs with 236g. |
| 236i | `COPY.mandapam.controls.orbit` | சுழற்சி | ok | Names the toggle. |
| 236j | `COPY.mandapam.controls.lamps` | விளக்கு | ok | Names what the toggle lights. |
| 236k | `COPY.mandapam.controls.reset` | தொடக்கக் காட்சி | ok | Names the view it returns to; `காட்சி` as in 59. |
| 236l | `COPY.mandapam.controls.close` | மூடு | replace: `மூடுங்கள்` | Polite plural; launcher's close (180) stayed `மூடு`. |
| 236m | `COPY.mandapam.interactive.bubbleTitle` | அவைக் குமிழி | ok | Names the bubble; sandhi `அவைக்` correct. |
| 236n | `COPY.mandapam.interactive.bubbleNote` | தாமரைக் கோபுரத்தின் மேல் மிதக்கும் ஒளிபுகும் குமிழி. அவை கூடும் இடத்தின் அடையாளம். | ok | Says what it is and what it marks. |
| 236o | `COPY.mandapam.interactive.lampTitle` | குத்துவிளக்கு | ok | Names the bronze lamp. |
| 236p | `COPY.mandapam.interactive.lampOn` | அவை விளக்குகள் எரிகின்றன | ok | State notice; present tense. |
| 236q | `COPY.mandapam.interactive.lampOff` | அவை விளக்குகள் அணைந்துள்ளன | ok | Pairs with 236p. |
| 236r | `COPY.mandapam.interactive.askPoet` | இப்புலவரிடம் கேள் | replace: `இப்புலவரிடம் கேளுங்கள்` | CTA from a seat; same verb as 70. |
| 240 | `COPY.world.showWorld` | உலகை முழுதாகக் காண் | replace: `உலகை முழுதாகக் காணுங்கள்` | Button: pull back to the whole world. |
| 241 | `COPY.world.showMandapam` | மண்டபத்தருகே செல் | replace: `மண்டபத்திற்குச் செல்லுங்கள்` | Blocker — "go near the mandapam" is not the return action; the dative `மண்டபத்திற்குச் செல்லுங்கள்` names going back into it (polite plural matching batch L). |
| 242 | `COPY.world.zones.centre.name` | மைய அவை | ok | Zone name. |
| 243 | `COPY.world.zones.centre.theme` | நேரடிச் சொற்போர், பொது அவைகள் | ok | Names debate and public assemblies. |
| 244 | `COPY.world.zones.welcome.name` | வரவேற்புச் சோலை | ok | Zone name; sandhi `வரவேற்புச்` correct. |
| 245 | `COPY.world.zones.welcome.theme` | வழிகாட்டல், ஓய்வு, எல்லோர்க்கும் வழி | ok | Names guidance, rest and the open path. |

Totals: **27 ok · 15 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 222 | `frontend/src/data/avaiCouncil.js` | `COPY.modes.agam.switchTo` |
| 225 | `frontend/src/data/avaiCouncil.js` | `COPY.modes.puram.lead` |
| 226 | `frontend/src/data/avaiCouncil.js` | `COPY.modes.puram.switchTo` |
| 228 | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.motto` |
| 231 | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.enter` |
| 232 | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.back` |
| 235 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[1].topics[1].text` |
| 236e | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.controls.up` |
| 236f | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.controls.down` |
| 236g | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.controls.zoomIn` |
| 236h | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.controls.zoomOut` |
| 236l | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.controls.close` |
| 236r | `frontend/src/data/avaiCouncil.js` | `COPY.mandapam.interactive.askPoet` |
| 240 | `frontend/src/data/avaiCouncil.js` | `COPY.world.showWorld` |
| 241 | `frontend/src/data/avaiCouncil.js` | `COPY.world.showMandapam` |

## Acceptance criteria for #272

- [x] Every row in 218–245 has a recorded decision, including the lettered rows 236a–236r added with ஔவை உலகம்.
- [x] No interpolation placeholders in this range.
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).
