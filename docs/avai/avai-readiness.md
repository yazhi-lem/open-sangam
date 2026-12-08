# Avai readiness

Status: current
Owner: open-sangam maintainers
Scope: the சங்க அவை agent council served by `POST /avai/ask` and the ADK path (`adk run` / `adk web`). The reader, library, and corpus pipeline are out of scope.
Verified: 2026-12-08 against `main` after #188, #189, #190 and #192, plus the #156 Track B changes; frontend rows re-checked against the open Track E PR (#191)

Download: [avai-readiness.pdf](avai-readiness.pdf)

Avai is a five-poet, Tamil-first answer system over the Sangam corpus. It is
ready for a supervised beta; it is **not** production-complete. This page is the
single readiness owner; the plans under `docs/avai/` hold the design rationale.

## What is ready now

| Area | State | Evidence |
|---|---|---|
| Council and routing | ✅ | Five poets, hub-and-spoke default, mesh opt-in (`SANGAM_AVAI_TOPOLOGY=mesh`), REST and ADK share `agents/avai/routing.py` |
| REST door | ✅ | `POST /avai/ask` returns citations, claims, abstention, `muppal`, and `pulavar_answer` |
| ADK door | ✅ | `after_model` buffers streaming chunks; `after_agent` is the fallback; rejected answers become `harness_rejected` abstentions |
| Citation contract | ✅ | `PulavarCitationValidator` rejects fabricated, mismatched, and unsupported claims and abstains explicitly |
| Track D harness | ✅ code | அறம், பொருள், இன்பம் gates; `muppal.overall`; both doors enforce |
| Track C data | ✅ code, ⚠️ source | All five tiṇai have `mudhalporul`, `karupporul` (13 categories), and `uripporul`; source is a secondary Tamil page, not yet a Tolkappiyam edition |
| Track B purity | 🔶 partial | `PURE_TAMIL_RULE` states the three தனித்தமிழ் markers, `verify_tamil_purity` flags Grantha letters and curated loans, and the அறம் gate flags rather than rewrites; the curated list still needs native sign-off |
| Corpus | ✅ | 6,167 verses / 39 works; graph: 279 nodes, 1,358 edges |
| Operations | 🔶 partial | Health/readiness/capabilities/metrics, CORS, optional auth, rate limiter, request trace ids |
| Verification | ✅ | 316 tests pass; live `adk run` and `adk web` Dev UI + `/run_sse` smoke; CI green |

## What is not ready

| Gap | Why it blocks completion | Issue |
|---|---|---|
| B4 — curated loan list review | The list in `data/knowledge/loan_terms.json` is seeded and enforced, but every `reviewed_by` is still null; no native speaker has signed an entry | #156 |
| Tamil gate reasons | Gate `reasons` are empty; evidence is machine-readable, but the Track D acceptance asks for user-facing Tamil reasons naming the span/element | #157 |
| C1 source quality | Values now cite Tolkappiyam sutras (exact quote, number, edition) where the text states them, and declare the rest as gaps; the sutras come from one digital transcription with no printed edition named, and no native Tamil review has happened | #155 |
| Frontend de-duplication | #188 (E1) and #189 (E2) merged: the workflow and the poet roster now come from `/avai/capabilities`, and the JS routing table and hardcoded list are gone. #191 (E4) renders `muppal` and is waiting on native review plus a screenshot of a failing answer. `mupporul` is still not rendered | #158 |
| Formal ADK evalset | Only fast deterministic eval and live smoke exist; no structured `adk eval` trajectory set | #157 |
| Silent failure logging | Some Avai failures still lack structured logs | #150 |
| Injected HTML sanitisation | If Avai renders user/model HTML, `dangerouslySetInnerHTML` paths need sanitising | #149 |
| Production defaults | Default backend is OpenRouter (foreign API); sessions are memory-only; rate limiting is off by default; image backend is off; auth is optional | — |
| Child safety / release gate | If the panel is child-facing, the org குழந்தை காப்பு gate applies before exposure | — |

## Track scorecard

| Track | Code | Remaining |
|---|---|---|
| A — orchestration | 4/4 | none |
| B — தனித்தமிழ் | B1–B3 done | B4 loan curation and native review |
| C — முப்பொருள் | C1–C4 code done; sutra-level citations recorded | native review; printed-edition check of the sutra numbers |
| D — முப்பால் | D1–D5 code done | Tamil reasons and acceptance eval |
| E — frontend | E1–E3 merged; E4 in review | native review of the fallback Tamil and the E4 verdict copy, `mupporul` UI |

**Readiness**: engineering demo/beta **yes**; production/sovereign/child-safe
**no**.

## What must happen to call Avai complete

1. **Data review (2–3 d + review).** Map each `mudhalporul`/`uripporul` value to a Tolkappiyam sutra, attach the exact line, and get a native Tamil reviewer sign-off. Update #155.
2. **Tamil output (2–3 d + review).** Every entry of `data/knowledge/loan_terms.json`
   still has `reviewed_by: null`: a native Tamil speaker must confirm each
   replacement, and any entry that fails review comes out of the list. Then confirm
   zero Grantha letters in shipped answers. Update #156.
3. **Harness acceptance (1–2 d).** Fill user-facing Tamil `reasons` for each gate, then run the gold set and red-team set until `harness.overall` is true/false as expected. Update #157.
4. **Formal evals (1–2 d).** Add a structured `adk eval` evalset for routing, citations, abstention, purity, and `mupporul`.
5. **Frontend (1.5 d + review).** Drop the duplicate JS router, read `/avai/capabilities`, and render `muppal` + `mupporul`. Update #158.
6. **Ops hardening (1–2 d).** Structured logging (#150), HTML sanitisation if needed (#149), durable session backend, rate limiting, and auth for the deployed environment.
7. **Sovereign default (3–5 d).** Evaluate a self-hosted model against the gold set and either make it the production default or publish a dated owner waiver. The current OpenRouter default does not satisfy the sovereign default.
8. **Release gate (1 d).** Child-safety review if the panel is child-facing, approved runbook, rollback, and a final live `adk run` + `adk web` smoke.

Estimated remaining: **~10–15 engineering days plus 2–3 review days**, excluding
model hosting and procurement.

## Verification commands

```bash
cd agents
python -m pytest avai/tests -q
./avai/scripts/test_avai.sh
python -m avai.evals.qa_smoke        # live, needs a provider key
```

Source of truth for the design: `docs/avai/avai-orchestration-and-output-plan.md`.
Track C data provenance: `data/knowledge/conventions.json` (curated `sources`
objects); corpus attestations stay in the generated `tinai_context.json`.
