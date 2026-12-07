# Tiṇai data — Tolkappiyam sutra review

Status: draft · Owner: open-sangam maintainers · Issue: #155
Scope: the curated முப்பொருள் in `data/knowledge/conventions.json` and its sutra
mapping in `data/knowledge/tolkappiyam_refs.json`. Nothing here is signed off.

## What this prepares

`conventions.json` was transcribed from a secondary blog. #155 asks for each
முதற்பொருள் / உரிப்பொருள் value to carry a Tolkappiyam sutra and the exact line,
and for a native Tamil reviewer to sign off. `tolkappiyam_refs.json` now lists
**every value** (138 items) with the sutra that supports it, a status,
and a note. The runtime does not read the file yet; a test keeps it in step with
`conventions.json`.

Edition used for the checks: [தொல்காப்பியம் பொருளதிகாரம் — நச்சினார்க்கினியர் உரை (Project Madurai pm0500)](https://projectmadurai.org/pm_etexts/utf8/pmuni0500_01.html).
அகத்திணையியல் nūrpā numbers as printed in this edition; other editions number differently, so a reviewer must record the edition with each number. Checked: 2026-12-06 — agam_2, 5 (lines 1–2), 6, 7, 8 read on the page; agam_9 seen as a cross-reference only.

## Findings that need a decision

1. **பாலை has no land in Tolkappiyam** (`agam_2`). The stored நிலம் wording
   matches சிலப்பதிகாரம், காடுகாண் காதை. Decide whether Avai cites the epic or
   says the grammar gives பாலை no land.
2. **நிலம் wording is a later gloss.** "மலையும் மலை சார்ந்த இடமும்" is not the
   sutra's "சேயோன் மேய மைவரை உலகம்". Decide whether to keep the gloss as display
   text with the sutra as citation.
3. **மருதம் deity.** The sutra says வேந்தன்; the data says இந்திரன்
   (commentators' identification).
4. **Seasons for மருதம் and நெய்தல்.** No sutra assigns them a பெரும்பொழுது; "all six"
   is commentary. 12 values affected.
5. **கருப்பொருள்.** The karu sutra names eight categories and "அவ்வகை பிறவும்". The
   data's people, village, water, flower and pan come from later grammars, and no
   specific value (முருகன், தினை, கிளி …) is in the sutra. 60 karupporul values are
   `category_only` and 41 karupporul values are `not_in_tolkappiyam` (53 across all
   elements, counting the 12 மருதம் and நெய்தல் season values); each needs a primary source
   (for example நம்பி அகப்பொருள் விளக்கம் or a named commentary).
6. **உரிப்பொருள்.** The five are in one sutra; which tiṇai gets which is commentary.

## Sutras

| Key | Number | Text | Text checked | Number checked |
|---|---|---|---|---|
| `agam_2` | அகத்திணையியல் 2 | நடுவண் ஐந்திணை நடுவண தொழியப் / படுதிரை வையம் பாத்திய பண்பே | yes | yes |
| `agam_5` | அகத்திணையியல் 5 | மாயோன் மேய காடுறை உலகமுஞ் / சேயோன் மேய மைவரை உலகமும் / வேந்தன் மேய தீம்புனல் உலகமும் / வருணன் மேய பெருமணல் உலகமும் / முல்லை குறிஞ்சி மருதம் நெய்தல் எனச் / சொல்லிய முறையாற் சொல்லவும் படுமே | no | yes |
| `agam_6` | அகத்திணையியல் 6 | காரும் மாலையும் முல்லை / குறிஞ்சி கூதிர் யாமம் என்மனார் புலவர் | yes | yes |
| `agam_7` | அகத்திணையியல் 7 | பனியெதிர் பருவமும் உரித்தென மொழிப | yes | yes |
| `agam_8` | அகத்திணையியல் 8 | வைகுறு விடியன் மருதம் ஏற்பாடு / நெய்தல் ஆதல் மெய்பெறத் தோன்றும் | yes | yes |
| `agam_9` | அகத்திணையியல் 9 | நடுவுநிலைத் திணையே நண்பகல் வேனிலொடு / முடிவுநிலை மருங்கின் முன்னிய நெறித்தே | no | yes |
| `agam_pinpani` | — (find) | பின்பனி தானும் உரித்தென மொழிப | no | no |
| `agam_uri` | — (find) | புணர்தல் பிரிதல் இருத்தல் இரங்கல் / ஊடல் இவற்றின் நிமித்தம் என்றிவை / தேருங் காலைத் திணைக்குரிப் பொருளே | no | no |
| `agam_karu` | — (find) | தெய்வம் உணாவே மா மரம் புள் பறை / செய்தி யாழின் பகுதியொடு தொகைஇ / அவ்வகை பிறவும் கரு என மொழிப | no | no |

Lines marked "no" were written from memory and must be read against the edition.

## Reviewer checklist

Status counts: category_only 60, mapped_unverified 19, needs_reviewer_decision 1, not_in_tolkappiyam 53, wording_differs 5.
Meanings are in `tolkappiyam_refs.json` → `statuses`.

### Needs a decision

- [ ] பாலை · mudhalporul.nilam = **குறிஞ்சியும் முல்லையும் தம் இயல்பில் இருந்து மாறிய நிலை** → `agam_2` — Tolkappiyam gives பாலை no land of its own. The stored wording matches சிலப்பதிகாரம், காடுகாண் காதை (முல்லையும் குறிஞ்சியும் முறைமையில் திரிந்து…); cite that as the source and agam_2 for the absence.

### Wording differs from the sutra

- [ ] குறிஞ்சி · mudhalporul.nilam = **மலையும் மலை சார்ந்த இடமும்** → `agam_5` — The stored value is a later gloss, not the sutra's wording; keep it as the display value and cite the sutra, or replace it — reviewer decides.
- [ ] முல்லை · mudhalporul.nilam = **காடும் காடு சார்ந்த இடமும்** → `agam_5` — The stored value is a later gloss, not the sutra's wording; keep it as the display value and cite the sutra, or replace it — reviewer decides.
- [ ] மருதம் · mudhalporul.nilam = **வயலும் வயல் சார்ந்த இடமும்** → `agam_5` — The stored value is a later gloss, not the sutra's wording; keep it as the display value and cite the sutra, or replace it — reviewer decides.
- [ ] மருதம் · karupporul.deity = **இந்திரன்** → `agam_5` — The sutra names வேந்தன்; the data's இந்திரன் is the commentators' identification.
- [ ] நெய்தல் · mudhalporul.nilam = **கடலும் கடல் சார்ந்த இடமும்** → `agam_5` — The stored value is a later gloss, not the sutra's wording; keep it as the display value and cite the sutra, or replace it — reviewer decides.

### Sutra found, text or number to confirm

- [ ] குறிஞ்சி · mudhalporul.perumpozhudhu = **குளிர்காலம்** → `agam_6` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] குறிஞ்சி · mudhalporul.perumpozhudhu = **முன்பனிக்காலம்** → `agam_7` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] குறிஞ்சி · mudhalporul.sirupozhudhu = **யாமம்** → `agam_6`
- [ ] குறிஞ்சி · uripporul.ta = **புணர்தலும் புணர்தல் நிமித்தமும்** → `agam_uri` — The five உரிப்பொருள்கள் are in the sutra; the tiṇai each belongs to is commentary.
- [ ] குறிஞ்சி · karupporul.deity = **முருகன்** → `agam_5` — Sutra names the deity by epithet (மாயோன், சேயோன்).
- [ ] முல்லை · mudhalporul.perumpozhudhu = **கார்காலம்** → `agam_6` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] முல்லை · mudhalporul.sirupozhudhu = **மாலை** → `agam_6`
- [ ] முல்லை · uripporul.ta = **இருத்தலும் இருத்தல் நிமித்தமும்** → `agam_uri` — The five உரிப்பொருள்கள் are in the sutra; the tiṇai each belongs to is commentary.
- [ ] முல்லை · karupporul.deity = **திருமால்** → `agam_5` — Sutra names the deity by epithet (மாயோன், சேயோன்).
- [ ] மருதம் · mudhalporul.sirupozhudhu = **வைகறை** → `agam_8`
- [ ] மருதம் · uripporul.ta = **ஊடலும் ஊடல் நிமித்தமும்** → `agam_uri` — The five உரிப்பொருள்கள் are in the sutra; the tiṇai each belongs to is commentary.
- [ ] நெய்தல் · mudhalporul.sirupozhudhu = **எற்பாடு** → `agam_8`
- [ ] நெய்தல் · uripporul.ta = **இரங்கலும் இரங்கல் நிமித்தமும்** → `agam_uri` — The five உரிப்பொருள்கள் are in the sutra; the tiṇai each belongs to is commentary.
- [ ] நெய்தல் · karupporul.deity = **வருணன்** → `agam_5`
- [ ] பாலை · mudhalporul.perumpozhudhu = **இளவேனிற்காலம்** → `agam_9` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] பாலை · mudhalporul.perumpozhudhu = **முதுவேனிற்காலம்** → `agam_9` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] பாலை · mudhalporul.perumpozhudhu = **பின்பனிக்காலம்** → `agam_pinpani` — Modern season name for the sutra's term; confirm the equivalence.
- [ ] பாலை · mudhalporul.sirupozhudhu = **நண்பகல்** → `agam_9`
- [ ] பாலை · uripporul.ta = **பிரிதலும் பிரிதல் நிமித்தமும்** → `agam_uri` — The five உரிப்பொருள்கள் are in the sutra; the tiṇai each belongs to is commentary.

