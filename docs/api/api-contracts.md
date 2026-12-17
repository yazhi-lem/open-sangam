# API Contracts

No public Cloud Functions are served: the `/translate` and `/analyze-word`
endpoints were removed. The Avai agent answers from its own service.
In development use the emulator: `http://127.0.0.1:5001`.

The `/avai/ask` endpoint (below) is served separately, by the Python agent
service in `agents/avai/api/`, not by Firebase Functions — see
`docs/api/avai-ask-prd.md` for why and `agents/avai/README.md` for how to
run it. It reuses this file's error-shape convention (`{"message": "..."}`)
so callers can share error-handling code across both APIs.

---

## POST `/avai/ask`

Ask the Avai agent swarm a question. All five poet workflows are wired:
`qa` → Avvaiyar, `search`/`reimagine` → Kapilar, `scenario` → Tholkappiyar,
`imagery` → Paranar, `general` → Nakkirar (convener). Omitting `workflow` and
`pulavar` lets the server classify intent. Full design:
`docs/api/avai-ask-prd.md`. Served by `agents/avai/api/app.py`, not Firebase
Functions.

### Request

```json
{
  "message": "string — required, 1-2000 chars",
  "workflow": "qa | search | reimagine | scenario | imagery — optional, default 'qa'",
  "session_id": "string — optional, omit to start a new conversation",
  "user_id": "string — optional, defaults to 'anonymous'",
  "context": {
    "tinai": "string — optional filter hint, e.g. 'kurinji'",
    "poem": "string — optional filter hint, e.g. 'kurunthokai'",
    "limit": "integer — optional, 1-50, default 10"
  }
}
```

### Response `200`

```json
{
  "session_id": "string — echo back to continue this conversation",
  "workflow": "qa",
  "poet": "avvaiyar",
  "response_text": "string — the agent's answer",
  "citations": [
    {
      "verse_id": "string, e.g. purananooru_001",
      "poem": "string",
      "tinai": "string",
      "poet": "string"
    }
  ],
  "is_abstained": false,
  "abstention_reason": "none",
  "evidence_status": "verified",
  "muppal": {
    "overall": true,
    "failed_gates": [],
    "gates": {
      "aram": {"gate": "aram", "passed": true, "score": 1.0, "reasons": [], "evidence": {}},
      "porul": {"gate": "porul", "passed": true, "score": 1.0, "reasons": [], "evidence": {}},
      "inbam": {"gate": "inbam", "passed": true, "score": 1.0, "reasons": [], "evidence": {}}
    }
  },
  "metadata": {
    "model": "string, e.g. openrouter:google/gemini-2.5-flash",
    "elapsed_ms": "integer",
    "timestamp": "ISO-8601",
    "token_in": "integer",
    "token_out": "integer",
    "cost_usd": "number",
    "cost_inr": "number"
  }
}
```

The Track D முப்பால் harness runs on every answer. If a gate rejects the
answer, the response is not returned as a successful answer: `response_text`
becomes the reviewed Tamil abstention, `is_abstained` is `true`,
`abstention_reason` is `harness_rejected`, and `citations` is empty. The
`muppal` verdict still names the failed gate(s). The ADK door enforces the same
contract through its `after_model` / `after_agent` callbacks.

### Error `400`

```json
{ "message": "`message` invalid: Field required" }
```

### Error `501`

```json
{ "message": "Poem reimagining is Kapilar's workflow (M2), not yet wired." }
```

### Error `502`

```json
{ "message": "Agent execution failed" }
```

### Health & capability endpoints

```
GET /avai/health          → {"status":"ok"}                 (legacy liveness)
GET /avai/health/live     → status, service, version, uptime
GET /avai/health/ready    → dependency checks; 503 when not answerable
GET /avai/capabilities    → poets, workflows, tools, corpus/graph, features
GET /avai/metrics         → counters/histograms (latency, tokens, USD/INR cost)
```

`/avai/health/ready` returns `200` with `status: "ready"` or `"degraded"`,
and `503` with `status: "not_ready"` when the corpus, knowledge graph, or
tiṇai data cannot load. Deployments also set `AVAI_STRICT_READINESS=1`, which
makes a missing model API key a hard readiness failure. `/avai/capabilities`
is safe to cache briefly and never includes secrets.

## Research records

