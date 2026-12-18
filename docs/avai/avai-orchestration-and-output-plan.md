# Avai Orchestration and Output Contract Plan

Status: draft
Expires: 2026-12-14
Owner: open-sangam maintainers
Scope: One orchestration model for Avai, a தனித்தமிழ் output gate, and a two-framework answer contract — முப்பொருள் for content, முப்பால் (அறம் · பொருள் · இன்பம்) as the overall harness.
Verified: 2026-11-30 against `agents/avai/` (`agent.py`, `swarm.py`, `api/app.py`, `health.py`, `instructions.py`, `schemas.py`, `citation_validator.py`, `data/knowledge/tinai_context.json`)
Updated: 2026-12-03 — curated முப்பொருள் moved from `tinai_context.json` to `data/knowledge/conventions.json`

Related: `avai-latency-improvement-plan.md` (cold start and per-turn latency).

## 1. Requirement

Avai must (a) behave the same whichever door the user comes through, (b) reply only
in தனித்தமிழ், and (c) answer through two frameworks: முப்பொருள் for what a poem is
about, and முப்பால் — அறம், பொருள், இன்பம் — as the harness every answer must pass.

## 2. What the code actually does now

**Two doors, two behaviours.**

- `POST /avai/ask` → `classify_message()` (`api/app.py:111`) picks a workflow, then
  `_WORKFLOW_TO_PULAVAR` (`health.py:70`) picks one pulavar, and `_RUNNERS[...]`
  (`api/app.py:101`) runs that single agent. Deterministic, no model in the routing.
- `adk web` / `adk run` → `agent.py:6` → `swarm.py:22` `wire_mesh()` gives every
  poet an `AgentTool` for each of the other four (5×4 = 20 handoff tools). Routing
  is the model's choice. `health.py:262` advertises this as `topology: peer_mesh`.

**Tamil output is not தனித்தமிழ்.** `instructions.py:3` `PURE_TAMIL_RULE` asks for
Tamil-only and no English. It says nothing about வடமொழி loans or Grantha letters.
`citation_validator.py:245` only matches `[\u0B80-\u0BFF]`; there is no purity gate,
so "தர்மம்" and "ஜனம்" pass as Tamil.

**முப்பொருள் is modelled, முப்பால் is not modelled at all.** The generated
`data/knowledge/tinai_context.json` carries only corpus keys
(`verseCount, topPoets, poemBreakdown, attested, sampleVerses`); `attested` holds
கருப்பொருள் elements (flora/fauna/landscape/people/deity). The hand-curated
முதற்பொருள் / கருப்பொருள் / உரிப்பொருள் now lives in
`data/knowledge/conventions.json`, merged at read time by
`agents/avai/tools/tinai.py`. The values are transcribed but **not yet reviewed
against a Tolkappiyam edition** — that citation + native review is #155.

## 3. The two frameworks

**முப்பொருள் — content of an answer.** Per poem: முதற்பொருள் (நிலம், பொழுது),
கருப்பொருள் (flora/fauna/landscape/people/deity), உரிப்பொருள் (the emotional
situation). Every element is cited. This is Tolkappiyam's akam triad, already used
in `schemas.py:9` for two of the three.

**முப்பால் — the harness on the answer.** Three gates, all must pass:

| Gate | Question | Existing hook |
|---|---|---|
| அறம் | Is it true and right? Citations verified, no fabricated verse, in scope, தனித்தமிழ், safe | `PulavarCitationValidator` + new purity gate |
| பொருள் | Does it carry the substance? All three முப்பொருள் elements present, correct, cited | new `Mupporul` check |
| இன்பம் | Does it read well? Natural idiomatic Tamil, correct register, no calque, reads aloud | new `InbamJudge` |

This reading of முப்பால் as a harness is an inference from the requirement and the
repo's vocabulary, not a sourced definition; confirm it before D2 ships.

## 4. Track A — one orchestration model

**A1. Make the router the single source of truth.** Move `classify_message` and the
workflow→pulavar map into `agents/avai/routing.py`. `api/app.py` imports from it;
`swarm.py` calls it to pick the specialist instead of exposing all peers as tools.
Acceptance: the existing `ROUTING_CASES` in `tests/test_routing.py` pass unchanged.

**A2. Replace the 5×4 mesh with hub-and-spoke.** நக்கீரர் keeps one handoff tool per
specialist; specialists do not hand off to each other. Handoff edges drop 20 → 4
and the loops they allow disappear. `health.py` reports `topology: hub_and_spoke`.

**A3. Keep the mesh as opt-in.** The mesh is a process-start decision, not a
per-request one: `SANGAM_AVAI_TOPOLOGY=mesh` wires `wire_mesh()` instead of the
hub. `pulavar="swarm"` stays for demos; it is not the default door.
`active_topology()` reports what is actually wired.

