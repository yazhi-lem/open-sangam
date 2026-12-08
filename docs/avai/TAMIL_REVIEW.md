# சங்க அவை — native Tamil copy review

**Status: unsigned. The development is not published with this copy.**

The அவை app (`/avai`) speaks Tamil only. Every string below is a draft, written
by a developer, and none of it has been signed off by a native speaker. Until a
reviewer signs, `.github/workflows/deploy-cloudflare-pages.yml` keeps
`VITE_ENABLE_AVAI: 'false'`, so the Cloudflare Pages deploy does not publish
`/avai`. `frontend/src/data/avaiTamilReview.test.js` fails if this document
stops listing a visible string, or if the deploy is re-enabled while
`Reviewer` is empty.

Reviewer: (unfilled)
Signed: (unfilled)

## What to review

All strings live in `frontend/src/data/avaiCouncil.js` and are the app's own
copy; there is no second source. The four blocks are the poets' roles, the
suggested topics, the three-step onboarding guide, and `COPY` (labels, buttons,
notices, empty states). The table is generated from that file, so a string the
app no longer shows is not listed here.

Wording is not changed by the developer who filed this review: the `Concern`
column records a doubt, and any replacement word is marked
**unreviewed candidate**, meaning nobody has accepted it yet. A reviewer decides
which candidates to take, rewording, or rejecting; the table is then updated and
signed below.

Names of the poets (நக்கீரர், ஔவையார், கபிலர், பரணர், தொல்காப்பியர்) and the
work names come from the corpus, not from this file's author — check the
spelling against the editions you use, and say so here if a work name is spelled
differently in the corpus.

Out of scope: `frontend/src/components/avai/FloatingAvai.jsx` carries its own
bilingual copy (`ta` and `en`) for the launcher shown on the rest of the site.
It falls back to English, so it never shows a Tamil draft alone, and it needs
its own review.

## Strings

