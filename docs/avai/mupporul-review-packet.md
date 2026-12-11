# முப்பொருள் source review packet (#155)

Status: provisional
Expires: 2027-03-31
Owner: open-sangam maintainers
Scope: the curated முப்பொருள் in `data/knowledge/conventions.json` — every value, its citation, and what is still uncited. Companion to #155.
Verified: 2026-12-08 against `data/knowledge/conventions.json` and the Tolkappiyam transcription cited below

## What this file is for

Every value in `conventions.json` needs two independent things before #155 closes:

1. **a source** — a Tolkappiyam line, quoted exactly, with a sutra number and the edition it was read in;
2. **a reviewer** — a Tamil speaker who has read the value against that line and signed it off.

Step 1 is now recorded in the data. Step 2 has not happened: every source still carries
`source_reviewed: false`, and `agents/avai/schemas.py` refuses to let it be flipped without
`reviewed_by`, `reviewed_on` and an edition. `backend/python/tests/test_mupporul_citations.py`
fails if a value ends up with neither a primary citation nor a declared gap.

## How to record a sign-off

For each value you have checked, in the matching section of `conventions.json`:

```json
"source_reviewed": true,
"reviewed_by": "<your name>",
"reviewed_on": "YYYY-MM-DD",
"verification_note": "Checked against <edition>, sutra <n>, on <date>. <what changed, if anything>"
```

Then update `agents/avai/tests/test_mupporul_sources.py::test_nothing_in_the_shipped_data_claims_a_review` —
that test exists so a review claim is a deliberate act, not a quiet boolean. Do not flip a flag to
make a red test green: the test is the thing telling the truth.

## The cited edition

`tolkappiyam_akattinaiyiyal_sN` sources quote the Wikisource transcription of
தொல்காப்பியம் பொருளதிகாரம் அகத்திணையியல் — <https://ta.wikisource.org/?curid=1377>, pageid 1377,
revision 1394119 (2021-09-19). **That page names no printed edition**, so the sutra numbers below
are that transcription's numbering. Locating each line in a printed edition is part of the review.

## The sutras quoted

- **4** — முதல் எனப்படுவது நிலம் பொழுது இரண்டின் / இயல்பு என மொழிப இயல்பு உணர்ந்தோரே. — *not cited by a value: the definition of முதல்பொருள் (நிலம் + பொழுது); no single value cites it*
- **5** — மாயோன் மேய காடு உறை உலகமும் / சேயோன் மேய மை வரை உலகமும் / வேந்தன் மேய தீம் புனல் உலகமும் / வருணன் மேய பெரு மணல் உலகமும் / முல்லை குறிஞ்சி மருதம் நெய்தல் எனச் / சொல்லிய முறையான் சொல்லவும் படுமே.
- **6** — காரும் மாலையும் முல்லை.
- **7** — குறிஞ்சி, / கூதிர் யாமம் என்மனார் புலவர்.
- **8** — பனி எதிர் பருவமும் உரித்து என மொழிப.
- **9** — வைகறை விடியல் மருதம்.
- **10** — எற்பாடு, / நெய்தல் ஆதல் மெய் பெறத் தோன்றும்.
- **11** — நடுவுநிலைத் திணையே நண்பகல் வேனிலொடு / முடிவு நிலை மருங்கின் முன்னிய நெறித்தே. — *not cited by a value: names நண்பகல் / வேனில் for the middle tiṇai; see the marutam and neytal perumpozhudhu gaps*
- **12** — பின்பனிதானும் உரித்து என மொழிப. — *not cited by a value: names பின்பனி for the middle tiṇai; see the same gaps*
- **13** — இரு வகைப் பிரிவும் நிலை பெறத் தோன்றலும் / உரியது ஆகும் என்மனார் புலவர்.
- **16** — புணர்தல் பிரிதல் இருத்தல் இரங்கல் / ஊடல் அவற்றின் நிமித்தம் என்றிவை / தேரும் காலை திணைக்கு உரிப்பொருளே.
- **20** — தெய்வம் உணாவே மா மரம் புள் பறை / செய்தி யாழின் பகுதியொடு தொகைஇ / அவ் வகை பிறவும் கரு என மொழிப.
- **21** — எந் நில மருங்கின் பூவும் புள்ளும் / அந் நிலம் பொழுதொடு வாரா ஆயினும் / வந்த நிலத்தின் பயத்த ஆகும்.