**A4. Enforce the contract on the ADK path too.** Add an `after_agent` callback that
runs the §7 harness, so `adk web` cannot bypass the gate.

## 5. Track B — தனித்தமிழ் output

**B1. Strengthen the instruction.** Extend `PURE_TAMIL_RULE` with the three markers
from the `tamil-tani-tamil` skill: no Grantha letters (ஜ ஶ ஷ ஹ, க்ஷ), no Sanskrit
abstract noun when a native word exists, no Latin script except verified verse IDs.
Brand and pulavar names stay.

**B2. Add a Python purity gate.** `verify_tamil_purity(text) -> PurityReport` in
`citation_validator.py`: scan Grantha code points and a curated loan list, return
offending spans with their offsets. Deterministic; no model.

**B3. Pick the failure mode.** One rewrite pass naming the offending spans, or return
`impure_terms` for the caller to decide. Choose once, make it explicit.

*Decided (#156):* reject and name, never rewrite. An impure answer fails அறம், the
harness returns the safe abstention, and `muppal.gates.aram.reasons` names each word
with its replacement (`avai/reasons_ta.py`). A rewrite pass would be a second,
unvalidated generation. Verified verse quotes are shielded from the scan.

**B4. Curate the loan list.** Seed from `translate/glossary.json` and the
`tamil-tani-tamil` substitution table. Every entry needs a native replacement and a
native-speaker sign-off before it ships.

## 6. Track C — முப்பொருள் data and schema

**C1. Fill the data gap first.** The curated `mudhalporul` (`nilam`, `pozhudhu`)
and `uripporul` now live in `data/knowledge/conventions.json` (one block per
tiṇai), **not** in the generated `data/knowledge/tinai_context.json` — the miner
overwrites that file wholesale. Do not add curated data there.

Acceptance for the data is checked against `conventions.json` (the issue says
`tinai_context.json`; that file is generated and cannot hold curated values).
Each value now either cites a Tolkappiyam sutra (exact quote, sutra number,
edition, `covers`) or is listed in that section's `review.gaps` with a reason;
`backend/python/tests/test_mupporul_citations.py` enforces both. A source may
only set `source_reviewed: true` when it also names `reviewed_by`, `reviewed_on`
and an edition (`agents/avai/schemas.py`).

Still open on this item: **native-reviewer sign-off**. The sutra numbers come
from one digital transcription that names no printed edition, so a reviewer has
to locate each line in an edition and record the sign-off; the open questions
are listed in `docs/avai/mupporul-review-packet.md` (#155).

**C2. Extend the schema.** `MudhalPorul(nilam, pozhudhu)`, `Mupporul(mudhalporul,
karupporul, uripporul)`; add `mudhalporul` to `Scenario`; add `mupporul: Mupporul`
to `PulavarAnswer`.

**C3. Make the template mandatory.** The validator rejects an answer missing any of
the three elements or their citations.

**C4. Add eval cases.** Extend `evals/pulavar_gold_set.py` with cases asserting the
three elements are present and cited, and that a missing element is rejected.

## 7. Track D — the முப்பால் harness

**D1. Add `agents/avai/harness.py`.**

```python
class MuppalGate(str, Enum):
    ARAM = "aram"; PORUL = "porul"; INBAM = "inbam"

@dataclass(frozen=True)
class GateResult:
    gate: MuppalGate
    passed: bool
    score: float            # 0..1
    reasons: list[str]      # Tamil, shown to the user
    evidence: dict          # spans, ids, counts

@dataclass(frozen=True)
class HarnessResult:
    aram: GateResult; porul: GateResult; inbam: GateResult
    @property
    def overall(self) -> bool: return self.aram.passed and self.porul.passed and self.inbam.passed
```

**D2. அறம் gate.** Wrap `PulavarCitationValidator.validate_answer` (citations,
attribution, abstention) and `verify_tamil_purity` (B2). Pass only when citations
verify, no abstention fired, and the text is Grantha-free.

**D3. பொருள் gate.** Verify `Mupporul` is present, all three elements non-empty, and
each carries at least one verified citation. Reads C1 data; cannot ship before it.

Mupporul is required when the cited poem's tiṇai is recorded. When the corpus
records no tiṇai for every cited poem (the `unknown` sentinel — 398 of 400
Purananooru records), no mupporul is derivable, so the gate reports
`status: thinai_not_recorded` and passes as *not applicable* rather than
inventing one; the answer is still delivered, and the absence is visible in the
harness evidence. That exemption is not a licence to classify: a claim that
explicitly asserts a tiṇai for a poem whose tiṇai is unrecorded is rejected by
the citation validator (the existing `insufficient_evidence` abstention), even
when the poem's own text mentions the landscape word, when another citation in
the same claim names a poem of that tiṇai, or when the classification is phrased
as a question. A tiṇai word appearing in
a poem is not evidence of its classification, and no tiṇai is ever inferred from
the text or from corpus metadata that is absent.

Authorship is judged by the same principle, because the corpus is the authority
there too. When a cited record names no poet (every Purananooru record), any
claim that asserts authorship — `…பாடியவர் <name>`, `<name> பாடியது`,
`…பாடியவர் என்பவர் <name> ஆவார்` — is unsupported and reuses the same
`insufficient_evidence` abstention; a question, a request about the poet and an
admission that the name is unknown are not attributions. When the record *does*
name a poet, a claim naming someone else is rejected — in either word order
(`…பாடியவர் <name>` and `<name> பாடியது`) and with a copula between the verb and
the name. Name extraction stays narrow by design, because a wrong extraction
rejects a correct answer: the object of the verb, a pronoun and a claim that
names nobody (`…பாடிய புலவரின் கருத்து`) are not contradictions.

**D4. இன்பம் gate.** Start deterministic: Tamil-ratio, no calque patterns, sentence
length, no repeated n-grams. Optional second stage: a cheap LLM judge on register
and readability, kept behind a flag so the harness never becomes a second
hallucination source.

**D5. Wire the harness into both doors.** `api/app.py` returns `muppal` in
`AskResponse`; the ADK callback (A4) blocks on `overall == false`.

## 8. Track E — frontend stops duplicating the router

The frontend is a display layer. Today it carries a third copy of the routing
table (`frontend/src/services/avaiService.js:174` `getWorkflowForPulavar`), so a
pulavar picked in the UI bypasses the backend's `classify_message`. The backend
already exposes the table at `GET /avai/capabilities` (`agents/avai/health.py:262`).

- **E1** — read `capabilities.workflows`; drop the JS table (0.5 d).
- **E2** — read `capabilities.poets`; drop `COUNCIL_IDS` and `pulavars.js` hardcoding (0.25 d).
- **E3** — native-review the fallback Tamil strings; make them தனித்தமிழ்-only (0.25 d).
- **E4** — render the `muppal` verdict; blocked on D5 (0.5 d).

## 9. Issues and estimates

| Track | Issue | Tasks | Est. |
|---|---|---|---|
| A | Orchestration | A1–A4 | 3.0 d |
| B | தனித்தமிழ் | B1–B4 | 4.5 d (+1 d native review) |
| C | முப்பொருள் | C1–C4 | 4.5 d (+1 d Tamil data review) |
| D | முப்பால் harness | D1–D5 | 6.0 d |
| E | Frontend de-duplication | E1–E4 | 1.5 d |

Per-task: A1 0.5 · A2 1.0 · A3 0.5 · A4 1.0 · B1 0.5 · B2 1.5 · B3 0.5 · B4 2.0 ·
C1 2.0 · C2 0.5 · C3 1.0 · C4 1.0 · D1 1.0 · D2 1.0 · D3 1.0 · D4 2.0 · D5 1.0 ·
E1 0.5 · E2 0.25 · E3 0.25 · E4 0.5.

Order: A1 → A4 (unblocks the gate) → B2 → C1 → C2 → D1–D5. B1/B4 and C1 need a
native Tamil reviewer; do not mark them done without sign-off.

## 10. Verification

```bash
cd agents
./avai/.venv/Scripts/python.exe -m pytest avai/tests/test_routing.py -q
./avai/.venv/Scripts/python.exe -m pytest avai/tests/test_pulavar_citations.py -q
./avai/.venv/Scripts/python.exe -m pytest avai/tests/test_agent_contracts.py -q
```

Targets: routing parity 100% on `ROUTING_CASES`; zero Grantha letters in gold-set
answers; every answer carries all three முப்பொருள் elements with a citation each;
`harness.overall` true on the gold set and false on the red-team set.

## 11. Purpose note (yazhi-purpose-gate)

| Default | Evidence in this plan | Status |
|---|---|---|
| Sovereign | Default backend is OpenRouter + `deepseek/deepseek-v4.1-flash` (foreign API, foreign weights). A self-host route exists (`SANGAM_AGENT_BACKEND=ollama/vllm`) but is not the default. | **Waiver** — owner: open-sangam maintainers, dated 2026-11-30. The plan does not close it. |
| Native | Code Tamil is moved byte-identically (10 router patterns, verified); plan text adds 20 Tamil terms, none natively reviewed. | **Fail** until a native reviewer signs §3 and §7. |
| Open | GPL-3.0; changes are in the public repo; issues public. | Pass |
| Child-safe | The platform is educational; whether children reach the Avai panel is undeclared. | **Open question** — if child-facing, `org-ethos` குழந்தை காப்பு applies before D5. |
| Reversible | Code and docs only; no deploy. | Pass |

## 12. Out of scope

Latency fixes (see the latency plan), production deployment, and the frontend
floating panel. This plan changes the agent layer and its output contract only.
