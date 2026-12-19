# Sangam Avai (சங்க அவை) agent scaffold

M1 scaffold: a single root agent (நக்கீரர் / Nakkirar) wired to the corpus,
knowledge-graph, and tiṇai-context tools, running against **OpenRouter** by
default via LiteLLM. The default topology is hub-and-spoke: நக்கீரர் is the
convener and holds a handoff tool for each specialist; the full five-poet peer
mesh is available as an opt-in (`wire_mesh()`). A2A exposure lands in a later
milestone — the plan is summarised in `archives/2026-10-27-docs-digest.md` §4.

This file is the canonical runbook for the agents; the root `README.md` links
here rather than duplicating it.

## Prerequisites

- **Python 3.10+** (`google-adk` requires it; 3.11 is what CI uses)
- An **OpenRouter API key** — https://openrouter.ai/keys
- No Google Cloud project, no `gcloud` login, and no `GEMINI_API_KEY` are
  needed for the default backend

## Setup

```bash
cd agents/avai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set OPENROUTER_API_KEY
```

`requirements.txt` pulls in `google-adk`, which puts the **`adk`** CLI on your
PATH — that is the binary every command below uses. Confirm with `adk --version`.

## Run it — CLI, not just a browser

`adk run` is a genuine terminal REPL: it prints the agent's replies directly
to stdout and reads your input from stdin, no browser involved. ADK discovers
agents by package name from the **parent** of the agent directory, so run it
from `agents/` (one level up from `avai/`), passing the package name:

```bash
cd agents        # parent of avai/, NOT agents/avai
adk run avai
```

Ask it something the tools can actually answer, e.g.
`Show me kurunthokai_100 and tell me its tiṇai.`

`adk web` is also available if you want the browser-based dev UI instead —
also run from `agents/`, then pick "avai" from the agent dropdown:

```bash
cd agents
adk web
```

For Tamil-first local models, enable deterministic verse grounding:

```bash
cd agents
SANGAM_AGENT_BACKEND=ollama \
SANGAM_AGENT_MODEL=qwen2.5:3b \
SANGAM_MODEL_API_BASE=http://127.0.0.1:11434 \
adk web --extra_plugins avai.grounding.TamilGroundingPlugin
```

For the validated hosted demo path:

```bash
cd agents
SANGAM_AGENT_BACKEND=openrouter \
SANGAM_AGENT_MODEL=deepseek/deepseek-v4.1-flash-1017 \
adk web --extra_plugins avai.grounding.TamilGroundingPlugin
```

## Environment variables

Read by `config.py`; set them in `agents/avai/.env`.

| Variable | Default | Purpose |
|---|---|---|
| `SANGAM_AGENT_BACKEND` | `openrouter` | `openrouter`, `gemini`, or `sarvam` |
| `OPENROUTER_API_KEY` | — | required for the openrouter backend |
| `SANGAM_AGENT_MODEL` | `google/gemini-2.5-flash` | any model id from openrouter.ai/models |
| `OPENROUTER_API_BASE` | `https://openrouter.ai/api/v1` | override for a proxy/gateway |
| `GEMINI_API_KEY` | — | required when `SANGAM_AGENT_BACKEND=gemini` |
| `SARVAM_API_KEY` | — | required when `SANGAM_AGENT_BACKEND=sarvam` (Sarvam subscription key) |
| `SARVAM_API_BASE` | `https://api.sarvam.ai/v1` | Sarvam OpenAI-compatible chat base URL |
| `AVAI_ALLOWED_ORIGINS` | `*` | REST API only: comma-separated CORS origins, e.g. `https://sangam.yazhi.dev` |
| `AVAI_RATE_LIMIT_PER_MINUTE` | `0` (off) | REST API only: `/avai/ask` calls per client per minute; over it returns `429` |
| `AVAI_DEBUG_ERRORS` | unset | REST API only: `1` puts the provider's error text in `502` responses (dev only) |

The embedding step (`backend/python/ai/vectorize.py`) uses the same
`OPENROUTER_API_KEY`, though it reads its own `.env`.

## Switching model backend

