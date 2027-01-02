# Gate — open-sangam

Status: current · Verified: 2027-01-02 against `main`

Run `./check.sh` from the repo root for the local gate (flags: `--only id,id`, `--skip id,id`, `--live`, `--skip-install`, `--list-gates`, `--help`; logs in `.ci/logs/`). Raw commands below.

```bash
# Frontend (CI: lint-and-build)
cd frontend && npm ci && npm run lint && npm test && npm run build

# Mobile guards (CI: lint-and-build)
cd mobile && npm test

# Corpus and backend (CI: corpus-and-python)
pip install -r backend/python/requirements.txt
cd backend/python
python -m normalizer.validate_corpus
python -m pipeline.manifest --out /tmp/manifest-after.json
python -m pipeline.manifest --compare data/pipeline/manifest.json /tmp/manifest-after.json
python -m pytest tests -q

# Avai agents (CI: avai-tests; no API key needed)
pip install -r agents/avai/requirements.txt
cd agents
python -m pytest avai/tests -q
python -m avai.evals.fast_eval
python -m avai.evals.eval_pulavar_citations
```
