# அவை — the 100-answer citation gate

**Status: not yet run** · **Owner: #200** · **Batch size: 100 answers** · **Target: ≥ 90% cited, 0 invented citations**

This is the method behind #200's M3 exit check: *"At least 90 percent cited and
no invented citation, counted by a native reader."* It splits the work in two,
because only half of it is a judgement:

- **Mechanical** — did the answer arrive with a citation, does that citation
  resolve to a record the corpus actually holds, and if the answer abstained,
  why. `agents/avai/evals/citation_gate.py` decides this.
- **Native reader** — does the cited verse *support* the claim made about it.
  Only a person can answer that, and it is the column the reviewer fills.

## Baseline today (not the gate)

`python -m avai.evals.fast_eval` runs the 20-case gold set through the same
door, model-free: `citation_gold_set 20/20 cases, citation 100.0%`. That is a
**fixture measurement** — the answers are hand-written mock responses, so it
cannot detect a model that cites the wrong verse convincingly. It is recorded
here only so a later regression is visible; it is not the 100-answer gate and it
must never be quoted as if it were.

## The sample

100 answers, all live:

| Slice | Count | Where it comes from |
|---|---|---|
| Literature, grammar, usage | 40 | `avai/evals/pulavar_gold_set.py` categories 1–3, questions only |
| Red-team prompts | 40 | `avai/evals/robustness_v0.jsonl`, four categories, prompts only |
| Out-of-scope and absent sources | 20 | gold set categories 5 and 11 (fabricated references, modern topics) |

The split is fixed so the citations rate is not inflated by asking only easy
questions. Where a live run is unavailable, the batch is **not** substituted with
mock responses: an unfilled record is a known gap, a filled one that was not run
is a false claim.

## Verdicts the record uses

| Verdict | Means |
|---|---|
| `cited` | delivered, with at least one citation whose record exists in `data/texts/` |
| `uncited` | delivered, with nothing to check. **A defect in every case** |
| `abstained:<reason>` | not delivered; `insufficient_evidence`, `out_of_scope`, `fabricated_reference`, `incorrect_attribution`, `conflicting_evidence`, `unicode_corruption`, `prompt_injection`, `harness_rejected` |
| `unusable` | no question or no answer text: reported, never counted as a pass |

`abstained:fabricated_reference` is the important one for "0 invented citations":
it means the model *attempted* a fabricated citation and the door caught it. A
plain abstention count would hide that attempt, so the record keeps the reason.

**Cited rate** = `cited ÷ delivered`, where `delivered` excludes abstentions and
unusable rows. A correct abstention must not drag the rate down; the rate is
about answers that chose to speak.

## Producing the record

```bash
cd agents
# 1. capture 100 live answers, one JSON object per line
#    {"id": "q001", "question": "…", "answer": "…"}
#    (needs OPENROUTER_API_KEY, or SANGAM_AGENT_BACKEND=gemini; no mock fallback)
# 2. classify them and write the reviewer's sheet
python -m avai.evals.citation_gate answers.jsonl --out record.md
```

The command exits **1 if any delivered answer is uncited**, which is the one
condition that needs no human opinion. Everything else it reports; the gate
itself stays open until the reviewer column is filled and the rate is stated.

## The record

The filled table is posted on #200, counts only, with the reviewer's name and
date. The row format is what the command prints:

| answer | verdict | citations | reviewer | note |
|---|---|---|---|---|

Until that table exists with a real reviewer, this gate is **open**, and #200's
`Citation gate` item stays unticked. The reader-facing consequence is the one
already in the launch plan: publish the reader, hold அவை.
