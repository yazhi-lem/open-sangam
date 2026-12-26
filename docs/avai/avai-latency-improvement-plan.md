# Avai Latency Improvement Plan

Status: draft
Expires: 2026-12-14
Owner: open-sangam maintainers
Scope: Cut cold-start and per-turn latency for `adk web` / `agents/avai` without changing answer quality.
Verified: 2026-11-30 against `4d29d65b` (`agents/avai/`, `data/texts/`)

This is a provisional plan. It must be promoted to a green status page or archived
by 2026-12-14. Decision needed: approve P0 and P1 only, or the full set.

## 1. Problem

Reported: "latency is too long" on the Avai dev UI. Measured on this machine
(Windows 11, Git Bash, warm server unless stated):

| Path | Latency |
|---|---|
| Cold start — first ever import | **2m44s** |
| Cold start — warm `.pyc` | 22s |
| `import google.adk` alone | 13.4s |
| "hi" over HTTP, non-streaming | 2.26s |
| "hi" time-to-first-token (streaming) | 1.7s |
| Real Sangam question | 4.2s |
| Raw model "hi" (`deepseek-v4.1-flash`) | 1.0–1.4s |

The agent module loads **once per server start** (`grep -c "Found root_agent"`
= 1 in the dev log), so there is no per-request reload. The 2m44s figure is the
real complaint; per-turn 2–4s is a separate, smaller issue.

## 2. Root causes

**R1 — Eager corpus load at import (dominant).** `agents/avai/tools/corpus.py`
runs `_VERSE_INDEX = _load_index()` at module level, reading **5912 JSON files**
(179 MB under `data/texts/`) before the agent can start. `import
avai.tools.corpus` alone measures **11.57s** warm. On a cold Windows filesystem
with Defender scanning each file, this is what turns 22s into 2m44s.

**R2 — Reasoning model on every turn.** `deepseek/deepseek-v4.1-flash-1017` is a
reasoning model: a "hi" request reports `completion_tokens=20,
reasoning_tokens=20`. It burns thinking tokens before every reply, setting a
~1.0–1.4s floor. `reasoning: {"enabled": false}` measures **0.96s** with
`reasoning_tokens=0` through the same LiteLLM path.

**R3 — Large prompt per turn.** "hi" costs **3634 prompt tokens**: nakkirar's
instruction is 3386 chars (~1128 tokens), plus 7 tool schemas and 4 mesh
`AgentTool` schemas. Dropping the mesh tools only removes 446 tokens (3188
remaining), so instructions and tool schemas — not the mesh — are the weight.

## 3. Fixes, ranked

### P0 — Make the corpus index lazy (do this first)

Replace the module-level `_VERSE_INDEX` with a lazy accessor so 5912 files are
read on first tool call, not at import. `citation_validator.py`, `health.py`,
and `grounding.py` import `_VERSE_INDEX` directly, so expose a function or a
lazy proxy and update those three call sites.

Lazy loading alone only moves the cost: the first message that calls a tool
would pay the 11s instead of startup. Pair it with a background warm-up thread
started after the server binds, so startup and health checks are fast and the
first real query does not pay the load either.

- Expected: warm import 22s → ~10s; cold start 2m44s → ~40s (residual is
  ADK's own `litellm`/`vertexai` module import and Defender scanning its
  `.py` files, which lazy loading does not remove).
- Risk: low. Behavior identical; only the load timing changes.
- Effort: small. Files: `tools/corpus.py`, `citation_validator.py`,
  `health.py`, `grounding.py`.

### P1 — Disable reasoning behind an env flag

Add `SANGAM_DISABLE_REASONING=1` handling in `config.py`: when set and the
backend is `sarvam`, send `reasoning_effort="low"` on the native Sarvam call
(`SarvamLlm`, `sarvam_llm.py`). Default off, so no behavior change until
someone opts in.

- Expected: ~0.4s/turn saved on short prompts; more on long prompts where
  thinking is proportional to input.
- Risk: medium — reasoning helps Tamil accuracy and evidence selection. Ship
  with an A/B check on the existing eval set, not on vibes.
- Effort: tiny.

### P1 — Stop paying the cold start repeatedly (ops)


Keep the dev server running between sessions. For cold starts that do happen,
add a Windows Defender exclusion for
`agents/avai/.venv` and `data/texts` — Defender scanning 5912 JSON files is
the difference between 22s and 2m44s. Record the exclusion in the runbook.

### P2 — Trim instructions (needs native review)

nakkirar's instruction is ~1128 tokens. A 700-token target would save ~0.4s
per turn and improve consistency. This is a behavior spec: cut only after a
native-speaker review and an eval-set comparison. Do not do this without both.

### P3 — Reduce the mesh (not worth it yet)

Collapsing 4 peer `AgentTool`s to 2 saves ~220 tokens (~0.2s) and costs
handoff capability. The mesh is not the bottleneck; skip until P0–P2 land.

## 4. Verification

Run each before and after; record numbers in the PR.

```bash
## R1: import cost
cd agents && ./avai/.venv/Scripts/python.exe -c \
  "import time;t=time.perf_counter();import avai.tools.corpus;print(round(time.perf_counter()-t,2))"

## R2: reasoning tokens + model floor
## (curl the model with and without reasoning:{"enabled":false})

## Per-turn: TTFT and total over HTTP
curl -s -N -X POST http://127.0.0.1:8000/run_sse -H "Content-Type: application/json" \
  -d '{"app_name":"avai","user_id":"u1","session_id":"<sid>","new_message":{"role":"user","parts":[{"text":"hi"}]},"streaming":true}'
```

Targets: warm import ≤ 12s; cold start ≤ 45s; "hi" TTFT ≤ 1.2s; real question
≤ 3s; eval-set pass rate unchanged.

## 5. Out of scope

- Model switch to a non-reasoning model (`qwen3-30b-a3b` measures 0.87s) —
  Tamil quality is unverified; needs an eval first.
- Streaming/UI changes in `frontend/`.
- Production Cloud Run cold starts — this plan covers the dev `adk web` path.