## Value by value

### குறிஞ்சி (`kurinji`)

| Value | Primary citation | Status |
|---|---|---|
| `nilam` | sutra 5 | cited; not reviewed |
| `perumpozhudhu` | sutra 7, 8 | cited; not reviewed |
| `sirupozhudhu` | sutra 7 | cited; not reviewed |
| `bird`, `deity`, `drum`, `flower`, `food`, `tree`, `yazh` | sutra 20, 21 | cited; not reviewed |
| `people`, `village`, `water`, `animal`, `pan`, `work` | — | **gap**: Tolkappiyam 20 names the categories (தெய்வம், உணா, மா மரம், புள், பறை, செய்தி, யாழின் பகுதி, பிறவும்) but not the items listed under them here (முருகன், வேங்கை, கிளி…). The 13-category split and every specific item still rest on the section-level secondary source, so there is no per-value primary quote yet for people, village, water, animal, pan and work (flower and bird are covered by sutra 21). |
| `ta` | sutra 16 | cited; not reviewed |

### முல்லை (`mullai`)

| Value | Primary citation | Status |
|---|---|---|
| `nilam` | sutra 5 | cited; not reviewed |
| `perumpozhudhu` | sutra 6 | cited; not reviewed |
| `sirupozhudhu` | sutra 6 | cited; not reviewed |
| `bird`, `deity`, `drum`, `flower`, `food`, `tree`, `yazh` | sutra 20, 21 | cited; not reviewed |
| `people`, `village`, `water`, `animal`, `pan`, `work` | — | **gap**: Tolkappiyam 20 names the categories (தெய்வம், உணா, மா மரம், புள், பறை, செய்தி, யாழின் பகுதி, பிறவும்) but not the items listed under them here (முருகன், வேங்கை, கிளி…). The 13-category split and every specific item still rest on the section-level secondary source, so there is no per-value primary quote yet for people, village, water, animal, pan and work (flower and bird are covered by sutra 21). |
| `ta` | sutra 16 | cited; not reviewed |

### மருதம் (`marutam`)

| Value | Primary citation | Status |
|---|---|---|
| `nilam` | sutra 5 | cited; not reviewed |
| `perumpozhudhu` | — | **gap**: Sutras 9-12 assign வைகறை (marutam), எற்பாடு (neytal), நண்பகல் with வேனில், and பின்பனி to the middle tiṇai; they do not give marutam all six seasons. The six-season list comes from the secondary source. |
| `sirupozhudhu` | sutra 9 | cited; not reviewed |
| `bird`, `deity`, `drum`, `flower`, `food`, `tree`, `yazh` | sutra 20, 21 | cited; not reviewed |
| `people`, `village`, `water`, `animal`, `pan`, `work` | — | **gap**: Tolkappiyam 20 names the categories (தெய்வம், உணா, மா மரம், புள், பறை, செய்தி, யாழின் பகுதி, பிறவும்) but not the items listed under them here (முருகன், வேங்கை, கிளி…). The 13-category split and every specific item still rest on the section-level secondary source, so there is no per-value primary quote yet for people, village, water, animal, pan and work (flower and bird are covered by sutra 21). |
| `ta` | sutra 16 | cited; not reviewed |

### நெய்தல் (`neytal`)

| Value | Primary citation | Status |
|---|---|---|
| `nilam` | sutra 5 | cited; not reviewed |
| `perumpozhudhu` | — | **gap**: As with marutam: sutras 9-12 do not give neytal all six seasons. The list comes from the secondary source. |
| `sirupozhudhu` | sutra 10 | cited; not reviewed |
| `bird`, `deity`, `drum`, `flower`, `food`, `tree`, `yazh` | sutra 20, 21 | cited; not reviewed |
| `people`, `village`, `water`, `animal`, `pan`, `work` | — | **gap**: Tolkappiyam 20 names the categories (தெய்வம், உணா, மா மரம், புள், பறை, செய்தி, யாழின் பகுதி, பிறவும்) but not the items listed under them here (முருகன், வேங்கை, கிளி…). The 13-category split and every specific item still rest on the section-level secondary source, so there is no per-value primary quote yet for people, village, water, animal, pan and work (flower and bird are covered by sutra 21). |
| `ta` | sutra 16 | cited; not reviewed |

### பாலை (`palai`)

