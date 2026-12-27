# Local Avai Backend ↔ Frontend Bridge

Status: active
Owner: open-sangam maintainers
Scope: Running the local FastAPI Avai backend (`agents/avai`) together with the Vite React frontend (`frontend/` at `/avai/`), including proxy routing, Agam/Puram `session_focus`, personal vs. strict mode, and Swagger/Postman testing.

## 1. Run Both Services Locally

From the `open-sangam/` repo root, run the backend and frontend in separate terminals (or use `./start_open_sangam.sh`, which now replaces each subshell with the real server process so Ctrl+C stops both):

```bash
# Terminal 1 — FastAPI backend (port 8080)
cd agents
avai/.venv/bin/python -m uvicorn avai.api.app:app --host 127.0.0.1 --port 8080 --reload

# Terminal 2 — Vite frontend (port 5173)
cd frontend
npm run dev -- --port 5173
```

Open:
- **Avai app:** `http://127.0.0.1:5173/avai/`
- **Swagger UI:** `http://127.0.0.1:8080/docs` (also proxied at `http://127.0.0.1:5173/docs`)
- **ReDoc:** `http://127.0.0.1:8080/redoc` (also proxied at `http://127.0.0.1:5173/redoc`)
- **OpenAPI 3.1 JSON:** `http://127.0.0.1:8080/avai/openapi.json`
- **Postman Collection v2.1:** `http://127.0.0.1:8080/avai/postman-collection.json`

## 2. Vite Proxy Map (`frontend/vite.config.js`)

When `VITE_AVAI_API_URL` is unset in local dev, `frontend/src/services/avaiService.js` sends relative requests that Vite proxies to `AVAI_API_PROXY_TARGET` (default `http://127.0.0.1:8080`; docker compose sets `http://api:8080`):

| Frontend path | Proxied to backend | Notes |
|---|---|---|
| `/avai/ask` | `POST :8080/avai/ask` | Default entry: Nakkirar (`pulavar: null`) |
| `/avai/discuss` | `POST :8080/avai/discuss` | Multi-pulavar roundtable |
| `/avai/records*` | `GET/POST :8080/avai/records*` | The only bypassed path: browser `Accept: text/html` stays on the SPA |
| `/avai/health*` | `GET :8080/avai/health*` | `/health`, `/health/live`, `/health/ready` |
| `/avai/capabilities` | `GET :8080/avai/capabilities` | Live mode, poets, handoffs, docs URLs |
| `/avai/dataset/stats` | `GET :8080/avai/dataset/stats` | Artifact & interaction graph stats |
| `/avai/metrics` | `GET :8080/avai/metrics` | In-process telemetry counters |
| `/avai/openapi.json` | `GET :8080/avai/openapi.json` | Reverse-proxy-safe OpenAPI 3.1 spec |
| `/avai/postman-collection.json` | `GET :8080/avai/postman-collection.json` | Downloadable Postman v2.1 collection |
| `/docs`, `/redoc`, `/openapi.json` | `:8080/...` | Direct Swagger / ReDoc / OpenAPI access |

The SPA route `/avai/` and `/avai/ask/:poetId` are **never** proxied to uvicorn.

Every rule except `/avai/records*` is data-only, so opening a JSON or Swagger
URL in a browser tab returns JSON/Swagger rather than the SPA shell, even
though the browser sends `Accept: text/html`. `vite preview` reuses the same
rules — keep it bound to `127.0.0.1` (never `--host`) or `/avai/metrics` and
`/docs` become reachable from the LAN.

## 3. Personal Mode (`agam` / `puram`) vs. Strict Scholar Mode

| Field / Env | Default | Behavior |
|---|---|---|
| `AVAI_STRICT_MODE` (unset) | `scholar` | Regex routing, mandatory citations, blocking scope/mupporul/purity gates |
| `AVAI_STRICT_MODE=0` | `personal` (opt-in) | Nakkirar is entry. Literature questions still need verified citations; in other talk citations are optional and `muppal` is advisory |
| `session_focus` (`AskRequest`) | `"auto"` | `"agam"` (inner life, feelings, wellness) or `"puram"` (work, goals, society, decisions) |
| `strict` (`AskRequest` / `DiscussRequest`) | `null` (follows env) | `true` tightens a personal deployment. `false` never switches off a gate: not a strict deployment (the default), and not a literature question. |

Personal mode is opt-in until #288's review conditions land: a visible non-professional
disclaimer in personal-mode answers, sign-off on the helpline reply in `care.py` (built, unreviewed),
and native-speaker sign-off on the personal-mode Tamil copy. Until then the learned default is
scholar, which is what a reader with no `AVAI_STRICT_MODE` gets.

The frontend `AskView.jsx` forwards the active Agam/Puram switch (`useAvaiMode()`) as `sessionFocus` to `askAvaiAgent()`, which sends `session_focus` in `POST /avai/ask`.

## 4. Quick Smoke Checks

```bash
# Backend capability check (reports mode: "scholar" unless AVAI_STRICT_MODE=0)
curl -s http://127.0.0.1:8080/avai/capabilities | python3 -m json.tool | head -n 25

# Frontend SPA + Vite proxy check
curl -s -o /dev/null -w "SPA /avai/: %{http_code}\n" http://127.0.0.1:5173/avai/
curl -s -o /dev/null -w "Proxy /avai/capabilities: %{http_code}\n" http://127.0.0.1:5173/avai/capabilities
curl -s -o /dev/null -w "Proxy /avai/openapi.json: %{http_code}\n" http://127.0.0.1:5173/avai/openapi.json
curl -s -o /dev/null -w "Proxy /avai/postman-collection.json: %{http_code}\n" http://127.0.0.1:5173/avai/postman-collection.json
```

## 5. Postman / Bruno / Hoppscotch Import

1. Open **Import** in Postman (or Bruno/Hoppscotch).
2. Paste `http://127.0.0.1:8080/avai/postman-collection.json` (or `/avai/openapi.json`).
3. Set `base_url` to `http://127.0.0.1:8080` (or `http://127.0.0.1:5173` through the Vite proxy).
4. Leave `api_token` blank when `AVAI_API_TOKEN` is unset locally. `admin_token` is only for the operator-only `GET /avai/records` list: it is sent as the `X-Avai-Admin-Token` header (not a bearer token), it must equal `AVAI_RECORDS_ADMIN_TOKEN`, and that call also requires a real `user_id` — `user_id=anonymous` is rejected with 400, and unconfigured admin tokens return 404.

## 6. Frontend Unit & Build Checks

```bash
cd frontend
npm test
```

## 7. Notes

- Never put model API keys in `VITE_*` variables; keys stay inside `agents/avai/.env`.
- If `vite.config.js` changes, restart Vite (or wait for its automatic config reload) so new proxy paths take effect.
- If the backend runs on another host/port, set `VITE_AVAI_API_URL` in `frontend/.env.local`.
