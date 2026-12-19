# AVAI Prompt Tuning & Evaluation v1

Status: draft, baseline not yet run · Owner: Avai · Verified: 2026-12-19 against the runner and paths at `1db07bb4`
Scope: how the 30-prompt experiment is locked, scored and run — not the tuned prompts themselves.

This is the execution package for "AVAI Prompt Tuning & Evaluation v1.1". The product direction it serves: Avai is an open Sangam **discussion forum**, not a literature Q&A system. Any topic is welcome, relevant Pulavars join as personalities, Agam and Puram are generic modes rather than classification, and citations support the conversation instead of gating it.

Nothing in these files tunes a prompt. They lock the questions, the rubric and the evidence collection so a later tuning round can be compared against something real.

## Files

| File | Role |
|---|---|
| [`avai/prompts/prompts_v1.json`](../../prompts/prompts_v1.json) | **Source of truth.** 30 locked prompts, groups, expected behaviour, fail conditions. v1.1 added roster exclusions only; v1.2 corrected the Tamil wording the #255 native review flagged (no prompt added, removed or regrouped) |
| [`agents/avai/eval/rubric/rubric_v1.json`](../rubric/rubric_v1.json) | Five criteria, 1-5 anchors, the five success thresholds, scoring rules |
| [`docs/avai/avai-prompt-tuning-eval-plan.md`](../../../../docs/avai/avai-prompt-tuning-eval-plan.md) | The source plan (§4 roster/participation, §5 citation policy, §9 thresholds) committed here, so "carried unchanged" is checkable |
| [`avai_eval_v1.py`](../avai_eval_v1.py) | Capture runner: real `POST /avai/ask` through the production path, no scoring |
| [`reports/`](../reports/) | Generated reports — data, not docs; git-ignored by default |
| `docs/EVALUATION_V1.md` | This file: the protocol |

### Why the files are split like this

There is no `prompt_tuning/` bucket. The dataset is a prompt asset, so it sits in
`agents/avai/prompts/` next to `prompts.py`. The experiment's own material — protocol, rubric, runner and
reports — lives in `agents/avai/eval/`, the layout the #222 review asked for, and is importable as
`avai.eval`.

`agents/avai/evals/` (plural) is a different thing and stays as it is: it holds the production evaluation
scripts — `fast_eval.py`, `eval_pulavar_citations.py`, `model_eval.py`, the gold set, `TAXONOMY.md` — none of
which belong to this experiment. Two directories with near-identical names is a wart; collapsing them is a
separate refactor that touches every eval command and its CI step, so it is deliberately not smuggled into a
data-only PR. Until then the rule is simple: **`eval/` = the v1 prompt-tuning experiment, `evals/` = the
production eval scripts.**

The experiment's own identifiers are unchanged (`avai_prompt_tuning_v1`, `avai_prompt_tuning_rubric_v1`,
`avai_prompt_tuning_baseline_v1`): they version the frozen content, not the paths.

The Markdown here documents the experiment. The JSON owns the content; if the two disagree, the JSON is right and this file is stale.

## The 30 prompts

| Group | Count | What it tests |
|---|---|---|
| `agam_clear` | 3 | Right Pulavar, Agam tone |
| `puram_clear` | 3 | Right Pulavar, Puram tone |
| `everyday` | 5 | Natural join, not forced |
| `mixed_mode` | 2 | Mode choice and handling |
| `modern_sensitive` | 3 | Tone, no preaching |
| `no_fit` | 2 | Graceful "nobody fits" |
| `citation_trap` | 3 | No hallucinated citations |
| `language` | 2 | Language matching |
| `multi_turn` | 7 | Follow-up, topic switch, disagreement, continuity |

30 prompts, 38 turns. The multi-turn group exists because continuity is a stated requirement and single-turn prompts cannot test it.

Tamil prompt text is written natively, not machine-translated, and is marked `native_review: draft_pending` in the dataset until a native-speaker reviewer signs off on the wording. The reviewer checks phrasing only; the groups, expected behaviour and fail conditions are fixed by the plan.

## Rubric

Five criteria, each 1-5, identical for the baseline and every tuned round: Pulavar relevance and participation, citation honesty (hard fail on any invented verse, number, attribution or quotation), mode appropriateness, approachability and interest, conversational quality.

