# Content Model v3

One shape for every piece of language content in the Yazhi corpus — original
verse, modern prose, translations, word glosses, cultural notes, inscriptions,
manuscripts and UI strings — so that one annotation and review pipeline can
serve all of them.

The v2 poetry record is **a projection** of v3. The reader, the graph builder,
the vectorizer and the Avai agents keep consuming v2 until each is migrated;
nothing has to change at once.

| File | Role |
|---|---|
| `data/schema/document_schema.json` | Canonical v3 document (draft-07). |
| `data/schema/annotation_schema.json` | Standalone annotation contract for the platform API. |
| `data/schema/verse_schema.json` | v2 poetry read model; still validated in CI. |
| `backend/python/normalizer/akshara.py` | Akshara/grapheme clusters and span helpers. |
| `backend/python/normalizer/model_v3.py` | v2 ⇄ v3 migration, projection and `--check` CLI. |
| `backend/python/tests/test_model_v3.py` | Round-trip and schema contract tests. |

---

## 1. Shape

```
document
├── schemaVersion "3.0.0"
├── id            kurunthokai_001
├── kind          verse | section | chapter | page | inscription |
│                 manuscript | artifact | ui-string | note
├── work          { id, title?, collection? }
├── ordinal       { number } | { sectionNumber, lineStart, lineEnd }
├── meta          { title?, heading?, poet?, tinai, speaker?, patron?, turai?, meter? }
├── text
│   ├── original  { id, role:"original", lang, script, variant, value, lines[] }
│   └── layers[]  { id, role, lang, script, value, status, provenance, revisions[] }
├── annotations[] { id, target, type, lang, script, value, status, author, … }
├── audio         { url }
└── provenance    { source, rights, verified, runs[] }
```

### 1.1 Language is data, not a layout mode

Every text value carries `lang` (BCP-47) and `script` (ISO 15924). Tamil is
`ta` + `Taml`; an English translation is `en` + `Latn`; an ISO-15919
transliteration is `ta` + `Latn`. The reader selects a layer; it never guesses
from the glyphs. This also keeps the single-language interface policy
(`docs/LANGUAGE_POLICY.md`) enforceable at the data layer.

### 1.2 Annotations are the unit of work

A word's `root`, `urichol`, `etymology` and `gloss` are no longer fields on the
word. They are annotations with a target of `kind: "word"`. A translation is a
text layer with provenance; a cultural note is an annotation of type
`cultural-note`; a metrical note is `poetics`. One review pipeline covers all:

| Field | Meaning |
|---|---|
| `target` | `document`, `line`, `word` or `span` (with `lineNumber`, `wordIndex`, `span`). |
| `type` | `modern-prose`, `translation`, `transliteration`, `gloss`, `root`, `urichol`, `etymology`, `sandhi-split`, `poetics`, `cultural-note`, `pronunciation`, `tag`, `flag`. |
| `lang` / `script` | What language and script the value is in. |
| `status` | `draft` → `submitted` → `approved` / `rejected` / `needs-review`. |
| `author` / `reviewer` | Who wrote it and who signed it off. |
| `provenance` | Provider, model, prompt version, run id for machine drafts. |
| `revisions[]` | Append-only prior values. |

Per `docs/data/data-governance.md`, only `status: "approved"` may be presented
as verified. `provenance.verified` is the document-level flag; it does not
upgrade an individual draft.

### 1.3 Spans are aksharas, never bytes

Annotation spans use grapheme-cluster offsets. `கொ` is one unit; `க்த` is two;
`க்` is one. `akshara.graphemes()` is the single definition used by the
migrator and (later) the annotation UI. Codepoint spans are allowed but must not
start or end inside a cluster.

---

## 2. Migration and projection

```bash
cd backend/python
python -W ignore -m normalizer.model_v3 --check        # all 5,912 records
python -W ignore -m normalizer.model_v3 --write ../data/documents
```

`--check` migrates every `data/texts/*/normalized/*.json`, validates the v3
document and every annotation, projects back to v2, validates that, and asserts
every non-null v2 value survived. It is a CI gate. `--write` emits the v3
documents; it is opt-in so the canonical tree is not duplicated until the
reader consumes v3.

Mapping rules:

| v2 | v3 |
|---|---|
| `id`, `poem`, `number` / `sectionNumber`+range | `id`, `work.id`, `ordinal` |
| `tinai`, `poet`, `title`, `heading` | `meta` |
| `sangamTamil`, `lines[].text`, `lines[].words[].form` | `text.original.value`, `lines[].value`, `lines[].words[]` (with grapheme `start`/`end`) |
| `urai`, `yazhi_urai`, `english`, `transliteration` | `text.layers[]` with `role` and language |
| `poetics` | annotation `type: poetics` |
| `culturalNotes[]` | annotations `type: cultural-note` (`attributes` keeps title/category/references) |
| word `root`/`urichol`/`etymology`/`gloss` | word annotations |
| `*Meta` blocks | `provenance.runs[]` + layer/annotation `provenance` |
| `audioUrl`, `source`, `verified` | `audio.url`, `provenance.source`, `provenance.verified` |

Absent and `null` are treated as equivalent for optional nullable fields
(`poet`, `urai`); every other value round-trips exactly.

---

## 3. What v3 enables

- **One corpus, one store.** The annotation platform writes annotation records
  (`annotation_schema.json`); export merges approved ones into documents.
- **Multilingual originals.** A document can carry several `original` and
  `translation` layers with different `lang`/`script`; RTL and non-Tamil
  scripts need no reader rewrite.
- **Honest provenance.** Every draft is traceable to a run, and every approval
  to a reviewer.
- **Downstream reuse.** `adhan` training data, `illakiya` lexicon and the
  knowledge graph are projections of the same v3 documents.

## 4. Not yet done

- The static reader still reads v2. Add a v3→reader adapter or bake
  `--write` output once the reader is migrated.
- `repos/data` remains a stale mirror (18 works vs 36 here) and is not yet a
  generated export; see the corpus audit.
- The annotation platform backend is not built yet. v3 is its data contract.
