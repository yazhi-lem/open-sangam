# சங்க அவை — native Tamil copy review

**Status: unsigned. The development is not published with this copy.**

The அவை app (`/avai`) speaks Tamil only. Every string below was written by a
developer and none of it has been signed off by a native speaker. Until a
reviewer signs, `.github/workflows/deploy-cloudflare-pages.yml` keeps
`VITE_ENABLE_AVAI: 'false'`, so the Cloudflare Pages deploy does not publish
`/avai`. `frontend/src/data/avaiTamilReview.test.js` fails if this document
stops listing a visible string, or if the deploy is re-enabled while
`Reviewer` is empty.

Reviewer: (unfilled)
Signed: (unfilled)

## Scope

Every word the app itself writes lives in one file:
`frontend/src/data/avaiCouncil.js`. The table below is generated from that
file, so a string the app no longer shows is not listed here, and a string
that changed is listed with the text on `main` today.

- **171 strings**, 4 topic groups, 14 topics.
- 8 rows are functions (`stepOf`, `sceneOf`, `thinking`, `empty`,
  `respondsTo`, `round`, `turns`, `verses`). Each is shown as rendered with the
  arguments `(1, 3)`; the Tamil around the substituted value is what needs
  review, and a function row's "Current text" is that rendering, not a
  template.

Out of scope, shown as the API sends it: gate reasons, record ids, cite-as
lines, and model answers. `frontend/src/components/avai/FloatingAvai.jsx`
carries its own bilingual copy for the launcher on the rest of the site; it
falls back to English, so it never shows a Tamil draft alone, and it needs its
own review.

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
| 8 | `COPY.theme.dark` | இருள் தோற்றம் | — |
| 9 | `COPY.theme.light` | ஒளித் தோற்றம் | — |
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
| 22 | `COPY.onboarding.paths.discuss.body` | ஒரு தலைப்பை முன்வையுங்கள்; புலவர்கள் தம்முள் உரையாடுவர், நக்கீரர் தொகுத்துரைப்பார். | Lands with a semicolon where the other two paths use a full stop; check the register matches. |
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
| 104 | `COPY.records.title` | ஆய்வுப் பதிவுகள் | `ஆய்வுப் பதிவுகள்` here, `பதிவுகள்` in the tab bar and in COPY.records.back: one thing under two names. |
| 105 | `COPY.records.lead` | ஒவ்வொரு வினாவும் அவையும் சான்றுகளுடன் இங்குச் சேரும். | — |
| 106 | `COPY.records.empty` | இன்னும் பதிவு இல்லை. ஒரு வினா கேளுங்கள் அல்லது அவையைக் கூட்டுங்கள். | — |
| 107 | `COPY.records.kindAsk` | வினா | — |
| 108 | `COPY.records.kindDiscuss` | அவை | — |
| 109 | `COPY.records.local` | பதிவுகள் இந்தக் கருவியிலேயே சேமிக்கப்படுகின்றன. | — |
| 110 | `COPY.records.turns` | 1 உரைகள் | The sample for `(n)` renders "1 உரைகள்": the classifier stays plural with the numeral one. Same for COPY.records.verses. Number agreement is a native-reviewer decision. |
| 111 | `COPY.records.verses` | 1 பாடல்கள் | See COPY.records.turns: "1 பாடல்கள்" keeps the plural after ஒன்று. |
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
| 150 | `TOPIC_GROUPS[1].hint` | கொடையும் மறமும் | — |
| 151 | `TOPIC_GROUPS[1].topics[0].text` | கொடை: பாரியும் கபிலரும் — புலவர்க்கும் வள்ளலுக்கும் உள்ள உறவு | — |
| 152 | `TOPIC_GROUPS[1].topics[1].text` | பதிற்றுப்பத்து: சேர மன்னரைக் கபிலரும் பரணரும் பாடிய முறை | — |
| 153 | `TOPIC_GROUPS[1].topics[2].text` | போர்க்களமும் மறமும்: பரணர் பாடிய வெற்றியும் இழப்பும் | — |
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

## Sign-off

Fill both fields, replace the rows whose wording changed, and set
`VITE_ENABLE_AVAI: 'true'` in the deploy workflow in the same pull request.

- Reviewer: (unfilled)
- Signed: (unfilled)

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