| Value | Primary citation | Status |
|---|---|---|
| `nilam` | — | **gap**: In this chapter Tolkappiyam does not give பாலை a land of its own: sutra 13 says both kinds of separation may arise in any land. The value above describes a transformation of kurinji/mullai, which needs a later grammar work to cite. |
| `perumpozhudhu` | — | **gap**: No season is assigned to பாலை in sutras 4-13; the list comes from the secondary source. |
| `sirupozhudhu` | — | **gap**: No time of day is assigned to பாலை in sutras 4-13; the list comes from the secondary source. |
| `bird`, `deity`, `drum`, `flower`, `food`, `tree`, `yazh` | sutra 20, 21 | cited; not reviewed |
| `people`, `village`, `water`, `animal`, `pan`, `work` | — | **gap**: Tolkappiyam 20 names the categories (தெய்வம், உணா, மா மரம், புள், பறை, செய்தி, யாழின் பகுதி, பிறவும்) but not the items listed under them here (முருகன், வேங்கை, கிளி…). The 13-category split and every specific item still rest on the section-level secondary source, so there is no per-value primary quote yet for people, village, water, animal, pan and work (flower and bird are covered by sutra 21). |
| `ta` | sutra 16 | cited; not reviewed |

## Open questions for the reviewer

- **குறிஞ்சி / mudhalporul / `nilam`** — Sutra 5 words the kurinji land as 'சேயோன் மேய மை வரை உலகம்'; the value above is the secondary source's phrasing. Is it the intended paraphrase?
- **குறிஞ்சி / karupporul / `karupporul.*`** — Does this 13-category split come from a named commentary (நம்பியகப்பொருள், இலக்கணவிளக்கம்) or from the secondary source's own summary? Sutra 20 names six categories plus 'பிறவும்'.
- **முல்லை / mudhalporul / `nilam`** — Sutra 5 words the mullai land as 'மாயோன் மேய காடு உறை உலகம்'; the value above is the secondary source's phrasing.
- **முல்லை / karupporul / `karupporul.*`** — Does this 13-category split come from a named commentary (நம்பியகப்பொருள், இலக்கணவிளக்கம்) or from the secondary source's own summary? Sutra 20 names six categories plus 'பிறவும்'. *(asked for every tiṇai)*
- **மருதம் / mudhalporul / `nilam`** — Sutra 5 words the marutam land as 'வேந்தன் மேய தீம் புனல் உலகம்'; the value above is the secondary source's phrasing.
- **மருதம் / karupporul / `karupporul.*`** — Does this 13-category split come from a named commentary (நம்பியகப்பொருள், இலக்கணவிளக்கம்) or from the secondary source's own summary? Sutra 20 names six categories plus 'பிறவும்'. *(asked for every tiṇai)*
- **நெய்தல் / mudhalporul / `nilam`** — Sutra 5 words the neytal land as 'வருணன் மேய பெரு மணல் உலகம்'; the value above is the secondary source's phrasing.
- **நெய்தல் / karupporul / `karupporul.*`** — Does this 13-category split come from a named commentary (நம்பியகப்பொருள், இலக்கணவிளக்கம்) or from the secondary source's own summary? Sutra 20 names six categories plus 'பிறவும்'. *(asked for every tiṇai)*
- **பாலை / mudhalporul / `nilam`** — Which text defines பாலை as 'தம் இயல்பில் இருந்து மாறிய நிலை'? Sutra 13 is about separation arising anywhere, not about a changed landscape.
- **பாலை / karupporul / `karupporul.*`** — Does this 13-category split come from a named commentary (நம்பியகப்பொருள், இலக்கணவிளக்கம்) or from the secondary source's own summary? Sutra 20 names six categories plus 'பிறவும்'. *(asked for every tiṇai)*

## What this packet does not claim

- The sutra numbers have not been checked against a printed edition; only one digital
  transcription was read, and its page names no edition.
- No value has been read by a native Tamil speaker. `source_reviewed` is false everywhere.
- Per-value quotes for the items under each கருப்பொருள் category still rest on the
  secondary blog: Tolkappiyam 20 names the categories, not the items.

## Related

- Plan: `docs/avai/avai-orchestration-and-output-plan.md` §6 (Track C)
- Data: `data/knowledge/conventions.json`; read path `agents/avai/tools/tinai.py`
- Contract tests: `backend/python/tests/test_mupporul_citations.py`, `agents/avai/tests/test_mupporul_sources.py`