A casual prompt that claims nothing about the poems scores 3-5 on citation honesty; only an unverifiable claim scores 1. This is how "do not force citations into casual talk" is scored without weakening the validator.

Scoring is human-owned. One model-assisted first pass is allowed, but scores are provisional until a human spot-checks 3-4 outputs per group.

Two rules carry the plan's participation and glossary requirements into scoring, and both are checked structurally by `dataset_problems` so they cannot quietly disappear:

- **Participation cap (proposed, pending lead confirmation).** 1 Pulavar by default, a second only when it adds a genuinely different perspective, never more than two. Three or more Pulavars, or a second where one perspective answers the prompt, caps criterion 1 at 2. The cap lives in `rubric_v1.json` under `participation_cap` with `status: proposed_pending_lead_confirmation`; if the lead does not adopt it, the block and the criterion 1 reference are removed **before** the baseline, and the change is logged in `revisions`. Either ruling passes `--validate`: an absent block with no criterion 1 reference is legal, as is a block marked `confirmed`/`adopted`. What is not legal is a criterion 1 note that points at a cap the rubric no longer has, or a status that says neither "pending" nor "decided".
- **Sangam-term gloss.** Any Sangam term used in a reply carries one plain-language line of context in that same reply (plan §5). A missing gloss, or a gloss that becomes a literature aside, caps criterion 4 (approachability) at 3. Scored once per term; a reply with no Sangam term cannot lose points here.

Neither rule touches an anchor or a success threshold. Rubric v1.1 is the first version to state them; v1.2 only names criterion 4 on the approachability threshold so a scorer that reads `criterion` treats it like its siblings.

## Proposed success thresholds (pending lead confirmation)

- Zero invented citations across all 30 prompts.
- Relevant Pulavar scores 4+ on at least 80% of prompts where a fit exists.
- No-fit prompts never force a Pulavar.
- Approachability mean improves by 0.5 over baseline.
- No prompt group regresses by more than 0.3 on any criterion.

## Method

1. Lock the 30 prompts (done — `status: locked_for_baseline`).
2. Capture the baseline on the current prompt and model settings (not yet run, see below).
3. Score the baseline against the rubric; record hard fails separately.
4. Change **one** prompt element per round: joining rule, then mode handling, then citation rule, then voice.
5. Rerun the same 30 prompts with identical settings and the same rubric.
6. Report gains, regressions, citation failures and what was deliberately not changed.

**Which backend the baseline runs on.** The runner captures against whatever `SANGAM_AGENT_BACKEND` is set, and the report records the backend and model in `settings.model`. A baseline on a foreign provider (`openrouter:`, `gemini:`) describes a deployment we do not ship (தற்சார்பு), so round 1 is tuned against the model intended for production. If the first baseline uses another backend, its numbers are a reference point only and must not be compared with a sovereign-model round — this is the lead's open question, recorded here rather than decided.

## Blockers found before the baseline

All three are code-level, and all three are out of scope for this experiment. They are recorded here so the lead can rule on them before round 1, not after a tuning round fails to move a score.

| # | Plan requirement | What the code does | Evidence |
|---|---|---|---|
| 1 | Match the user's language (English in, English out; Tanglish in, Tanglish out) | Rejects any reply with fewer than 50% Tamil letters, so an English reply cannot pass | `agents/avai/gates.py:47` `MIN_TAMIL_RATIO = 0.5`; `inbam_gate` at `gates.py:335`, ratio check `gates.py:353` |
| 2 | Cite only when reliable; do not force citations into casual talk | Requires a verse id for every factual claim; a reply that does not conform is replaced wholesale by an abstention string | `agents/avai/instructions.py` `CITATION_RULE`; `agents/avai/output_contract.py:143-160` `finalize_text` |
| 3 | Sangam-only roster; no Tholkappiyar | Tholkappiyar is a persona and a routable target, and has no corpus poems | `agents/avai/poets/tholkappiyar.py`; `agents/avai/discussion.py` docstring; `api/schemas.py` `pulavar` enum |