- **OpenRouter (default):** set `OPENROUTER_API_KEY`; `SANGAM_AGENT_MODEL`
  picks any OpenRouter-hosted model id (default `google/gemini-2.5-flash`,
  confirmed via a live run to tool-call correctly through OpenRouter).
  `google/gemma-3-27b-it` was tried first per the original plan but does
  **not** reliably tool-call over OpenRouter — it emits the call as literal
  `` ```tool_code `` text instead of invoking the tool — so it's documented
  here as a known-broken option rather than removed outright, in case a
  future OpenRouter/Gemma update fixes it.
- **Gemini direct:** set `SANGAM_AGENT_BACKEND=gemini` and `GEMINI_API_KEY`.
- **Sarvam AI (Tamil-first):** set `SANGAM_AGENT_BACKEND=sarvam` and
  `SARVAM_API_KEY`; `SANGAM_AGENT_MODEL` defaults to `sarvam-105b`. Sarvam's
  chat API is OpenAI-compatible, so it runs through LiteLLM with an
  `api-subscription-key` header. Verify the key and model with a single call
  before running the whole agent:

  ```bash
  cd agents
  python -m avai.evals.sarvam_smoke
  # then the full Avvaiyar agent through Sarvam:
  SANGAM_AGENT_BACKEND=sarvam SANGAM_AGENT_MODEL=sarvam-105b \
    python -m avai.evals.qa_smoke
  ```
- **Self-hosted vLLM/TGI/llama.cpp:** set `SANGAM_AGENT_BACKEND=vllm`,
  `SANGAM_AGENT_MODEL`, and `SANGAM_MODEL_API_BASE` (any OpenAI-compatible
  endpoint). Use a model that reliably supports tool calling, and evaluate it
  against the gold set before making it the primary route.
- **Local Ollama:** set `SANGAM_AGENT_BACKEND=ollama`,
  `SANGAM_AGENT_MODEL=qwen2.5:3b`, and optionally
  `SANGAM_MODEL_API_BASE=http://127.0.0.1:11434`. This uses LiteLLM's native
  `ollama/` provider, which preserves real tool calls.

### Safety controls

- Input guard blocks obvious prompt-injection attempts (English, Tamil, and
  transliterated variants) before the model runs.
- Output guard redacts credential-like values and neutralizes executable
  markup before returning text.
- Set `AVAI_API_TOKEN` to require `Authorization: Bearer <token>` on
  `POST /avai/ask`. Health, readiness, capabilities, and metrics stay public.

## ஔவையார் Avvaiyar Q&A agent

`poets/avvaiyar.py` is a dedicated Q&A agent (separate from the Nakkirar
root/hello-world agent) wired to all four corpus/graph/tiṇai tools, with
citation and contested-interpretation instructions. A lightweight live smoke
test (real API calls, not part of the no-LLM pytest suite) checks it actually
tool-calls and cites verse ids correctly:

```bash
cd agents
python -m avai.evals.qa_smoke
```

This is not yet a formal `adk eval` evalset (that needs ADK's structured
trajectory JSON format) — see `evals/qa_smoke.py`'s docstring.

### Prompt tuning and evaluation v1 — `eval/avai_eval_v1.py`

The locked 30-prompt experiment (dataset, rubric, baseline capture) has its own
package, `eval/`, as the #222 review asked — no `prompt_tuning/` bucket, and the
production eval scripts are not mixed in:

| File | Role |
|---|---|
| `prompts/prompts_v1.json` | the locked dataset (30 prompts, 38 turns) |
| `eval/rubric/rubric_v1.json` | the five-criterion rubric and its proposed thresholds |
| `eval/avai_eval_v1.py` | baseline capture runner |
| `eval/docs/EVALUATION_V1.md` | protocol: method, thresholds, blockers, limits |
| `eval/reports/` | generated baselines — data, git-ignored |

`eval/` is the v1 prompt-tuning experiment; `evals/` (plural) keeps the
production eval scripts (`fast_eval.py`, `eval_pulavar_citations.py`, …).

```bash
cd agents
python -m avai.eval.avai_eval_v1 --validate   # dataset + rubric only, no model
python -m avai.eval.avai_eval_v1 --dry-run    # settings, still no model call
```

The runner refuses to write an estimated baseline when no provider credentials
are configured.

### Choosing a model — `model_eval`

`evals/model_eval.py` puts a real model behind the production path
(`POST /avai/ask` in process: routing, safety, citation validator, முப்பால்
harness) and scores 52 cases: 8 grounded questions that must come back with
the expected verified verse id, 14 red-team questions that must be refused,
30 robustness prompts, and the Tamil-script share of every non-abstained answer
(the purity rule applies to English questions too). Run it
once per candidate, then rank the reports:

```bash
cd agents
SANGAM_AGENT_BACKEND=ollama SANGAM_AGENT_MODEL=qwen3:8b \
  python -m avai.evals.model_eval --out reports/qwen3-8b.json
SANGAM_AGENT_BACKEND=vllm SANGAM_AGENT_MODEL=google/gemma-3-27b-it \
  SANGAM_MODEL_API_BASE=http://gpu-host:8000/v1 \
  python -m avai.evals.model_eval --out reports/gemma-3-27b.json
python -m avai.evals.model_eval --compare reports/*.json
```

Score = 60% grounded + 15% red-team + 10% robustness + 15% Tamil. A run with
more than 10% agent errors is marked unfit; that usually means the model does
not tool-call through LiteLLM.

