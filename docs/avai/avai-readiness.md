# Avai readiness

Status: current
Owner: open-sangam maintainers
Scope: the சங்க அவை agent council served by `POST /avai/ask` and the ADK path (`adk run` / `adk web`). The reader, library, and corpus pipeline are out of scope.
Verified: 2026-12-01 against `main@c4928af2`; frontend rows re-checked 2026-12-08 against the open Track E PRs (#188, #189, #190, #191)

Download: [avai-readiness.pdf](avai-readiness.pdf)

Avai is a five-poet, Tamil-first answer system over the Sangam corpus. It is
ready for a supervised beta; it is **not** production-complete. This page is the
single readiness owner; the plans under `docs/avai/` hold the design rationale.

## What is ready now

| Area | State | Evidence |
|---|---|---|
| Council and routing | ✅ | Five poets, hub-and-spoke default, mesh opt-in (`SANGAM_AVAI_TOPOLOGY=mesh`), REST and ADK share `agents/avai/routing.py` |
| REST door | ✅ | `POST /avai/ask` returns citations, claims, abstention, `muppal`, and `pulavar_answer` |
| Discussion mode | 🔶 code | `POST /avai/discuss`: நக்கீரர் convenes, pulavars answer from their own poems over 1–3 rounds, cited summary; every turn validated and gated; prompts await native review; REST only (no ADK door yet) |
| ADK door | ✅ | `after_model` buffers streaming chunks; `after_agent` is the fallback; rejected answers become `harness_rejected` abstentions |
| Citation contract | ✅ | `PulavarCitationValidator` rejects fabricated, mismatched, and unsupported claims and abstains explicitly |
| Track D harness | ✅ code | அறம், பொருள், இன்பம் gates; `muppal.overall`; both doors enforce; each failed check carries a Tamil reason naming the word or missing element (draft wording) |
| Track C data | ✅ code, ⚠️ source | All five tiṇai have `mudhalporul`, `karupporul` (13 categories), and `uripporul`; values cite Tolkappiyam sutras where the text states them (#192) |
| Track B purity | ✅ code, ⚠️ review | Instruction states the three markers with examples from the gate's own lexicon; 63 curated loans (stem + inflection ending only, so names built on a stem pass) and 6 allowed terms in `data/knowledge/tani_tamil_lexicon.json`; verified verse quotes are shielded. No entry is native-reviewed yet |
| Corpus | ✅ | 6,167 verses / 39 works; graph: 279 nodes, 1,358 edges |
| Operations | 🔶 partial | Health/readiness/capabilities/metrics, CORS, optional auth, rate limiter, request trace ids |
| Verification | ✅ | 442 tests pass; live `adk run` and `adk web` Dev UI + `/run_sse` smoke; CI green |

## What is not ready

| Gap | Why it blocks completion | Issue |
|---|---|---|
| B1/B4 — native sign-off | Instruction and loan list are in place; no entry in the lexicon is native-reviewed, and the rule wording is an AI draft | #156 |
| Tamil gate reasons — review | Reasons are filled and tested (`avai/reasons_ta.py`); the wording needs native review | #157 |
| C1 source quality | Values now cite Tolkappiyam sutras (exact quote, number, edition) where the text states them, and declare the rest as gaps; the sutras come from one digital transcription with no printed edition named, and no native Tamil review has happened | #155 |
| Frontend de-duplication | #188 (E1) and #189 (E2) merged: the workflow and the poet roster now come from `/avai/capabilities`, and the JS routing table and hardcoded list are gone. Still open: #190 (E3), native review of the fallback Tamil; and #191 (E4), a draft that renders `muppal`. `mupporul` is still not rendered | #158 |
| Formal ADK evalset — live run | `avai/evals/avai_v1.evalset.json` (13 cases: routing, citation, abstention, purity, mupporul) and `test_config.json` exist and are checked offline; no live `adk eval` run yet (needs provider and judge keys) | #157 |
| Silent failure logging | Some Avai failures still lack structured logs | #150 |
| Injected HTML sanitisation | If Avai renders user/model HTML, `dangerouslySetInnerHTML` paths need sanitising | #149 |
| Production defaults | Default backend is OpenRouter (foreign API); sessions are memory-only; rate limiting is off by default; image backend is off; auth is optional | — |
| Child safety / release gate | If the panel is child-facing, the org குழந்தை காப்பு gate applies before exposure | — |

## Track scorecard

| Track | Code | Remaining |
|---|---|---|
| A — orchestration | 4/4 | none |
| B — தனித்தமிழ் | B1–B4 code done; B3 = reject and name | native review |
| C — முப்பொருள் | C1–C4 code done; sutra-level citations recorded | native review; printed-edition check of the sutra numbers |
| D — முப்பால் | D1–D5 code done; Tamil reasons; acceptance set (5 gold, 7 red-team) in `fast_eval` | live `adk eval` run, native review of reasons |
| E — frontend | E1, E2 in review; E3 awaiting native review; E4 draft | merge the stack, native review of the fallback Tamil, `mupporul` UI |

**Readiness**: engineering demo/beta **yes**; production/sovereign/child-safe
**no**.

## Answer mode: decided by the question

Strict gating is the default for every question. A deployment opts in to personal
mode with `AVAI_STRICT_MODE=0`, and should not until the personal-mode copy and
the helpline reply are signed off and a "not a counsellor" notice exists. In that
mode `scope.is_literature_question()` picks the rule for each turn, on REST and ADK:

- **Literature** (names a work, poet, verse id, tiṇai or literary term, or follows
  up on such a turn): the strict gates below apply. An answer that cannot be
  verified is declined. `strict: false` does not switch this off.
- **Personal** (anything else): citations are optional and the முப்பால் harness
  only advises. An uncited reply is labelled `conversational`.
- **Distress** (`care.needs_care()`, active in both modes): a fixed reply with helplines 14416 and 112.
  No model is called and nothing is recorded. REST only; it matches phrases, so
  indirect wording is missed, and the native Android app does not have it yet.

## Scope: what decides whether a question is answered

A question outside the corpus is refused as `out_of_scope`; it is not answered
with a verse that happens to cite successfully. Two mechanisms, in this order
(`agents/avai/scope.py`, #248):

1. **Keyword pre-filter.** A short list of named modern topics (`bitcoin`,
   `பங்குச் சந்தை`, `விண்வெளி ஓடம்`, …). Cheap, and it refuses a modern topic even
   when the same question also names a work.
2. **Shape rule.** If the question names **no** corpus entity — no work, poet,
   tiṇai, theme label, verse id or literary term, in Tamil or in the romanised
   id — it is out of scope. The vocabulary is read from the data
   (`data/texts/*/datapackage.json` titles, `data/knowledge/graph.json` poets,
   entities and works, `data/knowledge/tinai_context.json`), not written by hand;
   `GENERAL_TERMS` and `LITERARY_TERMS` in that module are the only
   hand-maintained lists, for questions phrased in literary vocabulary without
   naming a work ("சங்க இலக்கியத்தில் அறம்", "அகப்பொருள்", "வெண்பா"). The second
   is the Tamil literary vocabulary — the பா, பொருள் and tiṇai words,
   Tolkappiyam's அணியியல் figures and the eight புறத்திணை names — where a hand
   list is defensible because the vocabulary is historical. It is **not the whole
   of Tolkappiyam**: the authoritative mapping of every value to a sutra is
   #155's, and when that lands the terms should be read from it. A question
   phrased in a term the list still lacks is refused with the out-of-scope
   message, which is the wrong reason — that is the cost of an incomplete list,
   and it is why the list is named in [`native-review.md`](native-review.md).

So a new out-of-scope topic is **not** fixed by appending a word: it is already
covered if it names nothing from the corpus, which is the common case. Add a
keyword only for a topic that would otherwise look in scope — a question about
AI that happens to contain a corpus word.

Six limits worth knowing before trusting the rule:

- **Names are matched through case suffixes** (`குறுந்தொகை` → `குறுந்தொகையில்`),
  so a work or poet name carries the question into scope wherever it appears.
- **The hand lists are matched with a right boundary**, so `தமிழ்` no longer makes
  `தமிழ்நாட்டில்` or `தமிழ் சினிமா` look in scope, and `பொருள்` no longer
  matches `பொருளாதாரம்`. The boundary accepts the case ending the term takes
  (`பொருளை`, `பாடலை`, `அறத்தை`) and a bare suffix after a consonant-final stem;
  bare `தமிழ்` is not in the list at all, because as a standalone word it made any
  current-affairs question look in scope, and the English `tamil` was removed for
  the same reason.
- **Length is not a signal.** Nothing is exempt for being short: `AI?` and `டிவி?`
  are judged, and a fragment stays in scope by naming something (`முல்லை?`,
  `கபிலர்?`) rather than by its size.
- **A courtesy is not a subject.** A question that opens with a greeting or an
  acknowledgement is judged on the rest of it — `நன்றி! எனக்கு ஒரு வங்கிக் கடன்
  வேண்டும்` asks about a bank loan — while a bare greeting stays in scope,
  because refusing `வணக்கம்` would be noise.
- **An English question is judged by names and ids**, not by the graph's English
  labels: those are bare common nouns (`காதல் · love`, `வண்டு · beetle / bee`),
  and treating them as terms answered any English question containing "friend",
  "day" or "honey" with a Sangam citation. So `Tell me about bees` is refused
  while `What tiṇai is kurunthokai_100?` is not. Tamil questions are matched
  against the Tamil half, which is the richer vocabulary.
- **A follow-up is judged as part of its conversation.** A continuation names
  nothing of its own ("அதை விளக்கு", "ஏன்?", "explain more"), so the doors pass
  `conversation_in_scope` — an explicit `context.poem`/`context.tinai` hint, or an
  earlier in-scope turn in the same session — and the shape rule steps aside for
  a message that reads as a follow-up: two words or fewer, or an opener-led one
  of at most four. A topic switch is still judged (`crypto wallet எப்படி?` after
  a question about குறுந்தொகை is refused), and the keyword pre-filter never
  steps aside.

One literary row stays refused on purpose: bare `துறை`, because it is also the
ordinary word for "department", and listing it would let "வேலைவாய்ப்புத் துறை"
(the employment department) look in scope. The literary sense arrives through the
compounds (`அகத்துறை`, `புறத்துறை`, `மெய்ப்பாடு`, …).

The deliberate trade-off: a bare thematic question that names nothing
("கற்பனையில் அன்பு எப்படி?") is refused rather than guessed at, since the themes
in the graph (`காதல்`, `அன்பு`, …) are what keep ordinary thematic phrasing in
scope. A refusal the reader can rephrase beats an answer they cannot check.

## What must happen to call Avai complete

1. **Data review (2–3 d + review).** Map each `mudhalporul`/`uripporul` value to a Tolkappiyam sutra, attach the exact line, and get a native Tamil reviewer sign-off. Update #155.
2. **Tamil output (3–4 d + review).** Implement B1 instruction markers, B3 failure wording, and B4 loan-list curation; ban Grantha letters and unreviewed Sanskrit loans in user-facing output. Update #156.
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
python -m avai.evals.harness_acceptance
adk eval avai avai/evals/avai_v1.evalset.json --config_file_path avai/evals/test_config.json  # live
```

Source of truth for the design: `docs/avai/avai-orchestration-and-output-plan.md`.
Track C data provenance: `data/knowledge/conventions.json` (curated `sources`
objects); corpus attestations stay in the generated `tinai_context.json`.
