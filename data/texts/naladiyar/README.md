# நாலடியார் — Naladiyar

400 quatrains in 40 chapters: 13 on virtue, 24 on wealth, 3 on love.

## Provenance

| Layer | Source | Rights |
|---|---|---|
| Tamil text | Project Madurai `pmuni0016` | freely distributable e-text |
| English translation | G. U. Pope and F. W. Ellis (1893), Project Madurai `pmuni0711` | public domain |
| Urai, yazhi_urai, transliteration, poetics, notes, word glosses | Avai study-layer studio (`backend/python/ai/generate_study_layers.py`) | project-generated drafts, CC BY-SA 4.0, `verified: false` |

Verses 195 and 261 are absent from the Project Madurai English HTML; their
translations are transcribed from the Internet Archive scan of the same
public-domain Pope/Ellis edition. Tamil is taken from the complete Tamil page.

Regenerate:

```bash
cd backend/python
python -m scraper.scrape_pathinen --work naladiyar
```

Fill or refresh the reader's scholarly layers (Avai personas, one verse per
chat call; existing values are only overwritten with `--force`):

```bash
cd backend/python
python -m ai.generate_study_layers --work naladiyar --start 1 --limit 5 --dry-run
OPENROUTER_API_KEY=... SANGAM_AGENT_MODEL=... \
  python -m ai.generate_study_layers --work naladiyar --workers 4
```

All 400 records have Tamil + English + the six generated layers. Every
generated field is a machine draft with a `*Meta` provenance block; `verified`
remains false until a scholar reviews them. The pipeline rule in
[`docs/data/pipeline-scripts.md`](../../../docs/data/pipeline-scripts.md)
keeps these fields alive across a re-scrape and re-normalize.
