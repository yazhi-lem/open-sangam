# Docker Compose e2e VM stack (`api` + `dev`)

Status: current
Owner: open-sangam maintainers
Scope: containerised API (`agents/avai/api/app.py`) and the Vite dev console
(`frontend/`, served on port 5173) on one e2e VM via `docker compose`.

`docker-compose.yml` at the repository root defines two services on one bridge
network:

| Service | Image / build | Port (host → container) | Healthcheck |
|---|---|---|---|
| `api` | `agents/avai/Dockerfile` → `open-sangam/api:${IMAGE_TAG}` | `${API_PORT:-8080}` → 8080 | `GET /avai/health/live` from inside the container |
| `dev` | `frontend/Dockerfile` target `dev` → `open-sangam/dev:${IMAGE_TAG}` | `${FRONTEND_PORT:-5173}` → 5173 | `GET /avai/health/live` through the Vite proxy (proves the `dev` → `api` route) |

`dev` is the Vite dev server (the browser console used by `start_open_sangam.sh`
and `docs/avai/local-dev-bridge.md`). It runs with `--host 0.0.0.0`, and its
Vite proxy forwards `/avai/*`, `/docs`, `/redoc` and `/openapi.json` to
`AVAI_API_PROXY_TARGET=http://api:8080`. The browser calls same-origin relative
paths, so no `VITE_AVAI_API_URL` is baked into the `dev` image and CORS is not
in the request path.

## 1. Prerequisites on the e2e VM

- Docker Engine with the Compose plugin (`docker compose version`, v2.24+
  for optional `env_file`; tested on v2.40).
- The repository checkout.
- Optional: a model provider key if e2e tests send live `/avai/ask` questions.
  Without a key the stack still starts, `/avai/health/live` and
  `/avai/capabilities` work, `/avai/health/ready` reports `degraded` (HTTP 200
  with `AVAI_STRICT_READINESS=0`).

## 2. Environment

```bash
cp .env.example .env
# edit .env: set OPENROUTER_API_KEY (or SARVAM_API_KEY / GEMINI_API_KEY and
# matching SANGAM_AGENT_BACKEND), IMAGE_TAG, ports if needed
```

Root `.env.example` documents every compose variable. Provider keys are only
passed to `api` via `env_file` and never enter the image or any `VITE_*`
variable. `agents/avai/.env` and `frontend/.env.local` are not read by compose.

Key variables:

| Variable | Default | Used by | Purpose |
|---|---|---|---|
| `IMAGE_TAG` | `local` | both images | Tag builds with a commit SHA on the VM |
| `API_PORT` | `8080` | host publish | Host port for the API |
| `FRONTEND_PORT` | `5173` | host publish | Host port for the dev console |
| `SANGAM_AGENT_BACKEND` | `openrouter` | api | `openrouter`, `sarvam`, `gemini`, `ollama`, `vllm` |
| `SANGAM_AGENT_MODEL` | `google/gemini-2.5-flash` | api | Model id for the backend |
| `OPENROUTER_API_KEY` / `SARVAM_API_KEY` / `GEMINI_API_KEY` | empty | api | Provider credential matching the backend |
| `SANGAM_MODEL_API_BASE` | backend default | api | Self-hosted endpoint for `ollama` / `vllm` |
| `AVAI_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | api | Comma-separated CORS origins for direct API calls |
| `AVAI_RATE_LIMIT_PER_MINUTE` | `0` | api | `/avai/ask` limit per client per minute; `0` off |
| `AVAI_STRICT_READINESS` | `0` | api | `1` makes missing model key fail `/avai/health/ready` (503) |
| `AVAI_API_TOKEN` | empty | api | Optional bearer token for `POST /avai/ask` |
| `AVAI_VERSION` | `compose-local` | api | Build id reported by health/capabilities |
| `AVAI_DATABASE_URL` | unset | api | Optional SQL session store (Postgres/SQLite) |
| `AVAI_RECORDS_DATABASE_URL` | unset | api | Optional durable records DB; otherwise SQLite in the volume |
| `AVAI_REDIS_URL` | unset | api | Optional shared rate-limit store |

The `api` container runs as non-root uid 10001 (`avai`). The named volume
`avai-generated` is mounted at `/app/data/generated` and holds
`agent_artifacts.jsonl`, `interaction_graph.json` and the fallback
`avai_records.sqlite3`. Both services use `restart: unless-stopped`.

## 3. Run

```bash
export IMAGE_TAG="$(git rev-parse --short HEAD)"
docker compose build
docker compose up -d --wait
docker compose ps
```

`--wait` blocks until both services report healthy. To stream logs:

```bash
docker compose logs -f api dev
```

## 4. Verify the stack

From the VM host:

```bash
# API direct
curl -fsS http://localhost:8080/avai/health/live
curl -fsS http://localhost:8080/avai/health/ready
curl -fsS http://localhost:8080/avai/capabilities

# Dev console through Vite, and its proxy to the API
curl -fsS -o /dev/null -w 'SPA /avai/: %{http_code}\n' http://localhost:5173/avai/
curl -fsS http://localhost:5173/avai/health/live
curl -fsS -o /dev/null -w 'proxy /avai/openapi.json: %{http_code}\n' http://localhost:5173/avai/openapi.json
curl -fsS -o /dev/null -w 'Swagger /docs: %{http_code}\n' http://localhost:5173/docs
```

Open `http://<vm-host>:5173/avai/` in a browser. With a provider key set in
`.env` and the stack restarted (`docker compose up -d`), `/avai/health/ready`
reports `status: ready`, and a live check is:

```bash
curl -fsS -X POST http://localhost:5173/avai/ask \
  -H 'Content-Type: application/json' \
  -d '{"message":"குறுந்தொகை 100 பற்றிச் சொல்"}'
```

Point Playwright / e2e tests at `http://localhost:5173` (or the VM hostname).
If the VM is reached through a hostname rather than localhost/IP, set
`__VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS=<hostname>` for the `dev` service
(Vite's host allowlist) or run tests against the VM IP.

## 5. Stop, rebuild, reset

```bash
docker compose down                 # stop and remove containers/network; keep artifacts volume
docker compose down -v              # also drop the avai-generated volume (SQLite/JSONL artifacts)
docker compose up -d --build        # rebuild after pulling a new commit
```

Rebuild only one service: `docker compose build api` or `docker compose build dev`.
For a truly offline VM, `docker save` the two tagged images on a connected host
and `docker load` them on the VM, then `docker compose up -d --no-build`.

## 6. What this does not cover

- **Production frontend serving**: `dev` is the Vite dev server for e2e. The
  public site is still built by `.github/workflows/deploy-cloudflare-pages.yml`
  and served from Cloudflare Pages; no nginx/production static image is added.
- **ADK web (`adk web`)**: the separate ADK browser dev UI is not started by
  this compose file; the `api` image contains `google-adk` and can run it
  manually for debugging.
- **Managed Postgres / Redis**: optional env vars are supported by the API, but
  compose does not start Postgres or Redis. The default e2e stack uses the
  `avai-generated` volume (ephemeral sessions, durable-on-volume records).
- **Image pinning/digests**: the images follow CI's floating major tags
  (`python:3.12-slim`, `node:24-bookworm-slim`); digest pinning and CI image
  build jobs remain follow-ups.
