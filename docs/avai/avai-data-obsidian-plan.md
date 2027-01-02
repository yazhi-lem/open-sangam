# Avai data and Obsidian refresh plan

Status: draft
Expires: 2026-12-16
Owner: open-sangam maintainers
Scope: scrape → normalize → derive → Obsidian refresh for Avai, including the `09 Avai` vault section. No implementation is included here.
Verified: 2026-12-02 against `main@ffa4d0e7`

**Read this first when resuming.** The user asked for the plan only and will
approve the process before code changes. Do not scrape new content until step 1
is merged.

## The blocker

`knowledge/build_graph.py` rebuilds `data/knowledge/tinai_context.json` from
scratch. It currently writes only:

```text
verseCount, topPoets, poemBreakdown, attested, sampleVerses
```

That would wipe the `mudhalporul` / `karupporul` / `uripporul` data added in
#166 on the next scrape + build-graph run. **Fix this before any scrape.**

## Correct order

```text
0. Backup + baseline tests
1. Move curated mupporul out of tinai_context into data/knowledge/mupporul.json
2. Make build_graph write derived stats only; never touch curated data
3. Add drift/preservation tests (mupporul hash survives two builds)
4. Add Avai retrieval tool + Obsidian metadata manifest
5. Add 09 Avai vault notes
6. Add refresh script with preview mode
7. Scrape → normalize → extract → vectorize → build_graph → export_obsidian
8. Diff preview, run fast_eval + live smoke, then official export
```

## Data ownership

| Data | Owner | Generated? | Avai read path |
|---|---|---|---|
| `data/texts/*/raw/` | scraper | source | never directly |
| `data/texts/*/normalized/` | normalizer | derived | `get_verse`, retrieval |
| AI layers inside normalized | translate/extract | derived | reader/urai |
| `data/knowledge/mupporul.json` | curated | **never rebuilt** | பொருள் gate, `mupporul` |
| `data/knowledge/tinai_context.json` | build_graph | derived stats | Tiṇai tool |
| `data/knowledge/graph.json` | build_graph | derived | graph tool |
| `data/library/corpus-*.json` | extract scripts | derived | artifact/entity tools |
| `data/library/story-anthology.json` | extract_stories | derived | story tool |
| Obsidian vault (generated locally) | export_obsidian | generated, not committed | **Avai never reads it** |

## No-loss rules

- Atomic writes: write `.tmp`, then `os.replace()`.
- Backup `data/` before a refresh; regenerate any local Obsidian vault from it.
- Preview vault to `/tmp` and diff before official export.
- Never use `--clean` by default; normal export + `prune_stale()` is enough.
- Counts/schema gate before and after: verses, poems, poets, graph nodes/edges.
- Revalidate citations after a scrape; line numbers/quotes can move.
- Drift tests: `mupporul.json` vs API; Avai council manifest vs `health.capabilities()`.

## New content order

### Existing work

```bash
cd backend/python
python -m scraper.scrape_poem --poem kurunthokai
python -m normalizer.normalize_all --poem kurunthokai
python -m normalizer.canonicalize_poets --write
python -m ai.translate_with_gemini --poem kurunthokai --lang english --limit 200
python -m ai.extract_etymology --poem kurunthokai --limit 200
python -m ai.vectorize --poem kurunthokai
python -m knowledge.extract_stories
python -m knowledge.extract_corpus_entities
python -m knowledge.extract_corpus_artifacts
python -m knowledge.extract_kumari_references
python -m knowledge.build_graph
python -m knowledge.export_obsidian --verses index
```

### New work

1. Add poem id to `backend/python/scraper/registry.py`.
2. Add `ta`, `en`, `availability: reader` to `data/library/catalog.json`.
3. Run the same pipeline.

### New poet

```bash
python -m normalizer.canonicalize_poets
python -m normalizer.canonicalize_poets --write --refresh-authority
```

## Obsidian `09 Avai` plan

Proposed notes:

```text
09 Avai/
  Avai - Overview.md
  Avai - Council.md
  Avai - Poet - Nakkirar.md … Paranar.md
  Avai - Workflow - qa … general.md
  Avai - Gate - Aram / Porul / Inbam.md
  Avai - Contract - Output.md
  Avai - Data - Mupporul.md
  Avai - Source - arangameena-2021-03-07.md
  Avai - Readiness.md
  Avai - Runbook.md
 01 Maps/Map - Avai.md
```

- `Map - Avai` linked from `00 Home`.
- New tags: `#avai`, `#avai/council`, `#avai/workflow`, `#avai/gate`,
  `#avai/contract`, `#avai/data`, `#avai/readiness`.
- Graph colour query `tag:#avai`.
- `Avai - Readiness` links to `docs/avai/avai-readiness.md` and its PDF; it does
  not copy the status table.
- Council metadata should come from a generated `data/library/avai-council.json`
  with a drift test, not from a second hand-written table.
- `Avai - Data - Mupporul` reads `mupporul.json`; it does not read
  a local (uncommitted) Obsidian vault generated from it.

## Refresh script

Future `scripts/refresh_obsidian.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
poem="${1:?poem id required}"
cd backend/python
python -m scraper.scrape_poem --poem "$poem"
python -m normalizer.normalize_all --poem "$poem"
python -m normalizer.canonicalize_poets --write
python -m ai.vectorize --poem "$poem"
python -m knowledge.extract_stories
python -m knowledge.extract_corpus_entities
python -m knowledge.extract_corpus_artifacts
python -m knowledge.build_graph
python -m knowledge.export_obsidian --out /tmp/avai-vault-preview --verses index
```

The script must stop at preview; official export is a separate confirmed step.

## Acceptance

- Two consecutive `build_graph` runs leave `mupporul.json` byte-identical.
- Scrape dry-run + preview diff reviewed before official export.
- `pytest avai/tests -q` passes; 325+ tests.
- Gold set citations and red-team abstentions still pass.
- No duplicate `Poet -` notes; no broken wikilinks.
- New verses appear in Work/Poet/Tiṇai/Verse Index/Home counts.
- `09 Avai` generated notes exist and link correctly.
- `git diff` shows only expected generated files.

## Next action

1. User approves this plan.
2. Open PR: **mupporul preservation fix** (step 1–3).
3. Only after that PR merges, scrape or build the `09 Avai` vault.
