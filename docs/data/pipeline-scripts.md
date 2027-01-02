# Pipeline Scripts

Reference for every `backend/python` script that generates or derives corpus
data, and the rule that governs all of them:

> **If a script generates a field once, a later run of any script must
> preserve it.** Re-running a pipeline to pick up new verses, fix a bug, or
> pull in a source correction must never silently revert a field that some
> earlier run — by that script or a different one — already filled in.

Everything below is run from `backend/python/` with the virtualenv active
(`python -m venv .venv && .venv/bin/pip install -r requirements.txt`; see
`README.md` › Python Pipeline for setup).

---

## 1. Pipeline order

```
scrape_poem  →  normalize_all  →  build_graph
   (raw/)        (normalized/)     (knowledge graph)
                        ↓
          translate_with_gemini / extract_etymology
             (AI drafts, always `verified: false`)
                        ↓
                    vectorize
                (embeddings + search)
```

`normalize_all` writes the `data/texts/{poem_id}/normalized/*.json`
records — nothing downstream ever touches `raw/`. `build_graph.py` and
`vectorize.py` are read-only fan-outs at the end: each derives its own
artifact from whatever the corpus currently holds and never writes back into
`data/texts/`.

## 2. Scripts

### `scraper/scrape_poem.py` — Scrape

```bash
python -m scraper.scrape_poem --poem natrinai
python -m scraper.scrape_poem --poem all       # every poem in scraper/registry.py
```

Fetches source pages from sangathamizh.com into `data/texts/{poem_id}/raw/`.
**Preservation:** re-running re-fetches every page and overwrites `raw/`
wholesale — that's fine, because `raw/` only ever holds a scrape of the source
site, never AI output. If the source page hasn't changed, the re-fetch is a
no-op in substance.