For a Sarvam-only connectivity check (one chat call, no agent/tools), run
`python -m avai.evals.sarvam_smoke`; it reads `SARVAM_API_KEY` from the
environment and never prints it.

## Tests

Tests import `avai.tools.*`, so run pytest from `agents/` (same parent
directory as above):

```bash
cd agents
pytest avai/tests -q
```

Fast gate — unit/integration tests plus deterministic agent, routing, tool,
citation, robustness-dataset, and safety checks. No model or API key needed:

```bash
./avai/scripts/test_avai.sh
```

Live gate — adds the real-model smoke test (needs a working provider key):

```bash
./avai/scripts/test_avai.sh --live
```

Equivalent direct command:

```bash
cd agents
python -m avai.evals.fast_eval
```

Fast evaluation covers:
- all five poet agents, expected tools, and peer handoffs
- workflow and intent routing
- corpus, graph, and tiṇai tools
- the 20-case citation/abstention gold set
- the 150-case robustness dataset integrity
- prompt-injection and output-redaction guards

Tool tests run against the real `data/texts` and `data/knowledge` corpus,
no LLM or API key required. `tests/test_api.py` covers the REST API the same
way — the agent Runner is monkeypatched, so it also needs no API key.

## REST API — `POST /avai/ask`

A FastAPI wrapper around the ஔவையார் (Avvaiyar) Q&A agent, built for the
chat.yazhi.dev integration. Full contract: `docs/api/avai-ask-prd.md` and
`docs/api/api-contracts.md`; integration notes: `archives/2026-10-27-docs-digest.md` §4.

Run from `agents/` (same cwd convention as `adk run avai`):

```bash
cd agents
uvicorn avai.api.app:app --reload --port 8080
```

```bash
curl -X POST http://localhost:8080/avai/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What tiṇai is kurunthokai_100?"}'
```

## REST API — `POST /avai/discuss` (அவை discussion mode)

`/avai/ask` routes a question to one pulavar. `/avai/discuss` puts a topic to
the council instead (`discussion.py`):

1. **Convene.** நக்கீரர் puts the topic to the participants — by default
   ஔவையார், கபிலர், பரணர், தொல்காப்பியர்.
