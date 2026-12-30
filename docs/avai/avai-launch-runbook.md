# Avai launch runbook

**State on 2026-12-26:** `/avai` is public on sangam.yazhi.dev (#326, owner's
order of 25 December, with the Tamil review still unsigned), but the Pulavar
backend has never been deployed, so every question gets the offline notice.
Every "Deploy Avai API to Cloud Run" run so far skipped its deploy steps because
the GCP secrets are not set. The owner chose the India VM (§4B) on 26 December.

The two possible homes:

| | India VM (§4B) | Cloud Run, Mumbai (§4A) |
|---|---|---|
| Needs | A VM, DNS for `avai-api.yazhi.dev`, a model key | GCP project, service account key, a model key |
| Records | Postgres on the VM, set up by the release | Ephemeral until a Postgres URL is supplied (#216) |
| Deploys | `deploy/avai-vm/release.sh` run on the VM | Every push to `main` |

This is the operational checklist for shipping the Sangam Avai agent swarm to
production and running the public demo. It complements
`archives/2026-10-27-docs-digest.md` §4 (agent plan, archived) and
`agents/avai/README.md` (local development).

## 1. What “launched” means

- **Backend:** `avai-api`, on the VM or Cloud Run, serves `POST /avai/ask`,
  `GET /avai/health/live`, `GET /avai/health/ready`, and
  `GET /avai/capabilities`.
- **Frontend:** `sangam.yazhi.dev/avai` is visible in production and calls the
  deployed API through `VITE_AVAI_API_URL`.
- **Health:** readiness is strict — corpus, knowledge graph, tiṇai context,
  and the model key must all pass before the deploy succeeds.
- **Capability:** the capability endpoint reports all five poets, peer-mesh
  handoffs, workflows, tools, and live corpus/graph counts.

## 2. One-time repository setup (Cloud Run)

For the VM, only `VITE_AVAI_API_URL` = `https://avai-api.yazhi.dev` is needed here.

| Setting | Value |
|---|---|
| Secret `GCP_SA_KEY` | Service account JSON with `run.admin`, `artifactregistry.writer`, `iam.serviceAccountUser`, `secretmanager.secretAccessor` |
| Secret `GCP_PROJECT_ID` | Google Cloud project id |
| Secret Manager | `openrouter-api-key` = production OpenRouter key |
| Secret `VITE_AVAI_API_URL` | Cloud Run service URL printed by the deploy workflow |
| Artifact Registry | Docker repo `avai` in `asia-south1` (or `vars.AVAI_REGION`) |
| Variable `AVAI_ALLOWED_ORIGINS` | `https://sangam.yazhi.dev,https://yazhi.dev,https://chat.yazhi.dev` |
| Variable `AVAI_RATE_LIMIT_PER_MINUTE` | `12` (demo-safe default) |
| Secret Manager `avai-records-database-url` | Postgres URL for Avai research records (#216). Reachable from the revision; otherwise records stay ephemeral |
| Variable `AVAI_RECORDS_SECRET` | Secret Manager secret name to pass as `AVAI_RECORDS_DATABASE_URL` via `--set-secrets`. Unset = ephemeral records, announced in the deploy summary |

**Migrating an existing durable deploy (#216).** The records URL used to come
from the repository secret `AVAI_RECORDS_DATABASE_URL`. Put the same URL in
Secret Manager as `avai-records-database-url`, set the variable
`AVAI_RECORDS_SECRET=avai-records-database-url`, then delete the old repository
secret. The deploy fails when the old repository secret is still set and
`AVAI_RECORDS_SECRET` is empty, instead of quietly falling back to ephemeral
records.

The page and the backend switch on separately: `VITE_ENABLE_AVAI` shows the
page, and `VITE_AVAI_API_URL` connects it to the backend.

## 3. Preflight (T-7 days)

```bash
cd agents        # from the repository root
pytest avai/tests -q                 # must be all green
cd ../frontend && npm ci && npm run build
```

Check the live model path once with a real key:

```bash
cd ../agents
python -m avai.evals.qa_smoke        # real OpenRouter tool-calling smoke
```

Run the API locally and verify all four contracts:

```bash
cd agents
uvicorn avai.api.app:app --port 8080
curl -s localhost:8080/avai/health
curl -s localhost:8080/avai/health/live | python -m json.tool
curl -s localhost:8080/avai/health/ready | python -m json.tool
curl -s localhost:8080/avai/capabilities | python -m json.tool
```

## 4A. Deploy to Cloud Run (not the chosen route)

The owner chose the VM. Do not start this workflow by hand: without the GCP
secrets it fails on purpose. Kept for reference until the workflow is removed.

1. Confirm `main` contains the health/capability work and the corpus changes.
2. Push to `main` (or run **Actions → Deploy Avai API to Cloud Run →
   Run workflow**).
3. The workflow runs tests → builds image → deploys with startup/liveness
   probes → smoke-tests health, strict readiness, and capabilities.
4. Copy the printed service URL into the `VITE_AVAI_API_URL` repository secret.
5. Re-run **Deploy Cloudflare Pages** so the frontend picks up the URL.
6. Open `https://sangam.yazhi.dev/avai` and confirm the live badge reads
   “நேரலை • 5 புலவர்கள்”.

## 4B. Deploy to the India VM

Needs Docker with Compose, ports 80 and 443 open, `curl` (the release's last
check calls the public address through Caddy), and a DNS A record for
`avai-api.yazhi.dev` pointing at the VM (in Cloudflare: DNS only, not proxied).

```bash
git clone https://github.com/yazhi-lem/open-sangam.git /opt/avai/src
cd /opt/avai/src
install -m 600 deploy/avai-vm/env.example /opt/avai/.env.production
# fill AVAI_DB_PASSWORD (openssl rand -hex 24) and SARVAM_API_KEY, then:
# STOP: the two helpline sign-offs below must be recorded first.
sudo deploy/avai-vm/release.sh --standalone   # its own Caddy, when the VM runs only Avai
sudo deploy/avai-vm/release.sh                # when yazhi-api's shared Caddy owns 80/443
```

**Before the first release.** The helpline reply (#299, `agents/avai/care.py`) is
active from the moment the API runs, in strict mode too. It tells a person in
distress whom to call, so two people must read it first. Record each name and
date in the PR that reviews it, and link that PR here:

- [ ] A named native Tamil reader: `CARE_MESSAGE_TA` and the phrases that trigger it.
- [ ] A named person with crisis-support experience: the message and the numbers.

The VM and the DNS record can be made before that.

The script builds the checked-out commit, starts it with Postgres, and requires
strict readiness, five pulavars, and records that answer from Postgres. If a
check fails it puts the last good release back. Last, it calls the public address
through Caddy, and fails if that does not answer. To update: `git pull`, then run
it again. To go back: add `--rollback`.

Run the 100-answer citation gate ([`citation-gate.md`](citation-gate.md)) against
this backend before connecting the public page to it. Then set the
`VITE_AVAI_API_URL` repository secret to `https://avai-api.yazhi.dev` and follow steps 5–6 of §4A.

Leave `AVAI_API_TOKEN` unset: the website sends no token, so setting it refuses
every visitor's question. A record is readable by whoever holds its session id.

Back up the records daily, and copy the file off the VM:

```bash
docker exec open-sangam-avai-postgres-1 pg_dump -U avai avai | gzip > avai-$(date +%F).sql.gz
```

## 5. Demo-day checks (T-0)

- [ ] `/avai/health/ready` returns `status=ready` (not `degraded`).
- [ ] `/avai/capabilities` lists `nakkirar, avvaiyar, kapilar, tholkappiyar,
      paranar` and `swarm.enabled=true`.
- [ ] Ask one live question in each workflow: Q&A, search, scenario, imagery.
- [ ] Citation chip links to a real verse in `/book`.
- [ ] Rate limit returns a friendly `429` after the configured burst.
- [ ] The model is Sarvam or self-hosted, not OpenRouter or Gemini.
- [ ] Rotate the model key if it was ever pasted into a public channel.

## 6. Rollback

On the VM: `sudo deploy/avai-vm/release.sh --rollback` (with `--standalone` if you
released that way). Cloud Run keeps revisions. If the new revision is unhealthy:

```bash
gcloud run services update-traffic avai-api \
  --region asia-south1 \
  --to-revisions <PREVIOUS_REVISION>=100
```

If only the frontend is bad, redeploy the previous Cloudflare Pages build or
set `VITE_ENABLE_AVAI=false` and rebuild to hide the route while the backend
is fixed.