**A scrape may not replace the stored verse text (#180).** `raw/` is disposable,
but `normalize_all` rebuilds every record from it, so a page that dropped a
line, renumbered a verse or swapped a line for a lacuna marker would silently
overwrite what the corpus holds. Before writing anything, the run compares each
fresh record's verse text (`sangamTamil` / `lines`) with the record stored in
`normalized/` — which is the authority, because `raw/` is not kept. On any
difference it **refuses the run, writes nothing, and prints a short diff per
record**:

```text
refusing to rebuild: the scrape disagrees with the stored verse text for 1 record(s); nothing was written.
mullaippattu_15 (9 → 10 line(s)):
  line 1: "யின்றுயில் வதியுநற் காணா டுயருழந்து" → "........................... காணாள், துயர் …"
  + line 10: "அஞ்செவி நிறைய ஆலின................"
```

`--allow-text-change` is the operator saying they have read that diff; the run
then proceeds and the merge keeps every annotation it can still place (see
`merge_word_annotations`). All pages are buffered before the first write, so a
refusal is all-or-nothing rather than half a poem.

> **Pending decision — Project Madurai versus sangathamizh.com.** The committed
> mullaippattu corpus is not the site text: `fa8f7bda` repaired it from Project
> Madurai, and a plain re-scrape disagrees on sections 11, 14, 15 and 16 (three
> gain a lacuna line, and `_15` loses a Project Madurai line to a site
> fragment). Until a reviewer rules on which edition is authoritative, the
> **committed corpus stands** and the scrape is refused. Do not reach for
> `--allow-text-change` to make the diff go away.

### `scraper/scrape_projectmadurai.py` — Fill idyll gaps

```bash
python -m scraper.scrape_projectmadurai --poem all
python -m scraper.scrape_projectmadurai --poem maduraikanchi --dry-run
```

Fills the idyll line gaps and repairs heading-range defects left by the primary
source, using the complete Project Madurai edition of each idyll. Existing lines
and word annotations are preserved; only missing lines are inserted, and section
`lineStart`/`lineEnd` are re-derived when the source heading was wrong. The
script also updates `data/schema/known_line_gaps.json`, so a clean validation
run stays its normal green state.

Every record this pass edits is merged against the copy it read (#186), so the
repair cannot quietly erase a value it did not author: annotations on a replaced
line are carried onto the words that survived and the rest are parked in
`etymologyStale` (`annotationsNeedReview`), and a `verified` sign-off is revoked
with `needs_review` when the citation it names — `sangamTamil`, `lineStart`,
`lineEnd` — moved. See § *Still unprotected* for the two things this still does
not do.

Source pages are cached under the already-ignored `data/texts/<poem>/raw/`.

### `scraper/scrape_pathinen.py` — Thirukkural + Naladiyar

```bash
python -m scraper.scrape_pathinen --work all
python -m scraper.scrape_pathinen --work thirukkural
```

Ingests the first two Pathinenkilkkanakku works from Project Madurai:

| Work | Tamil | English |
|---|---|---|
| Tirukkural | `pmuni0001` | G. U. Pope et al., 1886 (`pmuni0153`) |
| Naladiyar | `pmuni0016` | G. U. Pope / F. W. Ellis, 1893 (`pmuni0711`) |

Both translations are public domain. Four verses that are missing or
mislabelled in the HTML editions are filled from the other Project Madurai
editions and the Internet Archive scan of the same translation. No machine
translation is used.

### `scraper/scrape_wikisource.py` — Structural epics from Tamil Wikisource

```bash
python -m scraper.scrape_wikisource --work all
python -m scraper.scrape_wikisource --work manimekalai --offline
```

Harvests the epics Wikipedia cannot give us: Wikipedia holds the explanation,
[Wikisource](https://ta.wikisource.org) holds the text. Both are CC BY-SA 4.0,
so every record carries its page URL in `source` and the work carries a
`contributors.md` attribution block.

| Work | Adapter | Records | Markup handled |
|---|---|---:|---|
| `manimekalai` | `manimekalai` | 31 (patikam + 30 kādai) | `== NN.காதை ==` + `<poem>`, edition line markers `----12-090` stripped |
| `perunkathai` | `perunkathai` | 99 chapters / 5 kāṇṭam | verse zone after `*பாடல் மூலம்`, `<poem>` blocks, wrapped headings rejoined, declared lacunae skipped |
| `ramavataram` (Kamba Ramayanam) | `kamba` | 125 paṭalam, 10,392 numbered verses | `<center><big>'''9. அகலிகைப் படலம்'''` title, bold scene lines → `scenes[]`, stanza numbers stripped |

Three rules the adapters enforce:

1. **Only the verse zone.** Editorial prefaces, prose summaries and translation
   cribs sit outside the verse marker or `<poem>`, so they are dropped instead
   of being ingested as poetry.
2. **Lacunae are preserved, never invented.** Perunkathai's surviving text is
   discontinuous (book 1 starts at chapter 32); a page that declares itself lost
   is recorded in `datapackage.json → openSangam.problems`, not fabricated.
3. **Source defects stay visible.** OCR slips and numbering collisions are left
   in place and every record stays `verified: false`.

Raw wikitext is cached under `data/texts/<work>/raw/` (gitignored), so
`--offline` re-runs the parsers with no network. Output is per-record
`normalized/*.json`, the combined `<work>.json`, a Frictionless
`datapackage.json` and `contributors.md`.

Structural works do not fit the idyll model (line numbering restarts per
chapter), so these records use the schema's third `anyOf` branch:
`sectionNumber` + `structure`, with `lineStart`/`lineEnd` omitted. See
[`docs/research/tamil-wiki-scout.md`](../research/tamil-wiki-scout.md) for the
licence analysis and per-work page counts.

### `normalizer/normalize_all.py` — Normalize

```bash
python -m normalizer.normalize_all --poem natrinai
python -m normalizer.normalize_all --poem all
```

Rebuilds `data/texts/{poem_id}/normalized/*.json`, the combined
`{poem_id}.json`, and `datapackage.json` from `raw/`. Because it *rebuilds*
every record from `raw/` — which never contains AI output — a naive re-run
would silently wipe every `english` translation and every word's
`root`/`urichol`/`etymology`/`gloss` back to null the next time someone
re-scrapes a poem to fix a typo or add missing verses.

**Preservation:** `merge_generated_fields()` carries these fields forward
from the normalized file already on disk before overwriting it:

| Field | Rule |
|---|---|
| `english`, `englishMeta` | Always kept — `raw/` never has an `english` field. |
| `urai` | A fresh non-empty value from `raw/` wins (a real source correction); otherwise the existing value is kept (it may be an AI draft `raw/` never had). |
| `poet` | Kept when the rebuilt record has none. The 10paddu branch of `normalize_record()` sets no `poet` and `raw/` carries none — the idyll names were added to the data directly (#96) — so a rebuild would otherwise erase an attribution it cannot re-derive (#175). A freshly scraped non-anonymous 8thokai name still wins; an anonymous marker counts as "none", so a rebuild never overwrites a name with one. |
| `verified` | Kept **only while the citation is unchanged**. `verified` signs off one text at one place, so if the fresh `raw/` disagrees with the stored record on `sangamTamil`, `number`, `sectionNumber`, `lineStart` or `lineEnd`, the sign-off is revoked and `needs_review` is set instead. |
| `needs_review` | Set to `true` when a sign-off is revoked (text or line/verse number changed under it). Sticky: a later run whose text matches again does **not** clear it — only a human does. |
| `root` / `urichol` / `etymology` / `gloss` (per word), `etymologyMeta` | Matched **by the word's own text**, not by position — see below. |

**Word annotations after a source-text change.** A source correction can insert,
drop or rewrite words, so a positional copy cannot be trusted. `merge_word_annotations()`
works from the word's **surface form**:

1. If the word lists are identical in order and text, the old positional copy happens and
   nothing else changes — this is the normal re-normalize, and it stays byte-for-byte stable.
2. Otherwise every word whose form still occurs keeps its annotation, consuming repeats in
   order: the second `சொல்` takes the second stored annotation, never the first one twice.
   The entries parked in `etymologyStale` are candidates too, so a word that comes back to the
   verse re-absorbs the annotation waiting for it, and a word that was annotated again
   supersedes its parked copy (taking only the fields the fresh run left empty).
3. A word whose form is gone from the verse, and which carried an annotation, is moved to
   **`etymologyStale`** on the record — a list of the old word entries (`form`, `root`,
   `urichol`, `etymology`, `gloss`). Nothing is erased.
4. That record is flagged **`annotationsNeedReview: true`**. This is deliberately *not*
   `needs_review`, which means a revoked scholar sign-off with its own clearing rules.
5. `etymologyMeta` is kept and marked `"stale": true`, because the run that produced it
   annotated an earlier text. provider/model/promptVersion/runId all survive.

The rule the merge follows: **a re-run may leave a word unannotated, but it may never
un-annotate one.** A word that is new stays `null` — inventing an annotation is worse than
leaving a gap.

`etymologyStale` and `annotationsNeedReview` describe **what is still out of place**, not
history: every run recomputes both from the leftovers of one matching pass, so an empty queue
clears both, and neither clears while something is still parked. `etymologyMeta.stale` is
independent — it says the provenance predates the current text, so it can be `true` with an
empty side field and no flag (a pure reorder matches every word, parks nothing, and still
leaves the run older than the text it annotated).

**Clearing `annotationsNeedReview`.** Same shape as the sign-off queue — read the verse
against the source, then act on `data/texts/<work>/normalized/<id>.json` (the copy the merge
reads) and on the combined `data/texts/<work>/<work>.json` (the copy the reader and the
manifest hash):

- **the words came back to the verse** → nothing to do by hand: the next `normalize_all` run
  re-attaches each parked annotation by form and clears both keys. Check where it landed, and
  regenerate the baseline if the count moved;
- **the change was a real source rewrite** → re-run `python -m ai.extract_etymology` for that
  verse. Since #186 the fill retires the parked entries itself: a word that is present and
  annotated again absorbs the parked copy (only the fields the fresh run left empty) and
  leaves the queue, so the queue empties once every word it listed is back. Entries parked
  for a word the source dropped stay, flag included — those still need a human;
- **you reviewed the leftovers yourself** → move each one onto the word that came back, then
  delete `etymologyStale` and clear `annotationsNeedReview` in both files;
- either way, if the annotation count legitimately drops, **regenerate
  `data/pipeline/manifest.json` in the same change**, or `--compare` reads the intended drop
  as a regression (see the manifest section below).

**Clearing `needs_review`.** The flag is how the pipeline hands a record back to
people. To clear it, re-read the verse against the source, then edit the record:

- sign-off still valid for the new text → `"verified": true, "needs_review": false`
- sign-off withdrawn, AI drafts stay drafts → `"verified": false, "needs_review": false`

The flag is stored in **two** files, and both have to be cleared for the same
record id:

| Write to | Because |
|---|---|
| `data/texts/<work>/normalized/<id>.json` | `normalize_all` merges from here (`load_existing()`), so this is the copy that would put the flag back |
| `data/texts/<work>/<work>.json` | the combined file the reader imports, and the one `pipeline/manifest.py` hashes in `normalizedFiles` |

Clearing only the combined file leaves `normalized/` flagged, and the next
`normalize_all` run copies it straight back. Clearing only `normalized/` leaves
the reader — and `--compare` — still looking at a flagged record.

Re-running `normalize_all` on its own does **not** clear the flag: it is
sticky, carried forward from `normalized/` for as long as the record stays
unverified (`merge_generated_fields()`). Deleting `normalized/` and re-running
would clear it, but it also throws away every `english`/`urai` draft, every
word's `etymology`, and the idyll `poet` names, which live **only** in those
files and are not recoverable from `raw/` — so edit the two files instead.

Nothing surfaces the queue yet: there is no `--list-needs-review` command and the
reader does not render the flag. Records carrying it degrade to the existing
`verified: false` draft labelling in the reader
(`frontend/src/content/processedContent.js`), so nothing is mislabelled — but a
human has to find them with:

```bash
grep -rl '"needs_review": true' data/texts/*/normalized/ data/texts/*/*.json | sort
grep -rl '"annotationsNeedReview": true' data/texts/*/normalized/ data/texts/*/*.json | sort
```

The second grep is the same stopgap for the **annotation** queue: `annotationsNeedReview`
also has no command and no reader surface yet, so the flag lives only in the data until
someone looks for it.

**Section line ranges are renumbered after a text change (#180).** A section's
`lineStart`/`lineEnd` come from the heading the site prints, and those headings
are frequently stale by exactly the lines a correction added or removed — the
mullaippattu dry run produced four sections that overlapped their predecessor.
`repair_line_ranges()` walks the sections in order and re-anchors each one after
the previous one ends, preserving each section's line count, so
`validate_corpus` keeps reporting no new overlap. A poem whose ranges are
already contiguous is left byte-identical, which is what keeps a re-normalize of
an unchanged corpus a no-op. If the repair would move a record carrying
`verified`, it **refuses with `LineRangeError` instead**: a sign-off covers one
text at one place, and renumbering around it would revoke it as a side effect.
Re-read the verse, clear `verified` by hand if the citation really moved, then
re-run. The refusal prints as exit **2** (it is a `CorpusWriteError`, like the
scrape refusals), never an uncaught traceback, and it guarantees no writes for
**that poem** — under `--poem all`, poems normalized before it are already on
disk, the same per-work honesty as the scrape writers above.

**The scrape writers merge too (#172).** `scrape_pathinen.write_work()`,
`scrape_wikisource.write_work()` and `scrape_pathinen_minor.write_package()`
rebuild `normalized/` from a fresh parse, so all three now put every record
through `merge_generated_fields()` before writing it
(`normalizer/corpus_write.py`). Sign-offs, `poet`, translations,
`culturalNotes`, provenance and word annotations survive a re-scrape, and a
changed word list parks what it cannot place exactly as a re-normalize does.

They also apply the same **verse-text refusal (#180)** through
`corpus_write.check_text_changes()`: a fresh record whose text differs from the
stored one stops the run before anything is written, naming each record with a
short diff. `--allow-text-change` accepts the reviewed diff. This is separate
from `--allow-orphan-drop`, which is about records that disappeared.

Those writers also refuse rather than erase:

- a stored record the parse no longer produces (an **orphan**) stops the run
  with exit code 2 and **writes nothing** while it carries curated data — a
  sign-off, review flag, poet, translation, provenance or any word annotation;
- an orphan with nothing curated inside also stops the run. There is no safe
  half-state: keeping the file while the combined file drops it hides a record
  from the reader and the manifest. `--allow-orphan-drop` is you saying you have
  reviewed it — then it is deleted, and never a curated one;
- a stored record that cannot be parsed aborts the run instead of being
  overwritten;
- every output is staged to a temp file and replaced atomically, and a reviewed
  orphan is deleted in that same transaction, so a failed run leaves the corpus
  byte-identical and `normalized/` and the combined file always name the same
  records. A delete that ran after the writes could leave the combined file at N
  records while `normalized/` still held N+1 — the half-state this protection
  exists to prevent;
- atomicity is **per work**, not across the batch: `--work all` writes each work
  as it validates it, so an earlier work stays written when a later one refuses.
  Re-run the refused work once it is resolved; a refused `--work all` did not
  necessarily change nothing.

`scraper/scrape_projectmadurai.py` is a different shape: it edits the stored
records in place, so it does not wipe them, but a *replaced* line still loses
that line's annotations without parking them, and a retargeted line range
changes the citation without revoking `verified`. Both remain open.

`normalizer/normalize_to_json.py` is a **deprecated**, maduraikanchi-only
predecessor to `normalize_all.py` — running it caused the exact class of bug
this section describes (two differently-padded, non-merged copies of every
maduraikanchi record). Do not run it; it's kept only for history.

### `normalizer/canonicalize_poets.py` — one spelling per poet

```bash
python -m normalizer.canonicalize_poets                 # dry run: report only
python -m normalizer.canonicalize_poets --write         # rewrite `poet` in the corpus
python -m normalizer.canonicalize_poets --write --refresh-authority
```

The corpus was scraped from several sources, so the same poet appeared under
different spacing and with trailing punctuation: **565 distinct `poet` strings
that collapse to 508 poets**, 47 groups of duplicates (four spellings of
பாலைபாடிய பெருங்கடுங்கோ; `வெள்ளிவீதியார்` vs `வெள்ளி வீதியார்`). Those duplicates
produced duplicate `Poet -` notes in the Obsidian vault and split the
knowledge-graph poet nodes.

| File | Role |
|---|---|
| `data/library/tamilwiki-poets.json` | 1,660 poet names from tamil.wiki categories — the spelling authority. Names, roles and page sizes only; **no article text is copied** |
| `data/library/poet-aliases.json` | `raw spelling → canonical spelling` (55 entries), merged on every run so a later re-scrape of an old spelling is still fixed |
| `normalizer/poet_alias.py` | `canonical_poet()` — imported by `normalize_all`, `build_graph` and `export_obsidian` so all three agree |

Policy, in order:

1. A name the authority knows wins, matched on Tamil letters only, so whitespace
   variants resolve to the reviewed spelling.
2. A name the authority does not know keeps the corpus's most frequent spelling —
   the script never invents a join or a split.
3. A **single-spelling name is left alone**: re-spacing it would churn the corpus
   and rename existing `Poet -` notes for no benefit. Only real duplicates move.
4. Colophon placeholders (`ஆசிரியர் அறியப்படவில்லை.`) become `poet: null`, which is
   what the schema means by unattributed — 78 records across 5 spellings.

Idempotent: a second run reports 0 changes. After a run, rebuild the derived
data with `python -m knowledge.build_graph` and
`python -m knowledge.export_obsidian`.

`--write` rewrites `data/library/poet-aliases.json` **only when the alias table
itself changed (#180)**. It used to restamp `updated` with today's date and
re-emit `stats` in a different key order on every run, which churned a curated
file and moved `poetAliasesSha256` in the manifest for no reason — and the
guard cannot see that, because it only reads the alias hash when the poet count
drops. The comparison is on `aliases`, not `stats`: the stats describe the
corpus as scanned, and the run that rewrites `poet` fields legitimately changes
what the next scan sees, so judging the write by them would make every run after
a real rewrite write again.

### Machine-drafted fields — generation pipeline

`english`, `urai` and the per-word `root`/`urichol`/`etymology`/`gloss` fields
are drafted by the scripts below and preserved across re-normalizes by
`normalize_all.py` (table above). The pipeline was removed in #136 and restored
here, with the `cli.py` entry point and tests that were missing before; the
nightly `translate-english.yml` workflow is still gone — runs are manual.

#### `ai/translate_with_gemini.py` — Translate verses

```bash
python -m ai.translate_with_gemini --status
python -m ai.translate_with_gemini --lang english --limit 5 --dry-run
python -m ai.translate_with_gemini --lang english --limit 200
```

Phased, resumable, concurrent batch translation of `english`, `urai` and
`yazhi_urai`. Every run rebuilds progress from disk (never trusting the state
file's counters), picks a bounded batch from the current phase, writes each
verse back with `verified: false` and an `englishMeta` provenance block, and
appends a run record to `data/pipeline/translation-state.json`. Uses OpenRouter
by default (`OPENROUTER_API_KEY`); set `SANGAM_TRANSLATE_BACKEND=gemini` to use
the Gemini SDK (`GEMINI_API_KEY`).

#### `ai/translate_all.py` — All three language passes

```bash
python -m ai.translate_all --status
python -m ai.translate_all --limit 200
python -m ai.translate_all --only urai --limit 50
```

Convenience wrapper that sequences `urai` → `yazhi_urai` → `english` as three
subprocess runs of `translate_with_gemini.py`, forwarding the shared flags.

#### `ai/extract_etymology.py` — Word glossary

```bash
python -m ai.extract_etymology --status
python -m ai.extract_etymology --limit 200
```

Fills the word-level `root` / `urichol` / `etymology` / `gloss` fields. Per-word
null-ness can't signal "not yet processed" (a bare particle has no root), so
completeness is tracked per verse with an `etymologyMeta` block. Same
`verified: false` rule as translation.

A fill also retires the review queue for the words it lands (#186): a word that
takes a fresh annotation absorbs the copy parked in `etymologyStale` (only the
fields the model left empty) and leaves the queue, and the queue emptying clears
`annotationsNeedReview` with it. Entries parked for words that are still missing
from the verse stay, so the flag still means something.

#### `cli.py` — One entry point

```bash
python cli.py scrape --poem all
python cli.py normalize --poem all
python cli.py translate --lang english --limit 200
python cli.py build-graph
```

Thin dispatcher over `scraper.scrape_poem`, `normalizer.normalize_all`,
`ai.translate_with_gemini` and `knowledge.build_graph`. Each underlying module
keeps its own `main()`; `cli.py` calls the shared `main_from_cli(args)` wrapper
so no logic is duplicated.

Shared helpers (poem order, verse file discovery, `.env` loading) live in
`ai/corpus_io.py`.

### `ai/vectorize.py` — Verse embeddings + semantic search

```bash
python -m ai.vectorize --status
python -m ai.vectorize --poem thirumurugatrupadai
python -m ai.vectorize --search "the young god of the mountains riding a peacock" --k 5
```

Embeds each verse's Tamil + urai + English (concatenated, each field
labeled) via `google/gemini-embedding-001` — the only embedding model
reachable through this project's OpenRouter account; its
allowed-providers setting is restricted to `google-ai-studio` /
`google-vertex` / `anthropic` / etc., which rules out the OpenAI/Cohere/BGE
embedding models one might otherwise reach for. Requires **`chromadb`**,
which lives only in `backend/python/requirements.txt` — install it into
`backend/python/.venv` (a dedicated venv; see §3), never into
`agents/.venv`, which `google-adk` pins to specific `opentelemetry-*`
versions that a stray `pip install chromadb` there will silently bump.

Two outputs, two lifecycles:

| Path | What | Committed? |
|---|---|---|
| `data/generated/vectors/` | The Chroma persistent DB (`sangam_verses` collection) | No — gitignored, like the rest of `data/generated/`: a rebuildable local/deployment index, not source data. |
| `data/knowledge/vectors/{poem_id}.jsonl` | One JSON line per verse — id, metadata, the embedded text, and the vector | Yes — the downloadable artifact, committed like `graph.json`. |

**Preservation:** a verse already present in the Chroma collection is
skipped by default (`--force` to re-embed, same opt-in override as the other
scripts). The `.jsonl` export is always **rewritten from Chroma**, never
appended to — so it can't drift from what's actually indexed, the same way
`refresh_poem_artifacts()` rebuilds a poem's combined JSON from its
normalized files rather than patching it incrementally.

### `knowledge/extract_stories.py` — Akam & Puram story seeds

```bash
python -m knowledge.extract_stories
```

Turns each Sangam verse into a structured story seed: kind (`akam`/`puram`),
archetype, characters, setting, conflict, turn, resolution, theme and cited
evidence. Akam uses the five tiṇai emotional arcs; puram is classified into war,
patronage, hero-stone, kingship, elegy, love, ethics, nature, devotion and
reflection. Writes `data/library/stories.json`.

These are research seeds, not literary retellings. Every story keeps its source
record id and a text/urai excerpt.

A separate hand-curated anthology lives in `data/library/story-anthology.json`
with full Tamil and English retellings and direct source-verse links.

### `knowledge/extract_corpus_entities.py` — Flora, fauna, food, work & emotion index

```bash
python -m knowledge.extract_corpus_entities
```

Builds `data/library/corpus-entities.json`: flora, fauna, food/drink,
occupations, kinship, places/dynasties, landscape motifs and emotions, each with
attestation counts, poem distribution and cited sample lines.

### `knowledge/run_avai_campaigns.py` — Avai research briefs

```bash
# with the local Avai API running on :8080
python -m knowledge.run_avai_campaigns --campaign all --language ta
```

Runs the curated campaigns through the local Avai agents and writes
`data/library/avai-research/<campaign>.json` plus an `index.json` manifest.
Briefs retain citations, evidence status and abstention reasons.

### `knowledge/extract_corpus_artifacts.py` — Material-culture index

```bash
python -m knowledge.extract_corpus_artifacts
```

Scans every normalized verse line for a curated Tamil artifact lexicon
(instruments, ornaments, weapons, transport, ritual objects, vessels, textiles,
tools, writing) and writes `data/library/corpus-artifacts.json` with counts,
forms, poem distribution and cited sample lines. It is a research index, not an
archaeological identification.

### `knowledge/extract_kumari_references.py` — Kumari/Lemuria scan

```bash
python -m knowledge.extract_kumari_references
```

Scans the normalized corpus for Kumari Kandam / Lemuria terms and classifies
each hit as a direct reference, homonym, simile, or later tradition. Writes
`data/library/kumari-references.json`. The current scan finds **no direct
Sangam reference** to Kumari Kandam or Lemuria; see
`docs/research/kumari-kandam-corpus-scan.md`.

### `knowledge/export_obsidian.py` — Obsidian second brain

```bash
cd backend/python
python -m knowledge.export_obsidian --verses index
python -m knowledge.export_obsidian --verses all --clean
```

Exports the corpus, tiṇai, works, poets, artifacts, entities, curated stories,
Avai briefs and articles as a linked Obsidian vault (generated on demand, not committed).
`--verses index` writes one verse-index note per work; `--verses all` also writes
one atomic note per verse.

### `knowledge/build_graph.py` — Knowledge graph

```bash
python -m knowledge.build_graph
```

Reads every normalized poem and rebuilds `data/knowledge/graph.json` +
`data/knowledge/tinai_context.json` from scratch. Both outputs are entirely
derived (nodes/edges/weights mined from whatever the corpus currently holds),
so a full rebuild is always correct for them.

**Do not put curated data in either file.** The miner writes them wholesale and
does not merge. The hand-curated முப்பொருள் (`mudhalporul` / `karupporul` /
`uripporul`, one block per tiṇai) lives in `data/knowledge/conventions.json`,
which `build_graph.py` never reads or writes; `agents/avai/tools/tinai.py`
merges the two files for readers. This split exists because the curated blocks
used to live inside `tinai_context.json` and were destroyed by the next
rebuild. `tests/test_mupporul_split.py::test_generated_tinai_context_carries_no_mupporul_keys`
(backend) fails if the curated keys are moved back into the generated file;
`tests/test_tinai.py` (agents) guards that the curated file is present and
complete.

⚠️ `conventions.json` is **not yet source-reviewed**: each section carries a
section-level quote from one secondary Tamil blog post
(`arangameena_2021_03_07`), and still needs per-value quotes (13 karupporul
categories × 5 tiṇais), a Tolkappiyam sutra line, and native-reviewer sign-off
(issue #155). `transcription_checked: true` means "transcribed from that blog",
not "verified against a primary edition"; `source_reviewed` is the flag that
flips after #155. Treat the field values as provisional until then.

### `pipeline/manifest.py` — corpus fingerprint + regression guard

```bash
cd backend/python
python -m pipeline.manifest --out data/pipeline/manifest.json         # write the baseline
python -m pipeline.manifest --compare before.json after.json        # guard a run
```

`data/pipeline/manifest.json` records what a bad run would quietly shrink: verses
per poem, total verses, distinct poets, per-poem poet coverage
(`poetCoveragePerPoem`), scholar sign-offs (`signedOff`), word-annotation counts
(`annotationsPerPoem`: etymology / root / gloss / urichol words per poem, counting both
`lines[].words` and anything parked in `etymologyStale`), graph
nodes/edges, the sha256 of the two curated inputs — `data/knowledge/conventions.json`
and `data/library/poet-aliases.json` — the sha256 of the generated
`tinai_context.json` and `graph.json`, the sha256 of every normalized poem
file, and `verseTextSha256PerPoem`, a hash of each poem's verse texts alone.
Written atomically (`.tmp` + `os.replace`).

Hashes are taken with CRLF folded to LF, so the baseline reproduces on a Windows
checkout and on CI alike. Every path argument — `--out`, `--texts`, `--knowledge`
and both `--compare` operands — resolves from the repo root, not the cwd, so
`python -m pipeline.manifest --compare data/pipeline/manifest.json after.json`
means the same thing from `backend/python/` as from the repo root.

`--compare` exits **1** when:

- a poem loses verses or disappears
- **a poem's verse text changed while its verse count held** (see below)
- `totalVerses`, `poets`, `graph.nodes` or `graph.edges` drops
- a poem loses poet attribution (`poetCoveragePerPoem.withPoet`), even when
  `poets` holds — see below
- a poem loses word annotations (`annotationsPerPoem`) while its verse count holds or grows;
  a legitimate drop means regenerating the baseline in the same change
- a poem loses scholar sign-offs (`verified` records)
- `conventions.json` changes hash (it is curated, not generated)
- the two files carry different manifest `schema` versions

**Verse text is fingerprinted separately, and a same-count text change is a
hard failure (#180).** `verseTextSha256PerPoem` hashes each poem's verse texts
(sorted, so a pure reordering does not read as a change). `normalizedFiles`
cannot do this job: it moves for an added annotation, a reordered key or a new
translation, so it can only ever be a soft signal. The text hash moves for one
cause — the words changed — and that is the change a re-scrape causes. A poem
whose verse count *grew* is exempt, because growth changes the hash by
definition and growth is allowed.

**Blessing a legitimate text change.** Regenerate the baseline in the same
change that accepts the new text:

```bash
cd backend/python
python -m pipeline.manifest --out data/pipeline/manifest.json
```

That is the whole procedure, and it is deliberately explicit: the old baseline
then describes the old text, and comparing across it fails until someone
commits the new one alongside the corpus edit and a reviewer sees both in the
diff. A baseline written before this field existed carries no hash; an absent
hash is *unknown*, not a change, so an older manifest still compares cleanly.

**This replaces the per-poem content WARNING for text, and keeps it for
everything else.** A metadata-only edit — an annotation run, a `urai`
correction, a reordered key — still prints `poem '<id>' content changed` and
exits **0**, because that is editorial work on a record whose words did not
move. When the text hash already failed, the warning is suppressed for that
poem so one cause is not reported twice. Same for a generated knowledge file
whose hash moved while the corpus counts did not. Exit `2` is usage or I/O: a
bad path, a missing `graph.json`, or an empty corpus — the guard refuses to
write a plausible-looking empty baseline.

**`poets` dropping is a WARNING when `poet-aliases.json` moved with it.** The
count is derived, not scraped: `normalizer.canonicalize_poets --write` merges two
spellings of one poet and the total falls without a verse moving. So the guard
compares `poetAliasesSha256` too — a drop with a *changed* alias hash is a
curated merge (WARNING, exit 0); a drop with an *unchanged* hash is lost
attribution and stays a hard failure. A manifest written before that field
existed carries no hash, which is not evidence of curation — regenerate the
baseline rather than reading the drop as a merge.

**`poetCoveragePerPoem` covers the case `poets` cannot see.** `poets` is a
*distinct set of names*, so a work can lose the field on every record while the
same name survives in another work and the count never moves — the three idylls
whose poet also appears elsewhere lost 118 records that way (#175). Coverage is
recorded per poem as `{withPoet, records}`, beside the verse and sign-off
counts, and counted through `canonical_poet()`, so an anonymous marker
("பெயர் தெரியவில்லை") is not attribution. A drop is a hard failure; an increase
is normal curation; a key absent from either manifest means *unknown*, not zero
— the same rule as `signedOffPerPoem`, so an older baseline is not read as
"no poem has a poet", and it applies to the entry too: a `withPoet` that is not
there is unknown, never a drop to zero. A legitimate drop — a wrong attribution
corrected to anonymous, say — is handled by regenerating the committed
`data/pipeline/manifest.json` in the same change, exactly like a deliberate
`conventions.json` edit. Read the same rule backwards: a baseline without
`poetCoveragePerPoem` is unknown to that guard, so regenerate it before the
poet-coverage guard protects anything. `purananooru` is the reason the check is
per poem and not a corpus ratio: it legitimately carries 0/400 today.

Known gap in that rule: the same merge feeds the knowledge graph, where poets
are nodes (top 40 by volume) and poet→tiṇai / poet→poem edges. A curated merge
can therefore still trip `graph nodes`/`graph edges` as a hard failure even
while `poets` warns. Deciding whether to demote those too needs its own change;
the alias hash is recorded so it can be made without another regeneration.

**`annotationsPerPoem` covers the loss the counts could not see (#176).** A source-text
change used to discard every `root`/`urichol`/`etymology`/`gloss` in the verse while
`totalVerses` held — the only signal was a content-hash WARNING that looks identical to an
editorial improvement. The guard now counts annotated words per poem and fails when one drops
and the poem's verses held or grew. Growth is normal; a key absent from either manifest — or a
count absent from a poem's entry — means *unknown*, not zero; and a poem that lost verses is
already reported as such, so the annotation report is skipped there rather than
double-counting one cause.

**A legitimate annotation drop is a baseline change.** If a human deliberately removes
annotations (or re-annotates a verse to a smaller set), regenerate
`data/pipeline/manifest.json` in the same commit, exactly like a `conventions.json` edit —
otherwise `--compare` and `test_committed_baseline_matches_the_tree` will fail, which is the
intended behaviour.

**Refresh the baseline in the same PR** as any corpus change, and any legitimate
`conventions.json` edit. `tests/test_manifest.py::test_committed_baseline_matches_the_tree`
fails until you do.

**CI runs the guard (#173).** The `corpus-and-python` job builds a manifest of the
checkout and runs `--compare` against the committed baseline on every pull
request and push that touches `data/**`, `backend/python/**` or the workflow.
A `REGRESSION:` line names the poem or count that moved, so the fix is either to
undo the loss or — when the change is deliberate — to regenerate the baseline in
the same PR:

```bash
cd backend/python
python -m pipeline.manifest --out data/pipeline/manifest.json
```

That is the same command as above; committing it next to the corpus edit is what
lets a reviewer see both together. The step assumes the full tree: no CI job is
a sparse checkout today, and if one is ever added without `data/` this step will
fail rather than skip, because a guard that skips itself is not a guard.

### `normalizer/library_gaps.py` — published gap counts

The read-only counterpart to `validate_corpus.py`: where that one asks whether
the records are **valid**, this one asks how much of the library is actually
**there** — text, translation, commentary and scholar sign-off, per work.

```bash
cd backend/python
python -m normalizer.library_gaps              # summary + per-work table
python -m normalizer.library_gaps --markdown   # paste into an issue or PR
python -m normalizer.library_gaps --json       # totals + per-work counts
```

Three sources are compared, and each says something the others cannot:

| Source | Says |
|---|---|
| `data/library/catalog.json` | what was promised, and each work's `availability` (`reader` / `metadata` / `planned`) |
| `data/texts/<work>/normalized/*.json` | what exists, verse by verse |
| `data/pipeline/manifest.json` | the generated index — checked only for agreement with what is on disk |

Per verse it counts `sangamTamil` (can it be read at all), `english`, `urai` /
`yazhi_urai`, and `verified` (`true` only after a scholar sign-off, per
[`data-governance.md`](./data-governance.md)). The per-work table adds a
**coverage** column (`125/10553 = 1.2%`): `availability: reader` only means
normalized verse JSON exists, so a stub and a complete work share that label.
Coverage above the declared count is printed as `31/30 (over declared)` rather
than as 103%, because the number would read as a bug in this tool instead of a
fact about the catalog; `--json` reports `{verses, declared, pct}` with `pct`
`null` in that case.

Seven things are reported but never corrected, because each belongs to a
different owner. The two translation cases get a line each, and a malformed
verse file is its own block below, which is why the summary can print more
headings than these bullets:

- works **readable** on disk but absent from the catalog — normal for the
  Ettuthokai / Pattuppattu corpus, which `catalog.json` scopes itself out of;
  named anyway so the scope stays visible
- directories in `data/texts/` that are **not normalised yet** — `scrape_poem`
  writes `raw/` long before `normalize_all` writes `normalized/`, so these are
  counted from verses, never from directories, and listed separately
- catalogued works with **no verses on disk**
- a declared `translations` language with **no verse in that layer**, and a
  declared language nothing in the schema can measure
- a `count` in the catalog that differs from the number of verses ingested
  (which total is canonical is #197's decision)
- a verse count or `signedOff` count that disagrees with `manifest.json`, i.e. a
  stale manifest — the guard itself is `tests/test_manifest.py`

A malformed or schema-drifted verse file (a layer that is not a string, for
instance) is listed under `bad_files` instead of aborting the run, so one hand-
edited record cannot take the count down with it.

No network, no writes, and it exits 0 whenever the audit ran: the point is to
publish the number, not to gate on it. It is the one command behind the
known-gap count in open-sangam #200.

### `knowledge/review_gaps.py` — native-review counts

Where `library_gaps.py` counts what the library is missing, this one counts what
the **review** is missing: the அவை rows a named Tamil reader still has to sign
(#214). One command, five hand-edited sources, no second worksheet.

```bash
cd backend/python
python -m knowledge.review_gaps             # summary + per-surface table
python -m knowledge.review_gaps --markdown  # paste into an issue or PR
python -m knowledge.review_gaps --json      # machine-readable counts
```

| Surface | Source | The field that signs it |
|---|---|---|
| App copy — § Strings + § அவை மண்டபம் strings | `docs/avai/TAMIL_REVIEW.md` | `Reviewer:` / `Signed:` (one signature for every row) |
| App surface — § App surface strings | same file | the same two fields |
| Pure-Tamil lexicon — loans and allowed | `data/knowledge/tani_tamil_lexicon.json` | per-entry `reviewed` |
| Gate reason templates | `agents/avai/reasons_ta.py` | none — the sign-off is a record in the PR that flips them |
| முப்பொருள் source rows | `data/knowledge/conventions.json` | `source_reviewed` plus `reviewed_by` / `reviewed_on` |
| Canonical totals | `data/knowledge/collection_facts.json` | `reviewStatus` plus `reviewer` / `reviewedOn` |

Three rules keep the count honest.

A sign-off is a **named person and a real calendar date**, and the worksheet
rule is the build gate's own rather than a second implementation of it:
`mobile/scripts/avaiReviewGate.mjs` (`isNamedReviewer`, `isRealIsoDate`) accepts
the same cases. `TBD`, `TBD.`, `anonymous`, `X`, `—` and `20261220` report as
unsigned instead of inflating the number, and `source_reviewed: true` or
`reviewStatus: reviewed` without a name and a date is counted as pending with a
note saying so. A data record may name a handle (`PREETHI2107`): the gate's
letter-only name shape applies to the worksheet's `Reviewer:` field only.

The worksheet is counted as the **two surfaces the index lists**, and only
**live rows** count. A numbered row marked `(removed)` keeps its number but holds
no Tamil to sign, so 272 numbered rows are 270 live ones (224 + 46). A row is
recognised by `^\|\s*(\d+)\s*\|`, so a right-aligned number column still
counts instead of silently counting zero.

A surface with **no per-row field** prints `—` for pending and is excluded from
the total: it is a reading load, not a backlog a flag can drain.

`reasons_ta.py` is read with `ast`, not imported: importing `avai` starts the
agent runtime, and a counting command that takes half a minute is one nobody
runs before a sitting. A source that is missing, unreadable or unparsable exits
**2**, and so does a surface that has a sign-off field and reports **no rows at
all** — a moved file, or a row detector that stopped matching, must not read as
"nothing left".

No network, no writes, exit 0 whenever the audit ran. It is the number behind
the native-review counts in open-sangam #214, and the ruling in #187 is
intentionally not counted: it is a written decision, not a field.

### Still unprotected — read before trusting a full re-run

The verse-text refusal in §2 covers `scrape_poem`, `scrape_pathinen`,
`scrape_wikisource` and `scrape_pathinen_minor`. One path still loses or moves
data without asking, and a full pipeline re-run will exercise it:

| Path | What it still does |
|---|---|
| The `*_urai.py` family | Writes `urai` prose back into `normalized/` without the merge, so a concurrent or earlier re-normalize can overwrite the draft it just produced. |

`scraper/scrape_projectmadurai.py` used to be the first row. It replaced a line
without parking that line's annotations, and retargeted a section range without
revoking the sign-off that named it. `fill_poem()` now merges every record it
edits against the copy it read (#186), so a dropped word's annotation lands in
`etymologyStale` with `annotationsNeedReview`, and `verified` is revoked with
`needs_review` when `sangamTamil` / `lineStart` / `lineEnd` move.

What it still does not do, and a full re-run will still exercise: it writes each
record, the combined file and the datapackage with plain `write_text`, so a crash
mid-poem leaves a half-updated corpus with no rollback; and running it after an
allowed text change re-repairs the text and moves the citation again — it now
revokes the sign-offs it moves instead of leaving them covering the old place.

`ai/extract_etymology.py` used to be the third row: a fill wrote word fields in
place but left the `etymologyStale` queue and `annotationsNeedReview` flag
exactly as they were, so a record stayed flagged after its words were annotated
again. `apply_annotations()` now calls `reconcile_review_queue()` (#186), which
authorises the parked copy onto the word that came back and clears the pair when
the queue empties.

Known and accepted for now; that remaining row needs its own change, and it
should not be run to "fix" a diff the guard just refused.

## 3. Environment — use a dedicated `backend/python/.venv`

```bash
cd backend/python
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Never reuse `agents/.venv` for backend/python work — it's a separate
project's virtualenv (Google ADK + LiteLLM), pinned to specific
`opentelemetry-*` versions. Installing an unrelated dependency there (e.g.
`chromadb`, pulled in by `ai/vectorize.py`) silently drags those pins to a
newer, incompatible version and can break the `agents/avai` service — this
happened once already while building `vectorize.py` and was caught before it
reached a commit, but there was no venv boundary stopping it in the first
place. Keep the two environments physically separate.

## 4. Governance

Every AI-drafted field lands `verified: false` until a scholar reviews it —
see [docs/data/data-governance.md](./data-governance.md) §2 and §5. The
preservation rule above and that verification flag are independent: a script
re-run must never destroy a draft, verified or not.