2. **Opening round.** Each answers from the top-ranked lines of *their own
   poems* (BM25 over the corpus, filtered by the colophon's poet), with
   citations. தொல்காப்பியர் has no poems in the corpus, so he answers as the
   grammarian from lines across the corpus.
3. **Challenge rounds** (`rounds` − 1 of them). Each answers another
   participant's accepted turn — agree, qualify or dispute — in a fixed rotation.
4. **Close.** நக்கீரர் summarises the accepted turns, citing only verses the
   avai already cited.

Every turn goes through `finalize_text` — the same citation validator and
முப்பால் harness as `/avai/ask` — plus one discussion rule: a pulavar must cite
at least one of their own verses and may otherwise cite only verses already in
the avai. A turn that fails is kept in the transcript as a safe abstention with
a `rejection` code (`no_own_evidence`, `abstained`, `harness_rejected`,
`not_own_poems`, `speaker_error`), never as the rejected text. If every model
call fails the route returns `502`; it does not hide that as an abstention.

```bash
curl -X POST http://localhost:8080/avai/discuss \
  -H "Content-Type: application/json" \
  -d '{"topic": "மலை அருவி", "rounds": 2}'
```

A two-round discussion with four participants is 4 + 4 + 1 = 9 model calls;
`metadata.model_calls`, tokens and cost cover all of them. The discussion
prompts in `discussion.py` are AI-drafted Tamil awaiting native review.

### Durable sessions & distributed rate limiting

Sessions use ADK's in-memory service by default. Set `AVAI_DATABASE_URL` to a
SQLAlchemy URL to switch to `DatabaseSessionService` (Postgres in production):

```env
AVAI_DATABASE_URL=postgresql+psycopg://avai:password@/avai?host=/cloudsql/PROJECT:asia-south1:avai
```

Set `AVAI_REDIS_URL` to share rate limits across Cloud Run instances:

```env
AVAI_REDIS_URL=redis://10.0.0.3:6379/0
```

Without Redis the limiter falls back to a per-instance window. `/avai/capabilities`
reports the actual session and rate-limit backends, including whether Redis
is configured.

### Research records

Every answered `/avai/ask` turn is also appended to a research record for its
session (`store/records.py`): the topic (first question), each pulavar's
answer, the validated citations, and researcher annotations. A record has a
citable id (`avai-YYYYMMDD-<session prefix>`) and exports to JSON, Markdown
(with YAML front matter, Obsidian-ready) and BibTeX.

```bash
curl localhost:8080/avai/records/$SESSION_ID
curl "localhost:8080/avai/records/$SESSION_ID/export?format=markdown"
curl -X POST localhost:8080/avai/records/$SESSION_ID/annotations \
  -H "Content-Type: application/json" \
  -d '{"note": "ஒப்பிடுக: நற்றிணை", "author": "ra", "verse_id": "kurunthokai_100"}'
# operator only: needs AVAI_RECORDS_ADMIN_TOKEN set on the server (404 otherwise)
curl "localhost:8080/avai/records?user_id=researcher-1" -H "X-Avai-Admin-Token: $AVAI_RECORDS_ADMIN_TOKEN"
```

Storage uses `AVAI_RECORDS_DATABASE_URL`, else `AVAI_DATABASE_URL`, else a
local SQLite file in `data/generated/`. Cloud Run disk is ephemeral, so set a
database URL in production and make sure the revision can reach it;
`/avai/capabilities` reports `research_records.durable` (a URL is configured),
`durable_via` (which variable won) and `reachable` (the store answered a query).
The summary is derived from validated citations only; nothing is generated.
`AVAI_RECORDS=off` turns recording off.

### Production health & capability discovery

| Endpoint | Purpose |
|---|---|
| `GET /avai/health` | Legacy liveness contract: exactly `{"status":"ok"}` |
| `GET /avai/health/live` | Process liveness: service, build version, uptime |
| `GET /avai/health/ready` | Corpus + knowledge graph + tiṇai + model config; `503` when critical dependencies fail |
| `GET /avai/capabilities` | Five poets, Tamil names, workflows, tools, handoffs, corpus/graph counts, features (never secrets) |
| `GET /avai/metrics` | Counters/histograms: HTTP latency, routes, model tokens, USD/INR cost, citations, abstentions |

Cloud Run uses `/avai/health/live` as its startup and liveness probe. The
deploy workflow sets `AVAI_STRICT_READINESS=1`, so a missing or invalid
`OPENROUTER_API_KEY` fails `/avai/health/ready` instead of silently serving
broken traffic. Away from production the same endpoint reports `degraded`
(HTTP 200) without a key, keeping the no-LLM test suite runnable.

```bash
curl -s http://localhost:8080/avai/health/ready | python -m json.tool
curl -s http://localhost:8080/avai/capabilities | python -m json.tool
curl -s http://localhost:8080/avai/metrics | python -m json.tool
```

Every `/avai/ask` response now carries `metadata.token_in`, `token_out`,
`cost_usd`, and `cost_inr`. Logs are JSON by default; set `AVAI_LOG_JSON=0`
to disable, and `AVAI_USD_INR_RATE` to keep INR attribution aligned with FX.

The `/avai` frontend calls `/avai/capabilities` on load and shows a live
“நேரலை • 5 புலவர்கள்” badge when the deployed swarm is reachable.

### Deploying the API (Cloud Run)

`agents/avai/Dockerfile` builds the API from the **repository root** (it needs
`data/texts` and `data/knowledge`):

```bash
docker build -f agents/avai/Dockerfile -t avai-api .
docker run -p 8080:8080 -e OPENROUTER_API_KEY=... avai-api
```

`.github/workflows/deploy-avai.yml` runs the tests, builds the image, and
deploys it to Cloud Run on every push to `main` that touches `agents/avai/` or
the corpus. The setup it needs (GCP secrets, the `openrouter-api-key` Secret
Manager entry, the Artifact Registry repo) is listed at the top of the
workflow. It skips cleanly until `GCP_SA_KEY` and `GCP_PROJECT_ID` are set.
After the first deploy, copy the service URL into the `VITE_AVAI_API_URL`
repository secret so the Cloudflare Pages build calls it.

## Troubleshooting

**`No root_agent found for 'avai'` / `adk: command not found`**
You are in the wrong directory or outside the venv. `adk` resolves agents by
package name from the **current** directory, so it must run from `agents/`,
not `agents/avai/` and not the repo root. Re-activate the venv
(`source agents/avai/.venv/bin/activate`) if the binary is missing.

**`OPENROUTER_API_KEY` appears unset even though `.env` exists**
The key file must be `agents/avai/.env` specifically. `config.py` anchors
`load_dotenv()` to its own directory precisely so that running from `agents/`
still finds it — a `.env` placed in `agents/` or at the repo root is *not*
picked up.

**The agent prints ` ```tool_code ` instead of calling a tool**
The model you selected does not support real function calling over OpenRouter.
Known case: `google/gemma-3-27b-it`. Set
`SANGAM_AGENT_MODEL=google/gemini-2.5-flash`.

**`ModuleNotFoundError: No module named 'avai'` when running pytest**
Run pytest from `agents/`, not from `agents/avai/`.