### Not in Tolkappiyam — needs its real source

- [ ] குறிஞ்சி · karupporul.people = **குறவன்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] குறிஞ்சி · karupporul.people = **குறத்தி** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] குறிஞ்சி · karupporul.village = **சிறுகுடி** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] குறிஞ்சி · karupporul.water = **சுனை நீர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] குறிஞ்சி · karupporul.flower = **குறிஞ்சி** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] குறிஞ்சி · karupporul.pan = **குறிஞ்சிப்பண்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.people = **இடையர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.people = **இடைச்சியர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.village = **பாடி** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.village = **சேரி** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.water = **காட்டாறு** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.flower = **முல்லை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.flower = **பிடவு** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] முல்லை · karupporul.pan = **சாதாரிப்பண்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **இளவேனிற்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **முதுவேனிற்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **கார்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **குளிர்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **முன்பனிக்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · mudhalporul.perumpozhudhu = **பின்பனிக்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] மருதம் · karupporul.people = **உழவர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.people = **உழத்தியர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.village = **ஊர்கள்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.water = **ஆறு** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.water = **பொய்கை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.flower = **கழுநீர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.flower = **தாமரை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] மருதம் · karupporul.pan = **மருதப்பண்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **இளவேனிற்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **முதுவேனிற்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **கார்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **குளிர்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **முன்பனிக்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · mudhalporul.perumpozhudhu = **பின்பனிக்காலம்** → `—` — No sutra assigns a பெரும்பொழுது to this tiṇai; 'all six seasons' is the commentators' reading. Name the commentary as the source.
- [ ] நெய்தல் · karupporul.people = **பரதர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.people = **பரத்தியர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.village = **பட்டினம்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.village = **பாக்கம்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.water = **மணல்கிணறு** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.water = **உவர்க்குழிநீர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.flower = **நெய்தல்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.flower = **தாழை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] நெய்தல் · karupporul.pan = **செவ்வழிப்பண்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.deity = **கொற்றவை** → `—` — கொற்றவை for பாலை comes from later works; name the source.
- [ ] பாலை · karupporul.people = **எயினர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.people = **எயிற்றியர்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.village = **பறந்தலை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.village = **குறும்பு** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.water = **கூவல்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.water = **வற்றிய சுனை** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.flower = **மரா** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.flower = **குரா** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.
- [ ] பாலை · karupporul.pan = **பஞ்சுரப்பண்** → `—` — Category not in the karu sutra; it comes from later grammars. Name the source.

### Category only

60 karupporul values (per tiṇai: குறிஞ்சி 12, முல்லை 12, மருதம் 12, நெய்தல் 12, பாலை 12) sit under
`agam_karu`. Each needs a primary source for the value itself.

## How to sign off

For each item: confirm or correct the value, set `sutra` and the edition's
number, paste the exact line into `sutras.<key>.text`, set `text_checked` and
`number_checked`, and change `status` to `mapped_verified` and `native_review`
to the reviewer's name and date. Then update the matching `sources` entry in
`conventions.json` (`source_type`, `source_reviewed: true`) and close #155.
