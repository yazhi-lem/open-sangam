# Map and read order — open-sangam

Status: current · Verified: 2027-01-02 against `main`

## Read order

1. [`YAZHI.md`](../../YAZHI.md) — identity, ownership and final goals.
2. [`.yazhi/README.md`](../README.md) — index of `.yazhi/dev/` fragments and skills.
3. [`README.md`](../../README.md) and [`docs/README.md`](../../docs/README.md) — product, stack, structure and doc index.
4. [`docs/LANGUAGE_POLICY.md`](../../docs/LANGUAGE_POLICY.md) — strict single-language interface policy.
5. [`agents/avai/README.md`](../../agents/avai/README.md) — Avai agent runbook and environment variables.
6. [`docs/avai/native-review.md`](../../docs/avai/native-review.md) — Tamil review status and packet.

## Repo map

| Path | Owns |
|---|---|
| `frontend/` | React 19 + Vite + Tailwind reader UI |
| `agents/avai/` | சங்க அவை agents, API, evaluations, citation validator |
| `backend/python/` | Scraper, normalizer, validator, vectorizer, pipeline |
| `data/` | Schemas, poem texts, library catalog, knowledge graph |
| `content/` | Long-form articles (canonical source) |
| `mobile/` | Android shell and pure-Node mobile guard tests |
| `docs/` | Architecture, API, governance, library, runbooks |
| `obsidian-vault/` | Generated Obsidian export — do not hand-edit |
| `skills/` | Repo-local skills pointer |
| `archives/` | Retired plans |

## Cross-repo

- Consumes: corpus and source data held in-repo; optional model providers configured through environment variables.
- Produced for: readers on the web/mobile reader and Avai API clients.
- Shared skills: `yazhi-skills` (portable) — link, do not copy.
