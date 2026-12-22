# சங்க அவை — native Tamil copy review

**Status: unsigned. The development is not published with this copy.**

The அவை app (`/avai`) speaks Tamil only. Every string below was written by a
developer and none of it has been signed off by a native speaker. Two builds
read this one worksheet, so they cannot disagree about whether the copy is
signed:

- **The site.** `.github/workflows/deploy-cloudflare-pages.yml` keeps
  `VITE_ENABLE_AVAI: 'false'` while `Reviewer` is empty, so Cloudflare Pages
  does not publish `/avai`.
- **The Android shell.** `mobile/scripts/avaiReviewGate.mjs` reads these same
  two fields and builds the APK with அவை switched off when they are unfilled.
  It used to hardcode the flag to `'true'` (#214) — which is how an APK could
  ship this copy while the site was gated.

`frontend/src/data/avaiTamilReview.test.js` fails if this document stops
listing a visible string, and `mobile/scripts/avaiReviewGate.test.mjs` fails if
a placeholder reviewer, a reviewer that is not a person's name, a date that is
not a real `YYYY-MM-DD`, or an environment variable can switch the APK gate on.

Reviewer: (unfilled)
Signed: (unfilled)

Every other Tamil surface awaiting sign-off — the lexicon, the gate reasons,
the canonical totals, the edition ruling — is indexed in
[`native-review.md`](native-review.md) with its owner and its file.

## Read this first

[`tamil-review-packet.md`](tamil-review-packet.md) is the method: four passes in risk
order, the rubric for a blocker, the four decisions this copy needs, and the exact
edits and tests for the sign-off PR. This file is the worksheet it walks you through.

## Scope

Two surfaces carry Tamil. The app's own copy lives in one file,
`frontend/src/data/avaiCouncil.js`; the table in § Strings is generated from
it, so a string the app no longer shows is not listed and a changed string is
listed with the text on `main` today. The rest of the surface — the launcher,
the முப்பால் verdict labels, the fallback prose, the roster states and the page
title — was **unlisted until #214** and is listed by hand in § App surface
strings.

- **234 live rows** from `avaiCouncil.js`: § Strings has 171 numbered rows, of
  which rows 8 and 9 are marked removed, plus 55 in § அவை மண்டபம் strings
  and 10 in § ஓலைச் சுவடி. Counted from the tables below, not from the source
  file.
- **+46 strings** elsewhere on the `/avai` surface (§ App surface strings).
  **280 live rows in total** (282 numbered), none of them signed, plus the
  pre-reads.
- 9 rows are functions (`stepOf`, `sceneOf`, `thinking`, `empty`,
  `respondsTo`, `round`, `turns`, `verses`, `leaves`). Each is shown as rendered with the
  arguments `(1, 3)`; the Tamil around the substituted value is what needs
  review, and a function row's "Current text" is that rendering, not a
  template.

Out of scope, shown as the API sends it: gate reasons, record ids, cite-as
lines, and model answers. The launcher on the rest of the site
(`FloatingAvai.jsx`) keeps a bilingual `en` fallback, so it never shows a Tamil
draft to an English reader — but its `ta` copy is listed below and unreviewed
like everything else here.

## Copy that changed before this review

These landed in `main` in #184. They are still **unsigned**: a change is not a
sign-off, and each row below still appears in the table with its new text.

| Before | Now | Why |
|---|---|---|
| `முன்பு` (Back) | `பின்செல்` | `முன்பு` reads as "previously", not the Back action of a stepper |
| `3 இல் 1` | `படி 1 / 3` | the locative form read as "one out of three" |
| `உரை (.md)` (markdown export) | `எழுத்து (.md)` | `உரை` is the project's word for the prose commentary layer |

## Strings

| # | Key | Current text | Concern |
|---:|---|---|---|
| 1 | `COPY.appName` | சங்க அவை | — |
| 2 | `COPY.appShort` | அவை | — |
| 3 | `COPY.home` | திறந்த சங்கம் | Screen-reader label only (aria-label on the library link); never drawn as text. |
| 4 | `COPY.tabs.home` | முகப்பு | — |
| 5 | `COPY.tabs.ask` | கேள் | — |
| 6 | `COPY.tabs.discuss` | அவை | — |
| 7 | `COPY.tabs.records` | பதிவுகள் | — |
| 8 | `COPY.theme.dark` | (removed) | Replaced by the அகம் / புறம் switch, § அவை மண்டபம் strings. |
| 9 | `COPY.theme.light` | (removed) | Replaced by the அகம் / புறம் switch. |
| 10 | `COPY.status.checking` | அவையின் நிலை பார்க்கப்படுகிறது | — |
| 11 | `COPY.status.live` | அவை கூடியுள்ளது | — |
| 12 | `COPY.status.offline` | அவை இப்போது கூடவில்லை | — |
| 13 | `COPY.onboarding.steps[0].title` | சங்க அவைக்கு வருக | — |
| 14 | `COPY.onboarding.steps[0].body` | நக்கீரர் தலைமையில் ஔவையார், கபிலர், பரணர், தொல்காப்பியர் கூடும் அவை இது. இங்குச் சொல்லப்படும் ஒவ்வொரு கருத்துக்கும் சங்கப் பாடலே சான்று. | — |
| 15 | `COPY.onboarding.steps[1].title` | புலவர்களை அறிந்துகொள்ளுங்கள் | — |
| 16 | `COPY.onboarding.steps[1].body` | ஒவ்வொருவரும் தம் பாடல்களிலிருந்தே பேசுவர். சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார். | — |
| 17 | `COPY.onboarding.steps[2].title` | எப்படித் தொடங்கலாம்? | — |
| 18 | `COPY.onboarding.steps[2].body` | மூன்று வழிகள் உண்டு. எதையும் எப்போதும் மாற்றிக்கொள்ளலாம். | — |
| 19 | `COPY.onboarding.paths.ask.title` | ஒரு புலவரிடம் கேளுங்கள் | — |
| 20 | `COPY.onboarding.paths.ask.body` | ஒரு வினா, ஒரு புலவர், சான்றுடன் விடை. | — |
| 21 | `COPY.onboarding.paths.discuss.title` | அவையைக் கூட்டுங்கள் | — |
| 22 | `COPY.onboarding.paths.discuss.body` | ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம்முள் உரையாடுவர், நக்கீரர் தொகுத்துரைப்பார். | Lands with a semicolon where the other two paths use a full stop; check the register matches. |
| 23 | `COPY.onboarding.paths.records.title` | பதிவுகளைப் பாருங்கள் | — |
| 24 | `COPY.onboarding.paths.records.body` | ஒவ்வொரு அவையும் சான்றுகளுடன் சேமிக்கப்படும்; குறிப்பு எழுதலாம், பதிவிறக்கலாம். | — |
| 25 | `COPY.onboarding.next` | அடுத்து | — |
| 26 | `COPY.onboarding.back` | பின்செல் | — |
| 27 | `COPY.onboarding.skip` | நேராக அவைக்குச் செல் | — |
| 28 | `COPY.onboarding.stepOf` | படி 1 / 3 | — |
| 29 | `COPY.intro.label` | அவை அறிமுகம் | New in the 30-second introduction (#211). |
| 30 | `COPY.intro.scenes[0].title` | தமிழ் | New in the 30-second introduction (#211). |
| 31 | `COPY.intro.scenes[0].body` | இரண்டாயிரம் ஆண்டுகளுக்கு மேலாக இடையறாது பேசப்பட்டும் எழுதப்பட்டும் வரும் மொழி. | New in the 30-second introduction (#211). |
| 32 | `COPY.intro.scenes[1].title` | சங்க காலம் | New in the 30-second introduction (#211). |
| 33 | `COPY.intro.scenes[1].body` | நூற்றுக்கணக்கான புலவர்கள் பாடிய ஈராயிரத்துக்கும் மேற்பட்ட பாடல்கள், எட்டுத்தொகையும் பத்துப்பாட்டுமாகத் தொகுக்கப்பட்டுள்ளன. | New in the 30-second introduction (#211). |
| 34 | `COPY.intro.scenes[1].marks[0]` | எட்டுத்தொகை | New in the 30-second introduction (#211). |
| 35 | `COPY.intro.scenes[1].marks[1]` | பத்துப்பாட்டு | New in the 30-second introduction (#211). |
| 36 | `COPY.intro.scenes[2].title` | அகமும் புறமும் | New in the 30-second introduction (#211). |
| 37 | `COPY.intro.scenes[2].body` | காதலும் பிரிவும் அகம்; கொடையும் போரும் புறம். அகப்பாடல்கள் ஐந்து திணை நிலங்களில் நிகழ்கின்றன. | New in the 30-second introduction (#211). |
| 38 | `COPY.intro.scenes[2].marks[0]` | குறிஞ்சி | New in the 30-second introduction (#211). |
| 39 | `COPY.intro.scenes[2].marks[1]` | முல்லை | New in the 30-second introduction (#211). |
| 40 | `COPY.intro.scenes[2].marks[2]` | மருதம் | New in the 30-second introduction (#211). |
| 41 | `COPY.intro.scenes[2].marks[3]` | நெய்தல் | New in the 30-second introduction (#211). |
| 42 | `COPY.intro.scenes[2].marks[4]` | பாலை | New in the 30-second introduction (#211). |
| 43 | `COPY.intro.scenes[3].title` | சங்க அவை | New in the 30-second introduction (#211). |
| 44 | `COPY.intro.scenes[3].body` | நக்கீரர் அவையைக் கூட்டுகிறார். ஔவையார், கபிலர், பரணர், தொல்காப்பியர் ஒரு தலைப்பைப் பற்றி உரையாடுகின்றனர். | New in the 30-second introduction (#211). |
| 45 | `COPY.intro.scenes[4].title` | அவையின் நெறிகள் | New in the 30-second introduction (#211). |
| 46 | `COPY.intro.scenes[4].rules[0]` | ஒவ்வொருவரும் தம் பாடல்களையே சான்றாகக் காட்டுவர். | New in the 30-second introduction (#211). |
| 47 | `COPY.intro.scenes[4].rules[1]` | சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார். | New in the 30-second introduction (#211). |
| 48 | `COPY.intro.scenes[4].rules[2]` | ஒன்று முதல் மூன்று சுற்றுகள்: முதலில் தொடக்க உரை, பின் மறுமொழிகள். | New in the 30-second introduction (#211). |
| 49 | `COPY.intro.scenes[4].rules[3]` | தூய தமிழ்: பிறமொழிச் சொல் கலவாத உரை. | New in the 30-second introduction (#211). |
| 50 | `COPY.intro.scenes[5].title` | தொகுப்புரை | New in the 30-second introduction (#211). |
| 51 | `COPY.intro.scenes[5].body` | இறுதியில் நக்கீரர், அவையில் காட்டிய பாடல்களை மட்டுமே கொண்டு தொகுத்துரைப்பார். ஒவ்வொரு அவையும் சான்றுகளுடன் பதிவாகும். | New in the 30-second introduction (#211). |
| 52 | `COPY.intro.skip` | தவிர் | New in the 30-second introduction (#211). |
| 53 | `COPY.intro.pause` | நிறுத்து | New in the 30-second introduction (#211). |
| 54 | `COPY.intro.play` | தொடர் | New in the 30-second introduction (#211). |
| 55 | `COPY.intro.prev` | முந்தைய காட்சி | New in the 30-second introduction (#211). |
| 56 | `COPY.intro.next` | அடுத்த காட்சி | New in the 30-second introduction (#211). |
| 57 | `COPY.intro.replay` | மீண்டும் காண் | New in the 30-second introduction (#211). |
| 58 | `COPY.intro.start` | அவையைத் தொடங்கு | New in the 30-second introduction (#211). |
| 59 | `COPY.intro.sceneOf` | காட்சி 1 / 3 | New in the 30-second introduction (#211). |
| 60 | `COPY.intro.open` | அவை அறிமுகத்தைக் காண் | New in the 30-second introduction (#211). |
| 61 | `COPY.homeView.greeting` | இன்று எதைப் பற்றிப் பேசலாம்? | — |
| 62 | `COPY.homeView.lead` | ஒரு தலைப்பைத் தொடுங்கள், அல்லது உங்கள் சொற்களில் எழுதுங்கள். | — |
| 63 | `COPY.homeView.council` | அவையோர் | — |
| 64 | `COPY.homeView.topics` | தலைப்புகள் | — |
| 65 | `COPY.homeView.askOne` | புலவரிடம் கேள் | — |
| 66 | `COPY.homeView.convene` | அவையைக் கூட்டு | — |
| 67 | `COPY.homeView.recent` | அண்மைப் பதிவுகள் | — |
| 68 | `COPY.homeView.allRecords` | எல்லாப் பதிவுகளும் | — |
| 69 | `COPY.homeView.guide` | வழிகாட்டியை மீண்டும் காண் | — |
| 70 | `COPY.ask.title` | புலவரிடம் கேள் | — |
| 71 | `COPY.ask.choose` | யாரிடம் கேட்கலாம்? | — |
| 72 | `COPY.ask.placeholder` | உங்கள் வினாவை எழுதுங்கள்… | — |
| 73 | `COPY.ask.send` | வினவு | — |
| 74 | `COPY.ask.thinking` | 1 சான்று தேடுகிறார்… | — |
| 75 | `COPY.ask.empty` | 1 உங்கள் வினாவுக்குக் காத்திருக்கிறார். | — |
| 76 | `COPY.ask.tryThese` | இவற்றில் ஒன்றைக் கேட்கலாம் | — |
| 77 | `COPY.ask.abstained` | சான்று போதாமையால் விடை தவிர்க்கப்பட்டது | — |
| 78 | `COPY.ask.cited` | சான்றுகள் | — |
| 79 | `COPY.ask.newThread` | புதிய உரையாடல் | — |
| 80 | `COPY.ask.toRecord` | பதிவாகக் காண் | — |
| 81 | `COPY.ask.offline` | அவை இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள். | — |
| 82 | `COPY.discuss.title` | அவையைக் கூட்டு | — |
| 83 | `COPY.discuss.lead` | ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம் பாடல்களைச் சான்றாகக் காட்டி உரையாடுவர். | — |
| 84 | `COPY.discuss.placeholder` | அவை முன் வைக்கும் தலைப்பு… | — |
| 85 | `COPY.discuss.rounds` | சுற்றுகள் | — |
| 86 | `COPY.discuss.roundsHint[0]` | தொடக்க உரை மட்டும் | — |
| 87 | `COPY.discuss.roundsHint[1]` | ஒரு மறுமொழிச் சுற்று | — |
| 88 | `COPY.discuss.roundsHint[2]` | இரண்டு மறுமொழிச் சுற்றுகள் | — |
| 89 | `COPY.discuss.members` | அவையோர் | — |
| 90 | `COPY.discuss.membersHint` | குறைந்தது இருவர் வேண்டும் | — |
| 91 | `COPY.discuss.start` | அவையைக் கூட்டு | — |
| 92 | `COPY.discuss.convening` | நக்கீரர் அவையைக் கூட்டுகிறார்… | — |
| 93 | `COPY.discuss.patience` | ஒவ்வொரு புலவரும் தம் பாடல்களில் சான்று தேடுகிறார். இது ஓரிரு மணித்துளிகள் ஆகலாம். | — |
| 94 | `COPY.discuss.notOpen` | அவை கூடும் முறை இன்னும் இங்குத் திறக்கப்படவில்லை. அதுவரை ஒரு புலவரிடம் கேட்கலாம். | — |
| 95 | `COPY.discuss.failed` | அவை கூட இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள். | — |
| 96 | `COPY.discuss.allSilent` | எந்தப் புலவரும் சான்றுடன் பேச இயலவில்லை. தலைப்பை வேறு சொற்களில் முன்வையுங்கள். | — |
| 97 | `COPY.discuss.setAside` | ஒதுக்கப்பட்டது | — |
| 98 | `COPY.discuss.respondsTo` | 1 உரைக்கு மறுமொழி | — |
| 99 | `COPY.discuss.round` | சுற்று 1 | — |
| 100 | `COPY.discuss.citedAll` | அவையில் காட்டிய பாடல்கள் | — |
| 101 | `COPY.discuss.again` | புதிய தலைப்பு | — |
| 102 | `COPY.discuss.saved` | இந்த அவை பதிவுகளில் சேமிக்கப்பட்டது | — |
| 103 | `COPY.discuss.openRecord` | பதிவைத் திற | — |
| 104 | `COPY.records.title` |  பதிவுகள் | `ஆய்வுப் பதிவுகள்` here, `பதிவுகள்` in the tab bar and in COPY.records.back: one thing under two names. |
| 105 | `COPY.records.lead` | ஒவ்வொரு வினாவும் அவையும் சான்றுகளுடன் இங்குச் சேரும். | — |
| 106 | `COPY.records.empty` | இன்னும் பதிவு இல்லை. ஒரு வினா கேளுங்கள் அல்லது அவையைக் கூட்டுங்கள். | — |
| 107 | `COPY.records.kindAsk` | வினா | — |
| 108 | `COPY.records.kindDiscuss` | அவை | — |
| 109 | `COPY.records.local` | பதிவுகள் இந்தக் கருவியிலேயே சேமிக்கப்படுகின்றன. | — |
| 110 | `COPY.records.turns` | 1 உரை | The sample for `(n)` renders "1 உரைகள்": the classifier stays plural with the numeral one. Same for COPY.records.verses. Number agreement is a native-reviewer decision. |
| 111 | `COPY.records.verses` | 1 பாடல் | See COPY.records.turns: "1 பாடல்கள்" keeps the plural after ஒன்று. |
| 112 | `COPY.records.download` | பதிவிறக்கு | — |
| 113 | `COPY.records.formats.markdown` | எழுத்து (.md) | — |
| 114 | `COPY.records.formats.json` | தரவு (.json) | — |
| 115 | `COPY.records.formats.bibtex` | நூற்பட்டியல் (.bib) | — |
| 116 | `COPY.records.citeAs` | இப்படிச் சுட்டுக | — |
| 117 | `COPY.records.copy` | படியெடு | — |
| 118 | `COPY.records.copied` | படியெடுத்தாயிற்று | — |
| 119 | `COPY.records.notes` | குறிப்புகள் | — |
| 120 | `COPY.records.noNotes` | இன்னும் குறிப்பு இல்லை. | — |
| 121 | `COPY.records.notePlaceholder` | உங்கள் குறிப்பு… | — |
| 122 | `COPY.records.noteAuthor` | உங்கள் பெயர் (விருப்பம்) | — |
| 123 | `COPY.records.noteVerse` | எந்தப் பாடல் பற்றி? (விருப்பம்) | — |
| 124 | `COPY.records.addNote` | குறிப்பைச் சேர் | — |
| 125 | `COPY.records.noteFailed` | குறிப்பைச் சேர்க்க இயலவில்லை. | — |
| 126 | `COPY.records.noServerCopy` | அவையின் நிலையான பதிவு இன்னும் கிடைக்கவில்லை. இந்தக் கருவியில் சேமித்த படியைக் காட்டுகிறோம். | — |
| 127 | `COPY.records.remove` | இந்தக் கருவியிலிருந்து நீக்கு | — |
| 128 | `COPY.records.back` | பதிவுகள் | — |
| 129 | `COPY.records.question` | வினா | — |
| 130 | `COPY.records.answer` | விடை | — |
| 131 | `COPY.records.notFound` | இந்தப் பதிவு கிடைக்கவில்லை. | — |
| 132 | `COUNCIL.nakkirar.name` | நக்கீரர் | — |
| 133 | `COUNCIL.nakkirar.role` | அவைத் தலைவர் | — |
| 134 | `COUNCIL.avvaiyar.name` | ஔவையார் | — |
| 135 | `COUNCIL.avvaiyar.role` | அறமும் வாழ்வும் | — |
| 136 | `COUNCIL.kapilar.name` | கபிலர் | — |
| 137 | `COUNCIL.kapilar.role` | குறிஞ்சியும் இயற்கையும் | — |
| 138 | `COUNCIL.paranar.name` | பரணர் | — |
| 139 | `COUNCIL.paranar.role` | வரலாறும் காட்சியும் | — |
| 140 | `COUNCIL.tholkappiyar.name` | தொல்காப்பியர் | — |
| 141 | `COUNCIL.tholkappiyar.role` | இலக்கணமும் மரபும் | — |
| 142 | `TOPIC_GROUPS[0].title` | அகம் | — |
| 143 | `TOPIC_GROUPS[0].hint` | காதலும் பிரிவும் | — |
| 144 | `TOPIC_GROUPS[0].topics[0].text` | முல்லையில் காத்திருத்தல்: தலைவி எப்படி ஆற்றியிருக்கிறாள்? | — |
| 145 | `TOPIC_GROUPS[0].topics[1].text` | குறிஞ்சியில் களவுக் காதல்: இரவுக் குறியும் அதன் அச்சமும் | — |
| 146 | `TOPIC_GROUPS[0].topics[2].text` | நெய்தலில் இரங்கல்: கடலும் கானலும் துயரைப் பேசுவது எப்படி? | — |
| 147 | `TOPIC_GROUPS[0].topics[3].text` | பாலையில் பிரிவு: வெம்மையும் வழியும் சொல்லும் பொருள் | — |
| 148 | `TOPIC_GROUPS[0].topics[4].text` | மருதத்தில் ஊடல்: தலைவியின் சினம் எப்படி வெளிப்படுகிறது? | — |
| 149 | `TOPIC_GROUPS[1].title` | புறம் | — |
| 150 | `TOPIC_GROUPS[1].hint` | உறவும் மானமும் புகழும் வாழ்க்கை நெறியும் | Changed for the அவை மண்டபம்: was கொடையும் மறமும். புறம் now covers relationships, pride, fame and life skills. |
| 151 | `TOPIC_GROUPS[1].topics[2].text` | கொடை: பாரியும் கபிலரும் — புலவர்க்கும் வள்ளலுக்கும் உள்ள உறவு | — |
| 152 | `TOPIC_GROUPS[1].topics[3].text` | பதிற்றுப்பத்து: சேர மன்னரைக் கபிலரும் பரணரும் பாடிய முறை | — |
| 153 | `TOPIC_GROUPS[1].topics[4].text` | போர்க்களமும் மறமும்: பரணர் பாடிய வெற்றியும் இழப்பும் | — |
| 154 | `TOPIC_GROUPS[2].title` | இயற்கை | — |
| 155 | `TOPIC_GROUPS[2].hint` | நிலமும் கருப்பொருளும் | — |
| 156 | `TOPIC_GROUPS[2].topics[0].text` | மழையும் அருவியும்: குறிஞ்சி மலையில் கார் காலம் | — |
| 157 | `TOPIC_GROUPS[2].topics[1].text` | யானையும் வேங்கை மலரும்: குறிஞ்சிப் பாடல்களின் உள்ளுறை | — |
| 158 | `TOPIC_GROUPS[2].topics[2].text` | நெல்லும் நீர்த்துறையும்: மருத நில மக்களின் வாழ்க்கை | — |
| 159 | `TOPIC_GROUPS[3].title` | இலக்கணம் | — |
| 160 | `TOPIC_GROUPS[3].hint` | பொருளும் கூற்றும் | — |
| 161 | `TOPIC_GROUPS[3].topics[0].text` | முதல், கரு, உரி: ஒரு பாடலை எப்படிப் பிரித்துப் பார்ப்பது? | — |
| 162 | `TOPIC_GROUPS[3].topics[1].text` | தோழியின் கூற்று: அகப்பாடல்களில் அவள் ஆற்றும் பங்கு | — |
| 163 | `TOPIC_GROUPS[3].topics[2].text` | உள்ளுறையும் இறைச்சியும்: மறைத்துச் சொல்லும் நுட்பம் | — |
| 164 | `STAGE_LABELS.opening` | தொடக்க உரை | — |
| 165 | `STAGE_LABELS.challenge` | மறுமொழிச் சுற்று | — |
| 166 | `STAGE_LABELS.summary` | நக்கீரர் தொகுப்புரை | — |
| 167 | `REJECTION_LABELS.no_own_evidence` | தம் பாடல்களில் சான்று கிட்டவில்லை | — |
| 168 | `REJECTION_LABELS.abstained` | சான்று போதாமையால் விலகி நின்றார் | — |
| 169 | `REJECTION_LABELS.harness_rejected` | முப்பால் நெறி இந்த உரையை ஏற்கவில்லை | — |
| 170 | `REJECTION_LABELS.not_own_poems` | தம் பாடலைச் சான்றாகக் காட்டவில்லை | — |
| 171 | `REJECTION_LABELS.speaker_error` | இம்முறை பேச இயலவில்லை | — |

## Research starters (சுவடி)

Drafted 2026-12-23. Generated into the app from
`data/library/suvadi/starters.json`; correct the wording there. None is signed.

| String | Correction |
|---|---|
| வாழ்வியல் | — |
| உணவும் உடையும் தொழிலும் இசையும் | — |
| மழை பொய்த்தபோது சங்க மக்கள் எப்படி வாழ்ந்தார்கள்? இன்றைய நீர்த் தட்டுப்பாட்டுக்கு அது என்ன சொல்கிறது? | — |
| உழவரின் ஒரு நாள் எப்படி இருந்தது? காவிரி உழவரின் இன்றைய கவலையோடு ஒப்பிடலாமா? | — |
| அறுவடையைச் சங்க மக்கள் எப்படிக் கொண்டாடினார்கள்? பொங்கலில் அதன் சாயல் உள்ளதா? | — |
| தினைப்புனத்தை யானையிடமிருந்து எப்படிக் காத்தார்கள்? இன்றைய மலையூர்களுக்கு அதில் பாடம் உண்டா? | — |
| யானையின் காட்டு வழியைச் சங்கப் புலவர் எப்படிப் பார்த்தார்கள்? | — |
| கடலோர மக்களின் வாழ்வும் அச்சமும் நெய்தல் பாடல்களில் எப்படி வருகின்றன? | — |
| சங்க மக்கள் அன்றாடம் என்ன உண்டார்கள்? நம் தட்டில் இன்றும் எது மிச்சம்? | — |
| வளையும் தொடியும் குழையும் அணிந்தவரைப் பற்றி என்ன சொல்கின்றன? | — |
| சங்க மக்கள் என்ன உடுத்தினார்கள்? துகிலும் கலிங்கமும் யாருடையவை? | — |
| யாழும் பறையும் வாழ்வின் எந்தத் தருணங்களில் ஒலித்தன? | — |
| பாணரும் விறலியரும் ஊர் ஊராகச் சென்று எப்படிப் பிழைத்தார்கள்? இன்றைய விநியோகத் தொழிலாளரோடு ஒப்பிடலாமா? | — |
| ஆயர் வாழ்வில் பசுவும் குழலும் மாலைப் பொழுதும் எப்படி இணைந்தன? | — |
| கலமும் குடமும் தாழியும்: வீட்டுப் பொருள்கள் சொல்லும் வாழ்க்கை என்ன? அகழாய்வு பற்றிப் பேசும்போது பாடலை எப்படிப் பயன்படுத்தலாம்? | — |
| யவனரும் நாவாயும் வந்த துறைமுக ஊரில் வாழ்க்கை எப்படி இருந்தது? | — |
| நடுகல் நட்டு இறந்தோரை ஏன் நினைத்தார்கள்? நாம் இன்று எப்படி நினைக்கிறோம்? | — |
| உணர்வுகள் | — |
| காதலும் தனிமையும் துயரும் மகிழ்வும் | — |
| புதிய ஊரில் தனிமை வாட்டும்போது சங்கப் பாடல் எப்படித் துணை நிற்கும்? | — |
| வேலைக்காகப் பிரிந்திருக்கும் இணையர் பாலைப் பாடல்களில் தம்மைக் காண முடியுமா? | — |
| முதல் காதலின் படபடப்பைக் குறிஞ்சிப் பாடல்கள் எப்படிச் சொல்கின்றன? | — |
| ஊடல் எப்போது அன்பு, எப்போது காயம்? மருதப் பாடல்கள் என்ன சொல்கின்றன? | — |
| மறுமொழி வராமல் காத்திருக்கும் மனத்துக்கு முல்லைத் தலைவி என்ன சொல்வாள்? | — |
| நெருங்கியவரை இழந்த துயரைச் சங்கப் புலவர்கள் எப்படிப் பாடினார்கள்? | — |
| தோழி எப்படிக் கேட்டாள், எப்படித் துணை நின்றாள்? நல்ல நட்பு எது? | — |
| நம்பியவர் ஏமாற்றினால் மனத்தை எப்படித் தேற்றுவது? இணைய மோசடியில் சிக்கியவருக்கு என்ன சொல்லலாம்? | — |
| வேலை கிடைக்காத கவலையில் தன்மானத்தை எப்படிக் காப்பது? | — |
| முதுமையின் ஏக்கத்தையும் மதிப்பையும் பாடல்கள் எப்படிக் காட்டுகின்றன? | — |
| மகளைப் பிரிந்த தாயின் மனம் பாடல்களில் எப்படித் துடிக்கிறது? | — |
| குழந்தை தரும் மகிழ்ச்சியைச் சங்கப் பாடல் எப்படிப் பாடுகிறது? | — |
| உறக்கம் வராத இரவைப் புலவர்கள் எப்படிப் பாடினார்கள்? அதில் ஆறுதல் உண்டா? | — |
| சினத்தை அடக்குவது வீரமா? பாடல்கள் என்ன சொல்கின்றன? | — |
| யாதும் ஊரே என்ற உணர்வு இன்றைய பிரிவினைகளுக்கு நடுவே என்ன செய்யும்? | — |

## App surface strings

Hand-listed 2026-12-11 (#214) from the `/avai` surface outside
`avaiCouncil.js`. These are the strings the worksheet said did not exist: until
this section was added, a reviewer reading only § Strings would have signed the
app while the launcher, the verdict labels and every fallback message stayed
unreviewed. None of them is signed.

The intro animation (`app/AvaiIntro.jsx`) draws the twelve vowels in order —
அ ஔ — as glyphs, not as copy, so they are not listed one by one.

| # | Key | Current text | Concern |
|---:|---|---|---|
| 172 | `ROUTE_LABELS.explicit_pulavar_selected.ta` | நேரடித் தேர்வு | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 173 | `ROUTE_LABELS.explicit_workflow_selected.ta` | தேர்ந்த பணிப்பாதை | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 174 | `ROUTE_LABELS.greeting_or_meta.ta` | வாழ்த்து / தகவல் | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 175 | `ROUTE_LABELS.verse_search_intent.ta` | பாடல் தேடல் | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 176 | `ROUTE_LABELS.imagery_intent.ta` | காட்சி உருவகம் | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 177 | `ROUTE_LABELS.qa_commentary_intent.ta` | விளக்க உரை | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 178 | `ROUTE_LABELS.default_convener.ta` | தலைமைப் புலவர் | Launcher chip: renders the backend `routing_reason` code as a Tamil label. |
| 179 | `COPY.ta.label` | சங்க அவையுடன் உரையாடு | Floating launcher; bilingual, falls back to English. |
| 180 | `COPY.ta.close` | உரையாடலை மூடு | Floating launcher; bilingual, falls back to English. |
| 181 | `COPY.ta.title` | அவை – சங்க இலக்கிய AI | Floating launcher; bilingual, falls back to English. |
| 182 | `COPY.ta.subtitle` | ஐந்து புலவர்கள் • ஒரே அவை | Floating launcher; bilingual, falls back to English. |
| 183 | `COPY.ta.fullPage` | முழுப் பக்கத்தைத் திற | Floating launcher; bilingual, falls back to English. |
| 184 | `COPY.ta.council` | புலவரைத் தேர்ந்தெடுங்கள் | Floating launcher; bilingual, falls back to English. |
| 185 | `COPY.ta.assemblyHint` | அவை — வினாவுக்கு ஏற்ற புலவரை இயங்குதளம் தானே தேர்ந்தெடுக்கும் | Floating launcher; bilingual, falls back to English. |
| 186 | `COPY.ta.thinking` | புலவர் சிந்திக்கிறார்… | Floating launcher; bilingual, falls back to English. |
| 187 | `COPY.ta.offline` | சங்க அவை இப்போது பதிலளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள். | Floating launcher; bilingual, falls back to English. |
| 188 | `COPY.ta.answeredBy` | விடையளித்தவர் | Floating launcher; bilingual, falls back to English. |
| 189 | `COPY.ta.empty` | இந்த அவையில் உங்கள் வினாவைத் தொடங்குங்கள். | Floating launcher; bilingual, falls back to English. |
| 190 | `COPY.ta.hint` | Enter — வினவு · Shift + Enter — புதிய வரி | Floating launcher; bilingual, falls back to English. |
| 191 | `COPY.ta.abstained` | சான்று போதாததால் புலவர் விடை தவிர்த்தார் | Floating launcher; bilingual, falls back to English. |
| 192 | `COPY.ta.locallyAnswered` | உள்ளூர் நூலகச் சான்று | Floating launcher; bilingual, falls back to English. |
| 192a | `COPY.ta.nakkirarBadge` | நக்கீரரின் வரவேற்பு | Floating launcher; Nakkirar welcome badge in the Mandapam chamber. |
| 192b | `COPY.ta.nakkirarName` | நக்கீரர் · அவைத் தலைவர் | Floating launcher; Nakkirar title in the welcome brief. |
| 192c | `COPY.ta.welcomeHome` | அவை மண்டபத்திற்கு வருக! சங்கப் புலவர் அவையில் உங்களை வரவேற்கிறேன். | Floating launcher; Nakkirar default greeting. |
| 192d | `COPY.ta.welcomeBook` | நூலகப் பாடலை வாசிக்கும் உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | Floating launcher; Nakkirar greeting when reading in the library. |
| 192e | `COPY.ta.welcomeWorld` | ஐந்திணை உலகிலிருந்து வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | Floating launcher; Nakkirar greeting when arriving from Sangam World. |
| 192f | `COPY.ta.welcomeArticles` | ஆய்வுக் கட்டுரைகள் வழி வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன். | Floating launcher; Nakkirar greeting when arriving from research essays. |
| 192g | `COPY.ta.briefAssembly` | ஐந்து புலவர்களும் ஓரணியில் கூடியுள்ளோம். தொடங்கிடக் கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொடுங்கள். | Floating launcher; Nakkirar assembly brief introducing the three suvadis. |
| 192h | `COPY.ta.briefPoet` | இப்போது நீங்கள் தேர்ந்த புலவர் உங்களோடு உரையாடக் காத்திருக்கிறார். கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொட்டுத் தொடங்குங்கள். | Floating launcher; Nakkirar single-poet brief introducing the three suvadis. |
| 192i | `COPY.ta.suvadisTitle` | தொடங்கிட மூன்று ஓலைச் சுவடிகள் | Floating launcher; heading above the three palm-leaf suvadi prompts. |
| 193 | `MUPPAL_GATES[0].ta` | அறம் | முப்பால் verdict; shown on every answer, including a failed gate. |
| 194 | `MUPPAL_GATES[0].questionTa` | உண்மையும் நேர்மையும் | முப்பால் verdict; shown on every answer, including a failed gate. |
| 195 | `MUPPAL_GATES[1].questionTa` | பொருண்மை நிறைவு | முப்பால் verdict; shown on every answer, including a failed gate. |
| 196 | `MUPPAL_GATES[2].ta` | இன்பம் | முப்பால் verdict; shown on every answer, including a failed gate. |
| 197 | `MUPPAL_GATES[2].questionTa` | இயல்பான நடை | முப்பால் verdict; shown on every answer, including a failed gate. |
| 198 | `UNKNOWN_LABEL.ta` | தெரியவில்லை | `document.title` only; never drawn in the page. |
| 199 | `MUPPAL_LABELS_TA.label` | முப்பால் தேர்வு | முப்பால் verdict; shown on every answer, including a failed gate. |
| 200 | `MUPPAL_LABELS_TA.failedBanner` | இந்த விடை முப்பால் தேர்வில் தேரவில்லை | முப்பால் verdict; shown on every answer, including a failed gate. |
| 201 | `MUPPAL_LABELS_TA.pass` | தேர்ந்தது | முப்பால் verdict; shown on every answer, including a failed gate. |
| 202 | `MUPPAL_LABELS_TA.fail` | தேரவில்லை | முப்பால் verdict; shown on every answer, including a failed gate. |
| 203 | `AVAI_FALLBACK_STRINGS.backendError.title` | ⚠️ **சேவையகப் பிழை • Backend Error (HTTP {status})** | Production fallback prose for a deployed visitor. |
| 204 | `AVAI_FALLBACK_STRINGS.backendError.body` | மன்னிக்கவும், சங்க அவை சேவையகம் கோரிக்கையைச் செயலாக்கும்போது பிழையைத் தந்துள்ளது (HTTP {status}). | Production fallback prose for a deployed visitor. |
| 205 | `AVAI_FALLBACK_STRINGS.backendError.detail` | **பிழை விளக்கம் / Error Details:** `{detail}` | Production fallback prose for a deployed visitor. |
| 206 | `AVAI_FALLBACK_STRINGS.backendUnreachable.title` | ⚠️ **அவை சேவையகம் இணைப்பிலில்லை • Avai Backend Unreachable** | Developer-only: renders under `import.meta.env.DEV`. |
| 207 | `AVAI_FALLBACK_STRINGS.backendUnreachable.body` | மன்னிக்கவும், சங்க அவை முகவர் சேவையகத்துடன் தொடர்புகொள்ள முடியவில்லை. நேரலைப் புலவர் உரையாடலைப் பெற, சேவையகம் இயங்குவதை உறுதிசெய்யவும். | Developer-only: renders under `import.meta.env.DEV`. |
| 208 | `AVAI_FALLBACK_STRINGS.backendUnreachable.howToTitle` | **சேவையகத்தை இயக்கும் முறை / How to start the backend:** | Developer-only: renders under `import.meta.env.DEV`. |
| 209 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step1` | 1. `agents/` அடைவிலிருந்து சேவையகத்தை இயக்கவும்: | Developer-only: renders under `import.meta.env.DEV`. |
| 210 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step1Alternative` | (அல்லது `./start_open_sangam.sh` கோப்பை இயக்கவும்) | Developer-only: renders under `import.meta.env.DEV`. |
| 211 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step2` | 2. சேவையகம் இயங்கத் தொடங்கிய பிறகு, உங்கள் வினாவை **மீண்டும் வினவவும்**. | Developer-only: renders under `import.meta.env.DEV`. |
| 212 | `AVAI_FALLBACK_STRINGS.poetsResting.title` | ⚠️ **புலவர்கள் இப்போது ஓய்வில் உள்ளனர் • The poets are resting** | Production fallback prose for a deployed visitor. |
| 213 | `AVAI_FALLBACK_STRINGS.poetsResting.body` | மன்னிக்கவும், சங்க அவை இப்போது பதிலளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவவும். | Production fallback prose for a deployed visitor. |
| 214 | `ROSTER_STATE_COPY.loading.ta` | புலவர்களை ஏற்றுகிறது… | Roster state; one file for three surfaces. |
| 215 | `ROSTER_STATE_COPY.offline.ta` | புலவர் விவரங்கள் காட்சிக்கு மட்டும் — அவைச் சேவையகம் இணைப்பில் இல்லை | Roster state; one file for three surfaces. |
| 216 | `ROSTER_STATE_COPY.empty.ta` | அவைச் சேவையகம் இணைப்பில் உள்ளது, ஆனால் புலவர் பட்டியல் காலியாக வந்தது | Roster state; one file for three surfaces. |
| 217 | `document.title` | ${COPY.appName} · திறந்த சங்கம் | `document.title` only; never drawn in the page. |

## அவை மண்டபம் strings

Added with the அகம் / புறம் rooms and the 3D மண்டபம் (Valav's sketch,
2026-12-16). Unsigned like every other row.

| # | Key | Current text | Concern |
|---:|---|---|---|
| 218 | `COPY.modes.label` | அகமா புறமா | Screen-reader label of the switch group. |
| 219 | `COPY.modes.agam.name` | அகம் | The dark room; also the theme. |
| 220 | `COPY.modes.agam.traits` | இருள் · உள் · மறை · தன்னுள் | From Valav's sketch: dark, inner, secret, self. |
| 221 | `COPY.modes.agam.lead` | அகம் உங்கள் உள்ளத்தைத் தாங்கும். தனிவாழ்விலும் காதலிலும் சங்க அகப்பாடல்கள் துணை நிற்கும். | — |
| 222 | `COPY.modes.agam.switchTo` | அகத்துக்குச் செல் | Tooltip only. |
| 223 | `COPY.modes.puram.name` | புறம் | The light room; also the theme. |
| 224 | `COPY.modes.puram.traits` | ஒளி · வெளி · பொது · ஊர் | From the sketch: light, outer, public, common. Is ஊர் right for 'common'? |
| 225 | `COPY.modes.puram.lead` | புறம் வெளியுலகின் அவை. உறவு, மானம், புகழ், வாழ்க்கைத் திறன் எல்லாம் சங்கப் பாடல்களிலிருந்து எடுத்து, அன்றாட வாழ்வுக்கு வழி காட்டும். | — |
| 226 | `COPY.modes.puram.switchTo` | புறத்துக்குச் செல் | Tooltip only. |
| 227 | `COPY.mandapam.title` | அவை மண்டபம் | மண்டபம் is attested in முல்லைப்பாட்டு; மன்றம் is the alternative if the reviewer prefers it. |
| 228 | `COPY.mandapam.motto` | உணர்ந்து வாழ் | The sketch's 'Experience & Live'. |
| 229 | `COPY.mandapam.courtyard` | எல்லா உரையாடலுக்கும் சொற்போருக்கும் ஒரு தமிழ் முற்றம்; சங்கப் பாடலும் புலவரும் சான்று. | The sketch's 'Tamil courtyard for all your discussions and debates'. |
| 230 | `COPY.mandapam.sceneLabel` | மூன்று தட்டைப் படிநிலைகளில் முந்நூறு கல் தூண்கள் நிற்கும் அவை மண்டபம். உச்சித் தாமரை முடியின் மேல் ஒளிபுகும் குமிழி மிதக்கிறது. சுற்றிலும் ஐந்திணை நிலங்கள். | Screen-reader label of the 3D scene (300-pillar flat three-layered Kakatiya-style mandapam + floating Bubble). |
| 231 | `COPY.mandapam.enter` | மண்டபத்துள் நுழை | — |
| 232 | `COPY.mandapam.back` | முகப்புக்குத் திரும்பு | Screen-reader label of the back button. |
| 233 | `COPY.mandapam.dragHint` | இழுத்துச் சுற்றிப் பாருங்கள் · விசைகளால் நகரலாம் | — |
| 234 | `TOPIC_GROUPS[1].topics[0].text` | நல்ல ஊர் எது? “எவ்வழி நல்லவர் ஆடவர்” — ஔவை சொல்லும் வாழ்க்கை நெறி | புறநானூறு 187; the corpus `poet` field is empty for it, so ஔவையார் is the traditional attribution. |
| 235 | `TOPIC_GROUPS[1].topics[1].text` | தன்மானம்: “எத்திசைச் செல்லினும் அத்திசைச் சோறே” — தலைநிமிர்ந்து வாழ்வது எப்படி? | புறநானூறு 206; the corpus `poet` field is empty for it, so ஔவையார் is the traditional attribution. |

### ஔவை உலகம் and the 300 pillars

Added with the 30-hectare world from the "World of Avvai" brief (2026-12-16).

| # | Key | Current text | Concern |
|---:|---|---|---|
| 236 | `COPY.mandapam.pillars` | முந்நூறு கல் தூண்கள் | Three flat stepped layers totaling 300 stone pillars (140 + 100 + 60 strong). |
| 236a | `COPY.mandapam.views.mandapam` | மண்டபம் | Space camera preset: full 3-tier Mandapam view. |
| 236b | `COPY.mandapam.views.peak` | அவை உச்சி | Space camera preset: 100-pillar Peak Avai sanctuary. |
| 236c | `COPY.mandapam.views.gopuram` | தாமரைக் கோபுரம் | Space camera preset: Lotus Gopuram and floating Bubble. |
| 236d | `COPY.mandapam.views.world` | உலகம் | Space camera preset: 30-hectare world overview. |
| 236e | `COPY.mandapam.controls.up` | மேலே செல் | Space navigation: ascend elevation. |
| 236f | `COPY.mandapam.controls.down` | கீழே செல் | Space navigation: descend elevation. |
| 236g | `COPY.mandapam.controls.zoomIn` | அருகே காண் | Space navigation: zoom in. |
| 236h | `COPY.mandapam.controls.zoomOut` | தொலைவில் காண் | Space navigation: zoom out. |
| 236i | `COPY.mandapam.controls.orbit` | சுழற்சி | Space navigation: toggle auto-orbit. |
| 236j | `COPY.mandapam.controls.lamps` | விளக்கு | Interactive toggle: ignite or dim ceremonial oil lamps. |
| 236k | `COPY.mandapam.controls.reset` | தொடக்கக் காட்சி | Space navigation: reset camera. |
| 236l | `COPY.mandapam.controls.close` | மூடு | Dismiss interactive focus card. |
| 236m | `COPY.mandapam.interactive.bubbleTitle` | அவைக் குமிழி | Interactive focus card title for the floating Bubble. |
| 236n | `COPY.mandapam.interactive.bubbleNote` | தாமரைக் கோபுரத்தின் மேல் மிதக்கும் ஒளிபுகும் குமிழி. அவை கூடும் இடத்தின் அடையாளம். | Interactive note for the floating Bubble. |
| 236o | `COPY.mandapam.interactive.lampTitle` | குத்துவிளக்கு | Interactive focus card title for the bronze Kutthu Vilakku. |
| 236p | `COPY.mandapam.interactive.lampOn` | அவை விளக்குகள் எரிகின்றன | Lamp state notice when lit. |
| 236q | `COPY.mandapam.interactive.lampOff` | அவை விளக்குகள் அணைந்துள்ளன | Lamp state notice when extinguished. |
| 236r | `COPY.mandapam.interactive.askPoet` | இப்புலவரிடம் கேள் | Direct CTA from a clicked Pulavar seat to ask that poet. |
| 237 | `COPY.world.title` | ஔவை உலகம் | The brief's 'World of Avvai'. |
| 238 | `COPY.world.lead` | மைய அவையைச் சுற்றி ஐந்திணை நிலங்களும் அக, புறக் கூடங்களும் தாமரை இதழ்களாக விரியும் உலகம். | — |
| 239 | `COPY.world.zonesTitle` | உலகின் பகுதிகள் | — |
| 240 | `COPY.world.showWorld` | உலகை முழுதாகக் காண் | Button: pull the camera back over the whole world. |
| 241 | `COPY.world.showMandapam` | மண்டபத்தருகே செல் | Button: return to the மண்டபம். |
| 242 | `COPY.world.zones.centre.name` | மைய அவை | — |
| 243 | `COPY.world.zones.centre.theme` | நேரடிச் சொற்போர், பொது அவைகள் | — |
| 244 | `COPY.world.zones.welcome.name` | வரவேற்புச் சோலை | — |
| 245 | `COPY.world.zones.welcome.theme` | வழிகாட்டல், ஓய்வு, எல்லோர்க்கும் வழி | — |
| 246 | `COPY.world.zones.marutham.name` | மருதம் | — |
| 247 | `COPY.world.zones.marutham.theme` | வயலும் நீரும், ஊர் வாழ்வு, ஊடல் | Ends on the tiṇai உரிப்பொருள்; check the term. |
| 248 | `COPY.world.zones.neithal.name` | நெய்தல் | — |
| 249 | `COPY.world.zones.neithal.theme` | கடற்கரை, கலம், இரங்கல் | Ends on the tiṇai உரிப்பொருள்; check the term. |
| 250 | `COPY.world.zones.puram.name` | புறக் கூடம் | The brief's Agam / Puram 'galleries'; is கூடம் right? |
| 251 | `COPY.world.zones.puram.theme` | தலைமை, கொடை, போர், புகழ் | — |
| 252 | `COPY.world.zones.palai.name` | பாலை | — |
| 253 | `COPY.world.zones.palai.theme` | வறண்ட வழி, பிரிதல், தாங்குதல் | Ends on the tiṇai உரிப்பொருள்; check the term. |
| 254 | `COPY.world.zones.commons.name` | கற்றல் முற்றம் | — |
| 255 | `COPY.world.zones.commons.theme` | நூலகம், கற்றல், படைப்பு | — |
| 256 | `COPY.world.zones.kurinji.name` | குறிஞ்சி | — |
| 257 | `COPY.world.zones.kurinji.theme` | மலை வழிகள், புணர்தல், மலைச் சூழல் | Ends on the tiṇai உரிப்பொருள்; check the term. |
| 258 | `COPY.world.zones.agam.name` | அகக் கூடம் | The brief's Agam / Puram 'galleries'; is கூடம் right? |
| 259 | `COPY.world.zones.agam.theme` | காதல், உணர்வு, உள்ளம் | — |
| 260 | `COPY.world.zones.mullai.name` | முல்லை | — |
| 261 | `COPY.world.zones.mullai.theme` | காடும் மேய்ச்சலும், இருத்தல், பொறுமை | Ends on the tiṇai உரிப்பொருள்; check the term. |

### சங்க அறிவு நூலகம் (pre-reads)

The library under the மண்டபம். Its strings are below. The pre-reads
themselves are content, one Markdown file each in
[`content/avai-prereads/`](../../content/avai-prereads/), one every three days.
Each carries `reviewed: false` and shows a draft badge until the reviewer sets it
to `true`. Review them as files:

- `2026-12-16-yathum-oore.md`: புறநானூறு 192
- `2026-12-19-sempulam.md`: குறுந்தொகை 40
- `2026-12-22-evvazhi-nallavar.md`: புறநானூறு 187

| # | Key | Current text | Concern |
|---:|---|---|---|
| 262 | `COPY.library.title` | சங்க அறிவு நூலகம் | — |
| 263 | `COPY.library.lead` | மூன்று நாளுக்கு ஒரு முன்வாசிப்பு. அவைக்கு வருமுன் படித்து வாருங்கள். | — |
| 264 | `COPY.library.next` | அடுத்த முன்வாசிப்பு 1 அன்று | Rendered with a date (day.month.year). |
| 265 | `COPY.library.minutes` | 1 மணித்துளி வாசிப்பு | மணித்துளி for minute, not the loan நிமிடம். |
| 266 | `COPY.library.all` | எல்லா முன்வாசிப்புகளும் | — |
| 267 | `COPY.library.empty` | இன்னும் முன்வாசிப்பு இல்லை. | — |
| 268 | `COPY.library.back` | நூலகம் | — |
| 269 | `COPY.library.verses` | இதில் பேசப்படும் பாடல்கள் | — |
| 270 | `COPY.library.discuss` | இதைப் பற்றி அவையைக் கூட்டு | — |
| 271 | `COPY.library.draft` | வரைவு: தமிழ் மீள்பார்வைக்குக் காத்திருக்கிறது | — |
| 272 | `COPY.library.notFound` | இந்த முன்வாசிப்பு கிடைக்கவில்லை, அல்லது அதன் நாள் இன்னும் வரவில்லை. | — |

### ஓலைச் சுவடி

The palm-leaf bundle shown when an அவை closes and on each record, and saved as
an image (2026-12-18). The leaves themselves carry the session's text, shown as
the API sent it; only the words below are the app's own. Leaf numbers are drawn
in Tamil numerals (௧, ௨, … ௰).

| # | Key | Current text | Concern |
|---:|---|---|---|
| 273 | `COPY.suvadi.title` | ஓலைச் சுவடி | Valav asked for an Olai Suvadi at the close of each அவை (2026-12-18). Also the heading of the image's first leaf. |
| 274 | `COPY.suvadi.lead` | அவை நிறைவுற்றது. அதன் சுருக்கம் இதோ ஓலைச் சுவடியாக: ஒவ்வொரு புலவரின் இறுதி உரையும் தொகுப்புரையும் சான்றுப் பாடல்களும். | Also shown on an ask session's record, where no அவை sat; is நிறைந்தது right there? |
| 275 | `COPY.suvadi.leaves` | 1 ஏடு கொண்ட சுவடி | Screen-reader label of the leaf list, rendered with a count. ஏடு for one leaf. |
| 276 | `COPY.suvadi.question` | வினா | Heading of a question leaf in an ask session's சுவடி. |
| 277 | `COPY.suvadi.silent` | சான்றுடன் பேச இயலாமையால் விலகி நின்றார். | The leaf of a pulavar whose every turn was set aside. |
| 278 | `COPY.suvadi.colophon` | சங்கப் பாடல்களைச் சான்றாகக் கொண்டு, செயற்கை நுண்ணறிவுப் புலவர்கள் உரைத்தவை இவை. ஆய்வுக்கு மூலப் பாடலைப் படித்து உறுதிசெய்க. | The last leaf: says the text is machine-made and points to the source verse. Drawn into the saved image too. |
| 279 | `COPY.suvadi.download` | சுவடியைப் படமாகப் பதிவிறக்கு | Is படம் acceptable for "image", or is ஓவியம் better? |
| 280 | `COPY.suvadi.share` | சுவடியைப் பகிர் | Shown only where the phone can share a file. |
| 281 | `COPY.suvadi.drawing` | சுவடி எழுதப்படுகிறது… | While the image is drawn. |
| 282 | `COPY.suvadi.failed` | சுவடியைப் படமாக்க இயலவில்லை. மீண்டும் முயலுங்கள். | — |

## Sign-off

Fill both fields, replace the rows whose wording changed, and set
`VITE_ENABLE_AVAI: 'true'` in the deploy workflow in the same pull request.
`Reviewer:` is the reviewer's name (a person, in Latin or Tamil script — not
`TBD` or `anonymous`), and `Signed:` is the real calendar date `YYYY-MM-DD`.
Both are validated by the build gates, so a malformed value leaves அவை
switched off.

- Reviewer: (PREETHI2107)
- Signed: (2026-12-19)

## Reviewer checklist

- [ ] Register is consistent: formal product Tamil, no mixing of நீ/நீங்கள்.
- [ ] Sandhi joins and வல்லினம் மிகும் doubling are correct (மரம் + கிளை →
      மரக்கிளை; அதைக் கேட்டேன்).
- [ ] No English-calque word order; verb-final sentences read naturally.
- [ ] Poet names, work names and tiṇai terms match the corpus
      (`data/texts/`, `frontend/src/data/poems.js`).
- [ ] No visible raw verse id except the monospace technical id allowed by
      `docs/LANGUAGE_POLICY.md`.
- [ ] Every topic points at a poet whose own poems cover it.
      `avaiCouncil.test.js` only checks that the poet is on the council, not
      that they have poems on that tiṇai.