| # | File | Key | Current text | Concern |
|---:|---|---|---|---|
| 1 | `frontend/src/data/avaiCouncil.js` | `COPY.appName` | சங்க அவை | — |
| 2 | `frontend/src/data/avaiCouncil.js` | `COPY.appShort` | அவை | — |
| 3 | `frontend/src/data/avaiCouncil.js` | `COPY.home` | திறந்த சங்கம் | Screen-reader label only (aria-label on the library link); never drawn as text. |
| 4 | `frontend/src/data/avaiCouncil.js` | `COPY.tabs.home` | முகப்பு | — |
| 5 | `frontend/src/data/avaiCouncil.js` | `COPY.tabs.ask` | கேள் | — |
| 6 | `frontend/src/data/avaiCouncil.js` | `COPY.tabs.discuss` | அவை | — |
| 7 | `frontend/src/data/avaiCouncil.js` | `COPY.tabs.records` | பதிவுகள் | — |
| 8 | `frontend/src/data/avaiCouncil.js` | `COPY.theme.dark` | இருள் தோற்றம் | — |
| 9 | `frontend/src/data/avaiCouncil.js` | `COPY.theme.light` | ஒளித் தோற்றம் | — |
| 10 | `frontend/src/data/avaiCouncil.js` | `COPY.status.checking` | அவையின் நிலை பார்க்கப்படுகிறது | — |
| 11 | `frontend/src/data/avaiCouncil.js` | `COPY.status.live` | அவை கூடியுள்ளது | — |
| 12 | `frontend/src/data/avaiCouncil.js` | `COPY.status.offline` | அவை இப்போது கூடவில்லை | — |
| 13 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[0].title` | சங்க அவைக்கு வருக | — |
| 14 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[0].body` | நக்கீரர் தலைமையில் ஔவையார், கபிலர், பரணர், தொல்காப்பியர் கூடும் அவை இது. இங்குச் சொல்லப்படும் ஒவ்வொரு கருத்துக்கும் சங்கப் பாடலே சான்று. | — |
| 15 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[1].title` | புலவர்களை அறிந்துகொள்ளுங்கள் | — |
| 16 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[1].body` | ஒவ்வொருவரும் தம் பாடல்களிலிருந்தே பேசுவர். சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார். | — |
| 17 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[2].title` | எப்படித் தொடங்கலாம்? | — |
| 18 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.steps[2].body` | மூன்று வழிகள் உண்டு. எதையும் எப்போதும் மாற்றிக்கொள்ளலாம். | — |
| 19 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.ask.title` | ஒரு புலவரிடம் கேளுங்கள் | — |
| 20 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.ask.body` | ஒரு வினா, ஒரு புலவர், சான்றுடன் விடை. | — |
| 21 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.discuss.title` | அவையைக் கூட்டுங்கள் | — |
| 22 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.discuss.body` | ஒரு தலைப்பை முன்வையுங்கள்; புலவர்கள் தம்முள் உரையாடுவர், நக்கீரர் தொகுத்துரைப்பார். | Lands with a semicolon where the other two paths use a full stop; check the register matches. |
| 23 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.records.title` | பதிவுகளைப் பாருங்கள் | — |
| 24 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.paths.records.body` | ஒவ்வொரு அவையும் சான்றுகளுடன் சேமிக்கப்படும்; குறிப்பு எழுதலாம், பதிவிறக்கலாம். | — |
| 25 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.next` | அடுத்து | — |
| 26 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.back` | முன்பு | Reads as "previously / before (in time)", not the Back action of a stepper. Unreviewed candidate: பின்செல். |
| 27 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.skip` | நேராக அவைக்குச் செல் | — |
| 28 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.stepOf` | 3 இல் 1 | The sample for `(n, total)` renders "3 இல் 1". The Tamil word order invites reading it as "in 3, one" before "1 of 3". Unreviewed candidate: படி 1 / 3. |
| 29 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.greeting` | இன்று எதைப் பற்றிப் பேசலாம்? | — |
| 30 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.lead` | ஒரு தலைப்பைத் தொடுங்கள், அல்லது உங்கள் சொற்களில் எழுதுங்கள். | — |
| 31 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.council` | அவையோர் | — |
| 32 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.topics` | தலைப்புகள் | — |
| 33 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.askOne` | புலவரிடம் கேள் | — |
| 34 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.convene` | அவையைக் கூட்டு | — |
| 35 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.recent` | அண்மைப் பதிவுகள் | — |
| 36 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.allRecords` | எல்லாப் பதிவுகளும் | — |
| 37 | `frontend/src/data/avaiCouncil.js` | `COPY.homeView.guide` | வழிகாட்டியை மீண்டும் காண் | — |
| 38 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.title` | புலவரிடம் கேள் | — |
| 39 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.choose` | யாரிடம் கேட்கலாம்? | — |
| 40 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.placeholder` | உங்கள் வினாவை எழுதுங்கள்… | — |
| 41 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.send` | வினவு | — |
| 42 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.thinking` | 1 சான்று தேடுகிறார்… | — |
| 43 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.empty` | 1 உங்கள் வினாவுக்குக் காத்திருக்கிறார். | — |
| 44 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.tryThese` | இவற்றில் ஒன்றைக் கேட்கலாம் | — |
| 45 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.abstained` | சான்று போதாமையால் விடை தவிர்க்கப்பட்டது | — |
| 46 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.cited` | சான்றுகள் | — |
| 47 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.newThread` | புதிய உரையாடல் | — |
| 48 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.toRecord` | பதிவாகக் காண் | — |
| 49 | `frontend/src/data/avaiCouncil.js` | `COPY.ask.offline` | அவை இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள். | — |
| 50 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.title` | அவையைக் கூட்டு | — |
| 51 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.lead` | ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம் பாடல்களைச் சான்றாகக் காட்டி உரையாடுவர். | — |
| 52 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.placeholder` | அவை முன் வைக்கும் தலைப்பு… | — |
| 53 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.rounds` | சுற்றுகள் | — |
| 54 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.roundsHint[0]` | தொடக்க உரை மட்டும் | — |
| 55 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.roundsHint[1]` | ஒரு மறுமொழிச் சுற்று | — |
| 56 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.roundsHint[2]` | இரண்டு மறுமொழிச் சுற்றுகள் | — |
| 57 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.members` | அவையோர் | — |
| 58 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.membersHint` | குறைந்தது இருவர் வேண்டும் | — |
| 59 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.start` | அவையைக் கூட்டு | — |
| 60 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.convening` | நக்கீரர் அவையைக் கூட்டுகிறார்… | — |
| 61 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.patience` | ஒவ்வொரு புலவரும் தம் பாடல்களில் சான்று தேடுகிறார். இது ஓரிரு மணித்துளிகள் ஆகலாம். | — |
| 62 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.notOpen` | அவை கூடும் முறை இன்னும் இங்குத் திறக்கப்படவில்லை. அதுவரை ஒரு புலவரிடம் கேட்கலாம். | — |
| 63 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.failed` | அவை கூட இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள். | — |
| 64 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.allSilent` | எந்தப் புலவரும் சான்றுடன் பேச இயலவில்லை. தலைப்பை வேறு சொற்களில் முன்வையுங்கள். | — |
| 65 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.setAside` | ஒதுக்கப்பட்டது | — |
| 66 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.respondsTo` | 1 உரைக்கு மறுமொழி | — |
| 67 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.round` | சுற்று 1 | — |
| 68 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.citedAll` | அவையில் காட்டிய பாடல்கள் | — |
| 69 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.again` | புதிய தலைப்பு | — |
| 70 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.saved` | இந்த அவை பதிவுகளில் சேமிக்கப்பட்டது | — |
| 71 | `frontend/src/data/avaiCouncil.js` | `COPY.discuss.openRecord` | பதிவைத் திற | — |
| 72 | `frontend/src/data/avaiCouncil.js` | `COPY.records.title` | ஆய்வுப் பதிவுகள் | `ஆய்வுப் பதிவுகள்` here, `பதிவுகள்` in the tab bar and in COPY.records.back: one thing under two names. |
| 73 | `frontend/src/data/avaiCouncil.js` | `COPY.records.lead` | ஒவ்வொரு வினாவும் அவையும் சான்றுகளுடன் இங்குச் சேரும். | — |
| 74 | `frontend/src/data/avaiCouncil.js` | `COPY.records.empty` | இன்னும் பதிவு இல்லை. ஒரு வினா கேளுங்கள் அல்லது அவையைக் கூட்டுங்கள். | — |
| 75 | `frontend/src/data/avaiCouncil.js` | `COPY.records.kindAsk` | வினா | — |
| 76 | `frontend/src/data/avaiCouncil.js` | `COPY.records.kindDiscuss` | அவை | — |
| 77 | `frontend/src/data/avaiCouncil.js` | `COPY.records.local` | பதிவுகள் இந்தக் கருவியிலேயே சேமிக்கப்படுகின்றன. | — |
| 78 | `frontend/src/data/avaiCouncil.js` | `COPY.records.turns` | 1 உரைகள் | The sample for `(n)` renders "1 உரைகள்": the classifier stays plural with the numeral one. Same for COPY.records.verses. Number agreement is a native-reviewer decision. |
| 79 | `frontend/src/data/avaiCouncil.js` | `COPY.records.verses` | 1 பாடல்கள் | See COPY.records.turns: "1 பாடல்கள்" keeps the plural after ஒன்று. |
| 80 | `frontend/src/data/avaiCouncil.js` | `COPY.records.download` | பதிவிறக்கு | — |
| 81 | `frontend/src/data/avaiCouncil.js` | `COPY.records.formats.markdown` | உரை (.md) | `உரை` is the project’s word for the prose commentary layer, so the plain-text export reads as "commentary (.md)". Unreviewed candidate: எழுத்து (.md) or உரைக் கோப்பு (.md). |
| 82 | `frontend/src/data/avaiCouncil.js` | `COPY.records.formats.json` | தரவு (.json) | — |
| 83 | `frontend/src/data/avaiCouncil.js` | `COPY.records.formats.bibtex` | நூற்பட்டியல் (.bib) | — |
| 84 | `frontend/src/data/avaiCouncil.js` | `COPY.records.citeAs` | இப்படிச் சுட்டுக | — |
| 85 | `frontend/src/data/avaiCouncil.js` | `COPY.records.copy` | படியெடு | — |
| 86 | `frontend/src/data/avaiCouncil.js` | `COPY.records.copied` | படியெடுத்தாயிற்று | — |
| 87 | `frontend/src/data/avaiCouncil.js` | `COPY.records.notes` | குறிப்புகள் | — |
| 88 | `frontend/src/data/avaiCouncil.js` | `COPY.records.noNotes` | இன்னும் குறிப்பு இல்லை. | — |
| 89 | `frontend/src/data/avaiCouncil.js` | `COPY.records.notePlaceholder` | உங்கள் குறிப்பு… | — |
| 90 | `frontend/src/data/avaiCouncil.js` | `COPY.records.noteAuthor` | உங்கள் பெயர் (விருப்பம்) | — |
| 91 | `frontend/src/data/avaiCouncil.js` | `COPY.records.noteVerse` | எந்தப் பாடல் பற்றி? (விருப்பம்) | — |
| 92 | `frontend/src/data/avaiCouncil.js` | `COPY.records.addNote` | குறிப்பைச் சேர் | — |
| 93 | `frontend/src/data/avaiCouncil.js` | `COPY.records.noteFailed` | குறிப்பைச் சேர்க்க இயலவில்லை. | — |
| 94 | `frontend/src/data/avaiCouncil.js` | `COPY.records.noServerCopy` | அவையின் நிலையான பதிவு இன்னும் கிடைக்கவில்லை. இந்தக் கருவியில் சேமித்த படியைக் காட்டுகிறோம். | — |
| 95 | `frontend/src/data/avaiCouncil.js` | `COPY.records.remove` | இந்தக் கருவியிலிருந்து நீக்கு | — |
| 96 | `frontend/src/data/avaiCouncil.js` | `COPY.records.back` | பதிவுகள் | — |
| 97 | `frontend/src/data/avaiCouncil.js` | `COPY.records.question` | வினா | — |
| 98 | `frontend/src/data/avaiCouncil.js` | `COPY.records.answer` | விடை | — |
| 99 | `frontend/src/data/avaiCouncil.js` | `COPY.records.notFound` | இந்தப் பதிவு கிடைக்கவில்லை. | — |
| 100 | `frontend/src/data/avaiCouncil.js` | `COPY.records.recordId` | பதிவு எண் | Screen-reader label for the Latin record id, added in the B5 fix because a `<code>` element cannot carry an aria-label. Unreviewed candidate. |
| 101 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.nakkirar.name` | நக்கீரர் | — |
| 102 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.nakkirar.role` | அவைத் தலைவர் | — |
| 103 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.avvaiyar.name` | ஔவையார் | — |
| 104 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.avvaiyar.role` | அறமும் வாழ்வும் | — |
| 105 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.kapilar.name` | கபிலர் | — |
| 106 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.kapilar.role` | குறிஞ்சியும் இயற்கையும் | — |
| 107 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.paranar.name` | பரணர் | — |
| 108 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.paranar.role` | வரலாறும் காட்சியும் | — |
| 109 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.tholkappiyar.name` | தொல்காப்பியர் | — |
| 110 | `frontend/src/data/avaiCouncil.js` | `COUNCIL.tholkappiyar.role` | இலக்கணமும் மரபும் | — |
| 111 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].title` | அகம் | — |
| 112 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].hint` | காதலும் பிரிவும் | — |
| 113 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].topics[0].text` | முல்லையில் காத்திருத்தல்: தலைவி எப்படி ஆற்றியிருக்கிறாள்? | — |
| 114 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].topics[1].text` | குறிஞ்சியில் களவுக் காதல்: இரவுக் குறியும் அதன் அச்சமும் | — |
| 115 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].topics[2].text` | நெய்தலில் இரங்கல்: கடலும் கானலும் துயரைப் பேசுவது எப்படி? | — |
| 116 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].topics[3].text` | பாலையில் பிரிவு: வெம்மையும் வழியும் சொல்லும் பொருள் | — |
| 117 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[0].topics[4].text` | மருதத்தில் ஊடல்: தலைவியின் சினம் எப்படி வெளிப்படுகிறது? | — |
| 118 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[1].title` | புறம் | — |
| 119 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[1].hint` | கொடையும் மறமும் | — |
| 120 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[1].topics[0].text` | கொடை: பாரியும் கபிலரும் — புலவர்க்கும் வள்ளலுக்கும் உள்ள உறவு | — |
| 121 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[1].topics[1].text` | போர்க்களமும் மறமும்: பரணர் பாடிய வெற்றியும் இழப்பும் | — |
| 122 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].title` | இயற்கை | — |
| 123 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].hint` | நிலமும் கருப்பொருளும் | — |
| 124 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].topics[0].text` | மழையும் முகிலும்: கார் காலம் காதலைத் தூண்டுவது எப்படி? | — |
| 125 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].topics[1].text` | யானையும் வேங்கை மலரும்: குறிஞ்சிப் பாடல்களின் உள்ளுறை | — |
| 126 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[2].topics[2].text` | நெல்லும் நீர்த்துறையும்: மருத நில மக்களின் வாழ்க்கை | — |
| 127 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[3].title` | இலக்கணம் | — |
| 128 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[3].hint` | பொருளும் கூற்றும் | — |
| 129 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[3].topics[0].text` | முதல், கரு, உரி: ஒரு பாடலை எப்படிப் பிரித்துப் பார்ப்பது? | — |
| 130 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[3].topics[1].text` | தோழியின் கூற்று: அகப்பாடல்களில் அவள் ஆற்றும் பங்கு | — |
| 131 | `frontend/src/data/avaiCouncil.js` | `TOPIC_GROUPS[3].topics[2].text` | உள்ளுறையும் இறைச்சியும்: மறைத்துச் சொல்லும் நுட்பம் | — |
| 132 | `frontend/src/data/avaiCouncil.js` | `STAGE_LABELS.opening` | தொடக்க உரை | — |
| 133 | `frontend/src/data/avaiCouncil.js` | `STAGE_LABELS.challenge` | மறுமொழிச் சுற்று | — |
| 134 | `frontend/src/data/avaiCouncil.js` | `STAGE_LABELS.summary` | நக்கீரர் தொகுப்புரை | — |
| 135 | `frontend/src/data/avaiCouncil.js` | `REJECTION_LABELS.no_own_evidence` | தம் பாடல்களில் சான்று கிட்டவில்லை | — |
| 136 | `frontend/src/data/avaiCouncil.js` | `REJECTION_LABELS.abstained` | சான்று போதாமையால் விலகி நின்றார் | — |
| 137 | `frontend/src/data/avaiCouncil.js` | `REJECTION_LABELS.harness_rejected` | முப்பால் நெறி இந்த உரையை ஏற்கவில்லை | — |
| 138 | `frontend/src/data/avaiCouncil.js` | `REJECTION_LABELS.not_own_poems` | தம் பாடலைச் சான்றாகக் காட்டவில்லை | — |
| 139 | `frontend/src/data/avaiCouncil.js` | `REJECTION_LABELS.speaker_error` | இம்முறை பேச இயலவில்லை | — |

## Sign-off

Fill both fields, replace the table's rows where wording changed, and set
`VITE_ENABLE_AVAI: 'true'` in the deploy workflow in the same pull request.

- Reviewer: (unfilled)
- Signed: (unfilled)