One record per `session_id`, written after each answered `/avai/ask` turn
(`agents/avai/store/records.py`). The same optional bearer token as
`/avai/ask` applies. The session id is the record's capability: anyone holding
it can read, export and annotate that record.

**Storage and durability.** The store is SQLAlchemy Core over
`AVAI_RECORDS_DATABASE_URL`, falling back to the ADK session database
(`AVAI_DATABASE_URL` / `DATABASE_URL`) and then to
`data/generated/avai_records.sqlite3`. A configured URL is the only
configuration that survives a Cloud Run revision: the local SQLite file is on
the container's temporary disk, so a reader loses their saved answers when the
revision ends — a redeploy or a scale-to-zero, and, because up to three
instances each keep their own file, a later turn landing on another instance.

A URL is necessary but not sufficient: the revision must also be able to reach
the database. This deploy passes no `--add-cloudsql-instances` and no
`--vpc-connector`, so a Cloud SQL instance needs one of those added, plus the
matching socket or private address in the URL. `/avai/capabilities` →
`research_records` reports `driver`, `durable`, `durable_via` (the variable that
won, `null` for the local file), `reachable` (a live `SELECT 1` against the
store) and a `detail` string while records are enabled — only `enabled: false`
and `durable: false` when they are switched off. `deploy-avai.yml` fails its
smoke test when the revision reports a different durability than the deploy
declared, when the winning variable is not `AVAI_RECORDS_DATABASE_URL`, or when
the store is unreachable. What survives is still up to the database: retention
and backup belong to whatever backs the URL, and **no database is provisioned
today**, so a deployed service is non-durable (open-sangam #216).

Listing is operator-only, because `user_id` is caller-supplied and a public list
would let anyone read another user's questions by naming their id. The list
route needs `AVAI_RECORDS_ADMIN_TOKEN` sent as `X-Avai-Admin-Token` (its own
header, since `Authorization` carries `AVAI_API_TOKEN`). With the variable
unset the route answers `404`; a missing or wrong token gets `403`. The `/avai`
app never calls it. `anonymous` is never listable.

```
GET  /avai/records?user_id=…&limit=50      → {"records": [header…]}   operator token; 404 unset, 403 wrong, 400 anonymous
GET  /avai/records/{session_id}            → record                   404 if none
GET  /avai/records/{session_id}/export?format=json|markdown|bibtex
POST /avai/records/{session_id}/annotations → 201 annotation           400 invalid, 404 if none
```

Record:

```json
{
  "record_id": "avai-20261206-3f2a9c1b",
  "session_id": "uuid",
  "user_id": "string",
  "topic": "first question of the session",
  "created_at": "ISO-8601", "updated_at": "ISO-8601",
  "url": "https://sangam.yazhi.dev/avai/records/{session_id}",
  "cite_as": "Open Sangam · Yazhi. (2026). சங்க அவை research record …",
  "summary": {
    "turn_count": 2, "answered_turns": 2, "abstained_turns": 0,
    "pulavars": ["kapilar", "paranar"], "cited_verse_count": 1,
    "works": [{"poem": "kurunthokai", "count": 1}],
    "tinai": [{"tinai": "kurinji", "count": 1}]
  },
  "turns": [{"seq": 1, "question": "…", "pulavar": "kapilar", "workflow": "search",
             "answer": "…", "is_abstained": false, "evidence_status": "verified",
             "citations": [], "model": "…", "created_at": "…"}],
  "cited_verses": [{"verse_id": "kurunthokai_100", "poem": "kurunthokai",
                    "tinai": "kurinji", "poet": "…", "quote": "…", "turns": [1]}],
  "annotations": [{"id": 1, "turn": null, "verse_id": "kurunthokai_100",
                   "author": "ra", "note": "…", "created_at": "…"}]
}
```

Annotation request: `{"note": "1–4000 chars", "author": "optional", "turn":
"optional 1-based turn", "verse_id": "optional, must be cited in the record"}`.

---

## Firestore Collections

### `poems/{poemId}/verses/{verseId}`

See `data/schema/verse_schema.json` for the full document shape.

### `contributions/{contributionId}`

```json
{
  "verseId": "string",
  "poemId": "string",
  "field": "urai | english",
  "proposedText": "string",
  "authorId": "string",
  "authorName": "string",
  "createdAt": "timestamp",
  "status": "pending | approved | rejected"
}
```
