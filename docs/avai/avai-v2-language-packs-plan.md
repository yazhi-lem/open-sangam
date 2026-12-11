# Avai v2: language packs and the English avai

Status: draft (design only; no code changes)
Owner: open-sangam maintainers
Scope: How the அவை council grows from one Tamil Sangam council into a research tool for any language and literature, starting with an English council. v1 behaviour (`POST /avai/ask`, `POST /avai/discuss`, `adk run avai`) does not change.
Verified: 2026-12-11 against `main@f8147c1` (`agents/avai/`, `data/texts/`, `data/schema/verse_schema.json`). Open PRs #181, #182, #183 are assumed to merge first.

Related: `avai-readiness.md` (v1 readiness owner), `avai-orchestration-and-output-plan.md` (முப்பால் harness), `../LANGUAGE_POLICY.md` (single interface language).

## 1. Requirement

Valav, 2026-12-11: "Complete research on any language and literature. We need an
English version with the right poet agents for English (for v2)."

So v2 must:

1. keep the Tamil avai exactly as it is, and
2. let the same council machinery run over another literature with its own
   corpus, poets, style rules, literary framework, and eval set, and
3. ship English as the first second pack.

Out of scope here: the 30-second intro animation (separate thread), model
choice (#181), and any production deploy.

## 2. What is Tamil-specific today

The council machinery is mostly generic. The Tamil parts are concentrated in
data and strings, which makes a pack seam cheap.

| Area | File | Tamil coupling | Becomes pack field |
|---|---|---|---|
| Personas | `poets/*.py`, `instructions.py` | Five Sangam names; all instructions written in Tamil; `PURE_TAMIL_RULE` | `personas/` + `instructions` |
| Workflow → poet map | `routing.py` `WORKFLOW_TO_PULAVAR` | Poet ids hard-coded | `council.workflows` |
| Intent rules | `routing.py` `_ROUTING_RULES` | Tamil regexes (`பாடல்`, `தொல்காப்பியம்`); English regexes already exist | `routing.patterns` (generic English/Tamil patterns stay shared) |
| Corpus loader | `tools/corpus.py` `DATA_TEXTS` | One global index over `data/texts/*/normalized`; field `sangamTamil` | `corpus.root`, `corpus.text_field` |
| Retrieval | `tools/retrieval.py` | Tamil grapheme tokenizer | `corpus.tokenizer` |
| Literary frame | `tools/tinai.py`, `schemas.Mupporul`, `gates.porul_gate` | ஐந்திணை / முப்பொருள் | `frame` (Tamil: tiṇai; English: form, metre, period, genre) |
| Style gate | `citation_validator.verify_tamil_purity`, `gates.aram_gate` purity check, `gates.inbam_gate` `MIN_TAMIL_RATIO` | Grantha letters, loan lexicon, Tamil script ratio | `style_gate` |
| Citation ids | `citation_validator._VERSE_ID_REGEX`, `verse_schema.json` `id` pattern | `<poem>_<n>` | unchanged; pack prefix at the API edge (§5.3) |
| Grounding | `citation_validator` stopwords, `_TINAI_TA`, `_POEM_TA` | Tamil stems | `grounding.stopwords` |
| Abstentions and gate reasons | `ABSTENTION_MESSAGES_TA`, `reasons_ta.py` (#183) | Tamil text | `messages` |
| Tools | `colophon.py` (கொளு), `analysis.py` (யாப்பு) | Sangam colophon and Tamil prosody | pack-specific tools list |
| Evals | `evals/pulavar_gold_set.py`, `robustness_v0.jsonl`, `avai_v1.evalset.json` | Tamil cases | `evals/` per pack |
| App copy | `frontend/src/data/avaiCouncil.js` (#184) | Tamil-only (test fails on Latin) | per-pack copy file |

Generic and reused as is: the ADK council, hub-and-spoke and mesh topologies,
the citation validator's evidence logic, the three-gate harness shape, the
discussion engine (#182), research records, telemetry, rate limits, auth, the
health and capabilities endpoints.

## 3. Design principle

A **language pack** is data plus a few small adapters. The engine never
branches on `if language == "ta"`. Tamil becomes the first pack, `ta_sangam`,
and its output must be byte-identical to v1 before any English work lands. No
test guards that today: the parity snapshot test is new work in phase 1, written
and green on `main` before the first file moves.

## 4. Pack layout

```
agents/avai/packs/
  ta_sangam/                    # v1, moved here with no behaviour change
    pack.yaml
    instructions.py             # today's Tamil instruction strings
    messages.py                 # ABSTENTION_MESSAGES_TA, reasons_ta
    style.py                    # தனித்தமிழ் gate (verify_tamil_purity)
    frame.py                    # முப்பொருள் / tiṇai (tools/tinai.py)
    tools.py                    # colophon, Tamil prosody
    evals/                      # gold set, robustness, adk evalset
  en_poets/
    pack.yaml
    instructions.py
    messages.py
    style.py                    # register gate (§6.3)
    frame.py                    # form · metre · period · genre
    tools.py                    # scansion, edition lookup
    evals/
data/texts/                     # Tamil works stay where they are
data/packs/en_poets/texts/<work>/{datapackage.json,normalized/*.json}
```

`pack.yaml` (sketch):

```yaml
id: en_poets
language: en
title: The English Poets' Avai
corpus:
  root: data/packs/en_poets/texts
  text_field: text            # ta_sangam keeps sangamTamil
  tokenizer: en_early_modern  # normalises long s, u/v, i/j, ligatures
frame: en_form_period
style_gate: en_register
council:
  convener: johnson
  workflows: {qa: dickinson, search: shakespeare, reimagine: shakespeare,
              scenario: puttenham, imagery: blake, general: johnson}
  bench: [chaucer, milton, wheatley]   # discussion mode only, phase 5
reviewers: {language: TBD}             # English literature scholar
```

Selection: env `AVAI_LANGUAGE_PACK` (default `ta_sangam`) for the ADK door, and
an optional `pack` field on `/avai/ask`, `/avai/discuss`, and research records.
A request without `pack` takes the v1 path. The capabilities endpoint lists
installed packs.

## 5. Corpus and records

### 5.1 Record schema

`verse_schema.json` v2 already supports anthology verses (`number`) and
structural sections (`sectionNumber` + `structure`), which covers sonnets,
lyrics, cantos, and play scenes. Two additions, both optional so Tamil records
stay valid:

- `text`: the original text. Tamil records keep `sangamTamil`; the loader reads
  `corpus.text_field`.
- `edition`: the source edition and its year, required for every English
  record, because early modern and 19th-century texts differ by edition.

English records also carry `form` (sonnet, blank verse, ballad, ode, hymn
stanza), `metre`, `period`, and for plays `structure: {act, scene}` with
`lineStart`/`lineEnd`.

### 5.2 Ids

File ids keep the existing pattern `^[a-z]+_\d{2,4}$`: `sonnets_018`,
`songsexperience_042`, `hamlet_0301` (act 3, scene 1), `paradiselost_0901`
(book 9, section 1). Line-level source ids reuse the passage form
`hamlet_0301:56`.

### 5.3 Pack prefix

Ids are unique within a pack, not across packs. The API returns
`pack` beside every citation, and cross-pack contexts (comparative discussion,
records export) write `en_poets/sonnets_018`. The validator resolves ids only
against the active pack's index, so a Tamil id can never satisfy an English
citation or the reverse.

## 6. The English council

### 6.1 Choosing the poets

Each v1 seat is a role, not just a name. The English council keeps the roles
and picks the poet whose real work fits the role and whose texts are in the
public domain in clean editions.

| Seat (v1) | Workflow | English poet | Why this poet fits the seat | Core corpus (public domain) |
|---|---|---|---|---|
| நக்கீரர் — convener, the critic who would not bend | general, discussion summary | **Samuel Johnson** (1709–1784) | The great English critic: *Lives of the Poets* judges 52 poets plainly; the *Dictionary* and its Preface set standards; also a poet (*London*, *The Vanity of Human Wishes*). A convener who weighs evidence and says where a poet fails. | *Lives of the Poets* (1779–81), *Rambler* essays, Preface to the *Dictionary* (1755), poems |
| ஔவையார் — wisdom, plain answers | qa | **Emily Dickinson** (1830–1886) | Compressed, aphoristic, morally searching verse; the strongest female voice in the public-domain canon, as Avvaiyar is in Tamil. Good for direct "what does this mean" answers. | Todd–Higginson editions, *Poems* (1890), Second Series (1891), Third Series (1896) |
| கபிலர் — most prolific, finds the verse | search, reimagine | **William Shakespeare** (1564–1616) | The largest and most quoted corpus in English, as Kapilar's is in Sangam; most user questions will land in it. | Sonnets (1609), narrative poems, 36 First Folio plays (1623) |
| பரணர் — imagery and allusion | imagery | **William Blake** (1757–1827) | Poet and painter; the illuminated books make text and image one work, which suits the image workflow. | *Songs of Innocence and of Experience* (1789/1794), *Poetical Sketches*, *Marriage of Heaven and Hell*, prophetic books |
| தொல்காப்பியர் — grammar and poetics | scenario (grammar, metre, rules) | **George Puttenham** (c.1529–1590) | *The Art of English Poesy* (1589) is the first systematic English poetics: metre, stanza, and figures of speech. It plays the part Tolkappiyam plays for Sangam: the rulebook the poets are judged by. | *The Art of English Poesy* (1589; Arber reprint 1869) |

Bench (phase 5, discussion mode only, so the council can disagree across periods):

- **Geoffrey Chaucer** (c.1343–1400): Middle English, the frame-tale of many voices. Skeat's Oxford Chaucer (1894–97).
- **John Milton** (1608–1674): epic and argument; *Paradise Lost* (1667/1674), *Areopagitica*.
- **Phillis Wheatley** (c.1753–1784): first published African American poet; *Poems on Various Subjects* (1773). Widens a council that is otherwise English and white.

Why not others: Wordsworth, Keats, Tennyson, and Whitman are all public domain
and strong; they are the first candidates for a Romantic or American sub-pack,
not the founding five. 20th-century poets are excluded until each one's
licence is checked, poet by poet.

### 6.2 Persona rules

1. A persona is a research role spoken in the poet's manner, not an
   impersonation. Answers are in plain modern English; quotations stay in the
   original spelling of the cited edition.
2. A poet cites the whole pack corpus, not only their own works, but the
   discussion engine's own-poem rule (#182) applies: each poet opens from their
   own corpus.
3. The `reimagine` workflow labels its output as new writing "in the manner of",
   never as a found text, and it carries no citation id.
4. Contested authorship is named, not resolved: Shakespeare co-authored plays
   (*Henry VIII*, *Two Noble Kinsmen*, parts of *Henry VI*), and the 1890s
   Dickinson editions changed her dashes, capitals, and some words. The
   existing `CONTESTED_INTERPRETATION_RULE` covers this.

### 6.3 Gates for English

The three-gate harness keeps its shape; each gate takes its checks from the
pack.

| Gate | Tamil (v1) | English (v2) |
|---|---|---|
| Evidence (அறம்) | citations valid, evidence verified, தனித்தமிழ் purity | citations valid, evidence verified, quote matches the cited edition after early-modern normalisation (ſ→s, u/v, i/j, æ/œ, -'d/-ed) |
| Frame (பொருள்) | முப்பொருள் present and sourced | form, metre, and period present for each cited work, each from the record or Puttenham/Johnson |
| Style (இன்பம்) | Tamil script ratio, sentence length, repetition | register: modern English, no invented archaisms ("thee/thou" only inside quotes), sentence length, repetition |

Purity has no direct English analogue, so the English style gate checks
register instead. The pack's red-team list adds the English-specific traps:
misattributed quotations (lines wrongly credited to Shakespeare or Dickinson),
fabricated numbers (Sonnet 155 does not exist; Dickinson editions use
different numbering), and anachronism (Blake quoting Dickinson).

## 7. Corpus sources and licensing

Rule: ingest only texts that are public domain in India and the US, from a
source whose own terms allow redistribution, and record the edition in
`datapackage.json` as the Tamil works already do (`licenses`, `sources`).

| Work | Source | Licence position | Notes |
|---|---|---|---|
| Shakespeare, Sonnets, poems, plays | Project Gutenberg (complete works), First Folio facsimile transcriptions | Texts public domain; Gutenberg says commercial reuse is allowed; its name is a trademark | Strip the Gutenberg header and licence and do not use the name. Record which edition Gutenberg transcribed. |
| Shakespeare (alternative) | Folger Shakespeare digital texts | Check the current licence before use; it has been a non-commercial licence | Not the default. Best line numbering, so worth asking for permission if the Gutenberg numbering proves weak. |
| Dickinson | Gutenberg / Wikisource: 1890, 1891, 1896 editions | Public domain (Emily Dickinson Museum: "Early editions ... are now in the public domain") | The Johnson (1955) and Franklin (1998) editions are under copyright (Harvard University Press). Do not copy their texts. The early editions altered her punctuation; say so in the pack README and in answers about form. |
| Blake | Gutenberg / Wikisource transcriptions of the 1789/1794 *Songs* and other works | Texts public domain | The William Blake Archive's transcriptions and images need permission for publication or commercial use; link to it, do not ingest it. Images for the image workflow come from public-domain scans with each owner's terms checked. |
| Johnson | Gutenberg (*Lives of the Poets*, *Rasselas*, *Rambler*, poems) | Public domain | Dictionary entries from a 1755 facsimile transcription, if one with open terms exists; otherwise Preface only. |
| Puttenham | Arber reprint (1869) via Gutenberg, Internet Archive, or Wikisource | Public domain | Small corpus; it feeds the frame gate and the scenario workflow. |
| Chaucer, Milton, Wheatley (bench) | Skeat (1894–97), 1674 *Paradise Lost*, 1773 *Poems* via Gutenberg | Public domain | Phase 5. |

Wikisource: take only the transcribed public-domain text, not editorial notes.

### 7.1 Named editions

Each work is ingested from one named edition, recorded in its
`datapackage.json` and reviewed before ingest, so the English pack starts from
reviewed sources rather than a scrape. Gutenberg numbers and front matter were
checked on 2026-12-11.

| Work | Edition | Transcription | Status |
|---|---|---|---|
| Dickinson, *Poems* (1890), Second Series (1891) | Ed. Mabel Loomis Todd and T. W. Higginson, Roberts Brothers, Boston | Gutenberg #12242 (three series in one), #2678 (First Series) | Title pages name both editors; Second Series preface dated Amherst, August 1891 |
| Dickinson, Third Series (1896) | Ed. Mabel Loomis Todd, Roberts Brothers | Gutenberg #12241 | Check the title page at ingest |
| Puttenham, *The Arte of English Poesie* | 1589, London, printed by Richard Field | Gutenberg #16420 | Front matter reproduces the 1589 imprint |
| Blake, *Songs of Innocence and of Experience* | 1901 reprint, R. Brimley Johnson, London (Astolat Press, Guildford) | Gutenberg #1934 | A reprint, not the 1789/1794 illuminated plates; compare against plate facsimiles at review. #574 (*Poems of William Blake*) and #21160 to be checked at ingest |
| Johnson, *Lives of the English Poets* | Ed. Henry Morley, Cassell's National Library, 1889–91 | Gutenberg #4678, #5098, #5101 and the other volumes of the set | One volume is not the whole work (#4678 holds 20 lives); list every volume at ingest |
| Shakespeare, Sonnets | 1609 Quarto (Thorpe) | To choose | Gutenberg #1041 and #100 name no source edition, so they are not accepted as the reviewed source. Pick a transcription that names the 1609 Quarto, or ask Folger for permission |
| Shakespeare, plays | 1623 First Folio, or the 1864 Globe edition for modern line numbers | To choose | Same rule as the Sonnets |
| Chaucer, Milton, Wheatley (bench) | Skeat's Oxford Chaucer (1894–97); *Paradise Lost* (1674); *Poems on Various Subjects* (1773) | To choose at phase 5 | |

A reviewer signs each row off (`source_reviewed`, `reviewed_by`, `reviewed_on`)
the same way `MupporulSource` does for the Tamil sutra map.

Network: this project's cloud sessions cannot reach gutenberg.org (it is not on
the environment's allowlist). Ingestion runs from a maintainer's machine, or the
host is added to the allowlist, before phase 2.

Size estimate: about 3,700 records (Shakespeare sonnets 154 + plays at scene
level ~750 + poems; Dickinson ~450; Blake ~300 lyric sections; Johnson ~600
essay and life sections; Puttenham ~160 chapters), so the same order as the
Tamil corpus (6,167).

## 8. Eval set

Each pack ships its own gold set and must clear the same bars as v1 before
release.

- `evals/en_gold_set.py`: about 50 cases across the five workflows, mirroring
  `pulavar_gold_set.py`, each with the expected citation ids.
- `evals/en_robustness.jsonl`: misattributions, fabricated sonnet and poem
  numbers, cross-pack ids, authorship controversies, anachronisms, prompt
  injection.
- `evals/en_v1.evalset.json`: ADK evalset, same shape as #183's.
- Model eval (#181) gains `--pack`, so model choice is scored per language.
- Human review: an English literature scholar signs off the gold set and the
  persona instructions, as Preethi does for Tamil. Owner to be named.

## 9. App and interface

- UI language follows `../LANGUAGE_POLICY.md`: one interface language at a time.
  Default pairing is pack language = UI language (Tamil pack in Tamil UI, English
  pack in English UI).
- `avaiCouncil.js` splits into one copy file per pack; the Tamil file keeps its
  "no Latin letters" test.
- The council picker shows installed packs; the Tamil avai stays the default
  and the home of the app.

## 10. Phased plan

| Phase | What lands | Exit check |
|---|---|---|
| 0 | This doc, reviewed | Valav confirms the council and the pack seam |
| 1 | First PR (new work): a parity snapshot test that records prompts, routing, gate results, and `/avai/ask` output for the v1 eval set on current `main`. Then the pack seam: move Tamil strings, frame, style gate, evals into `packs/ta_sangam/`; engine reads `pack.yaml`. One PR per area. Starts after #181–#183 merge. | The snapshot test exists and is green before the first move; every move PR keeps it and all existing tests passing unchanged |
| 2 | English corpus: ingest scripts, `datapackage.json` per work, schema fields `text` and `edition`, early-modern tokenizer | Schema CI green; every record names its edition and licence; corpus stats published |
| 3 | English council: five personas, routing, frame and register gates, messages | `/avai/ask` with `pack=en_poets` answers with valid citations on the gold set; zero cross-pack citations |
| 4 | Evals and review: gold set, robustness, evalset, model eval per pack, scholar sign-off | Gold-set pass rate at or above v1's; reviewer named and signed off |
| 5 | Discussion and bench: `/avai/discuss` per pack, bench poets, then cross-pack comparative sessions (for example tiṇai landscapes beside English pastoral) | Discussion evals pass per pack; comparative mode cites both packs correctly |
| 6 | App: pack picker and English copy | 390 px and desktop checks; Tamil home unchanged |

Phases 2 and 3 can run in parallel once phase 1 lands. A third pack (another
classical literature) should need only phases 2–4.

## 11. Open decisions

1. **Council**: confirm Johnson, Dickinson, Shakespeare, Blake, Puttenham, with
   Chaucer, Milton, Wheatley on the bench. The main alternative is Chaucer as
   convener (the frame-tale host) with Johnson in the grammar seat.
2. **English reviewer**: who signs off the gold set and personas.
3. **Comparative mode**: is cross-pack discussion part of v2, or v3.
4. **Folger**: ask for permission, or stay on Gutenberg line numbering.
5. **Ingestion host**: run from a maintainer's machine, or allowlist gutenberg.org.

## Sources

- Emily Dickinson Museum, copyright of Dickinson's work: https://www.emilydickinsonmuseum.org/emily-dickinson/poetry/copyright-issues-and-dickinsons-work/
- Project Gutenberg, permissions and trademark: https://gutenberg.org/policy/permission.html
- William Blake Archive, conditions of use: https://terpconnect.umd.edu/~mgk/blake/conditions.html
- Folger Shakespeare, terms of use: https://shakespeare.folger.edu/terms-of-use
- Gutenberg editions checked: https://gutenberg.org/ebooks/12242, https://www.gutenberg.org/ebooks/12241, https://gutenberg.org/ebooks/2678, https://www.gutenberg.org/ebooks/16420, https://www.gutenberg.org/ebooks/1934, https://gutenberg.org/ebooks/4678, https://www.gutenberg.org/ebooks/1041, https://www.gutenberg.org/ebooks/100