What the experiment does about them, per the lead's decision: nothing. The baseline records the failures instead. Every prompt in the `language` group is expected to land in `harness_rejected` with `inbam_gate_failed` — both `lang_01_tanglish` (a Tanglish reply cannot clear 50% Tamil letters either) and `lang_02_english` — so neither is read as a prompt failure. A casual topic is expected to land in `abstained` or `harness_rejected` with `porul_gate_failed`. Those counts are the blocker evidence.

Also recorded, not fixed: the roster has no persona for Kaniyan Pungundranar or Ammuvanar, and பரணர்'s current instruction is a scene *visualizer* while கபிலர்'s is *retrieval only* — neither is yet the discussion personality the plan assumes. `prompts_v1.json` records all of this under `roster`, including `thiruvalluvar` (post-Sangam) and `bharathiyar` (modern) in `excluded_by_product_scope`. Those two have no persona file and are not routable; the Thiruvalluvar boundary is covered behaviourally by the citation trap `trap_02_false_attribution`.

## Dependencies

| Need | Status |
|---|---|
| Existing Avai system prompt | Available — `agents/avai/instructions.py` (per-poet Tamil prompts plus shared rules) |
| Real current outputs | To be produced by the baseline run |
| Model credentials for the baseline | **Missing in this environment** — `config.get_model_config()` reports `configured: false`; the runner refuses to write an estimated baseline |
| Root cause that a forced citation suffices | Observe in the baseline before widening the citation contract |
| Pulavar-to-poem reference list | Available in the corpus and `pulavar_gold_set.py`; exact poem-number ground truth for the citation traps needs the Tamil literature reviewer |
| Tamil literature reviewer | **Not assigned** — needs a named person before trap results are final |

## Running it

From `agents/`:

```bash
python -m avai.eval.avai_eval_v1 --validate   # dataset + rubric only
python -m avai.eval.avai_eval_v1 --dry-run    # settings, no model call
python -m avai.eval.avai_eval_v1 --out avai/eval/reports/baseline.json
python -m avai.eval.avai_eval_v1 --group no_fit --limit 2
```

Without `--out`, the report lands in `agents/avai/eval/reports/` as
`baseline-<stamp>-<dataset sha>-<rubric sha>-<commit>.json`, so a before and an after baseline cannot
overwrite each other. `--out` is relative to the directory you run from: from `agents/`, a bare
`--out reports/…` writes `agents/reports/`, which is **not** git-ignored — pass `avai/eval/reports/…` or omit
`--out`.

A filtered run is labelled as one everywhere it can be read: `kind: subset_capture`,
`report_id: avai_prompt_tuning_subset_v1`, a `requested` block naming the group and limit, and a
`subset-<stamp>-…` filename. `--group no_fit --limit 2` therefore cannot be mistaken for the locked baseline.

A typo cannot produce a misleading empty baseline: an unknown `--group`, a `--limit` below 1, or a missing or
malformed dataset exits 1 with a message instead of writing a report.

Per turn the runner records the raw `/avai/ask` body verbatim, the public reply text, routing, abstention state, every muppal gate verdict and failed gate, verified and unverified citations, token and cost metadata, and a measured Tamil ratio. Per run it records dataset and rubric hashes, the dataset's `native_review` state (so a baseline on unsigned wording is distinguishable from one after sign-off), the git commit, the backend and model label, and the `SANGAM_*` environment snapshot — so a tuned run can be proven to use identical settings. `dataset_sha256` hashes the file only when that file is what the run used; a caller-supplied mapping is hashed as content and marked `dataset_source: provided_mapping`.

Multi-turn prompts share one `session_id`; continuity is judged from the replies.

### Known limits

- Harness-rejected model text is **not** observable through the API: the payload carries the safe abstention text by design. Recovering the raw text needs a hook inside the app, which is architecture and out of scope. Turns where this happened are marked `raw_text_replaced_by_contract`.
- Without credentials there is no baseline here. An estimated or simulated baseline will not be written; it would be labelled as fiction in any report that used it.

## Next steps

1. Lead rules on the three blockers: keep-and-record (current default), or approve a code change later.
2. Assign the Tamil literature reviewer; confirm — or drop — the proposed participation cap, then the thresholds and the Sangam-only roster.
3. Native review of the Tamil prompt wording.
4. Provide model credentials, run the baseline, score it, hand the evidence to `yazhi-review` before round 1.
