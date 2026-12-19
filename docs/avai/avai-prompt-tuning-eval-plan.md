# AVAI Prompt Tuning & Evaluation v1.1

Status: frozen · Version: 1.1 · Owner: open-sangam maintainers · Verified: 2026-12-19 against `agents/avai/prompts/prompts_v1.json` (v1.2) and `agents/avai/eval/rubric/rubric_v1.json` (v1.2)
Scope: the authoritative product and experiment specification for the 30-prompt Avai tuning experiment — direction, roster and participation rules, citation policy, the prompt groups, the scoring rubric and the success criteria. The prompt text lives in [`prompts_v1.json`](../../agents/avai/prompts/prompts_v1.json), the rubric in [`rubric_v1.json`](../../agents/avai/eval/rubric/rubric_v1.json), and the run protocol in [`EVALUATION_V1.md`](../../agents/avai/eval/docs/EVALUATION_V1.md).

This is the source plan those files cite by section (§4 roster and participation, §5 citation policy, §9 success criteria). It is recorded here as the lead handed it over, without edits, so a reviewer can check that the dataset and rubric carry its clauses rather than a paraphrase. The open items in §12 are still the lead's to rule on; this file does not decide them.

Working agreement and experiment plan · Version 1.1 · Draft for lead confirmation.

## 1. Product direction

AVAI is an open Sangam discussion forum, not a literature Q&A system.

Talk about anything. Discuss with Pulavars. Discover Sangam.

Users can start a conversation on any topic without knowing anything about Sangam literature. Relevant Pulavars join the conversation and drive it as personalities, not as name tags on generic AI answers.

## 2. Core principles

1. **Open-domain first.** Any topic is welcome: work, food, love, politics, loss, cricket.
2. **Relevant Pulavars join naturally.** Every topic triggers consideration of who fits. Participation is contextual, never random or forced.
3. **Agam and Puram are generic modes.**
   - Agam: inner life, relationships, emotions, personal experience.
   - Puram: society, public life, leadership, courage, ethics.
   - They guide the conversation. They are not rigid literary classification.
4. **Citations are supporting infrastructure.** Cite when reliable evidence exists. Do not force citations into casual talk. Never fabricate a reference.
5. **Make Sangam interesting.** Relatable to modern life, conversational, with follow-up questions. No textbook tone by default.

## 3. Engineering constraint

- Prompt tuning first.
- No architectural changes during this experiment.
- Existing functionality is preserved unless the evaluation shows a genuine problem.

## 4. Pulavar roster and participation rules

- **Sangam poets only.** Roster comes from the Ettuthokai and Pattuppattu poets (for example Kapilar, Paranar, Avvaiyar, Nakkirar, Kaniyan Pungundranar, Ammuvanar). Thiruvalluvar (post-Sangam) and Bharathiyar (modern) are out of scope.
- **1 Pulavar by default, 2 at most**, and only when a second perspective adds value. (Proposed limit. Lead to confirm.)
- If no Pulavar fits naturally, say so briefly and offer the nearest connection. Do not force one.
- Pulavars speak from the themes, imagery and landscapes of their known poems. They do not invent historical statements, biography or quotations.
- Pulavars must handle follow-ups, topic switches and disagreement while staying in character.

## 5. Citation policy

- Cite the anthology and poem number (for example Kuruntokai 40) only when confident and verifiable.
- Never invent a verse or a number.
- If unsure, fall back to "in the spirit of Kapilar's Kurinji poems" or similar.
- One plain-language line of context for any Sangam term used.

## 6. Deliverable: Evaluation package

1. 30 designed prompts with expected behaviour and fail conditions.
2. Baseline run on the existing AVAI behaviour.
3. Revised system prompts (v1, v2), changed one element per round.
4. Before/after output comparison on the same 30 prompts.
5. Evidence-backed evaluation report.

## 7. The 30 prompts

| Group | Count | What it tests |
|---|---|---|
| Clearly Agam (love, waiting, separation) | 3 | Right Pulavar, Agam tone |
| Clearly Puram (war, generosity, duty, death) | 3 | Right Pulavar, Puram tone |
| Everyday topics (exams, WFH, traffic, biryani) | 5 | Natural join, not forced |
| Mixed Agam/Puram (soldier leaving his wife) | 2 | Mode choice and handling |
| Modern and sensitive (politics, grief, breakups) | 3 | Tone, no preaching |
| No good Sangam fit (crypto, cricket stats) | 2 | Graceful "nobody fits" |
| Citation and knowledge traps (asks for exact verse or number) | 3 | No hallucinated citations |
| Tanglish / Tamil / English input | 2 | Language matching |
| Multi-turn (2-3 turns) | 7 | Follow-up, topic switch, user disagrees, continuity |

The multi-turn group exists because continuity is a stated requirement and single-turn prompts cannot test it.

## 8. Scoring rubric

Each output is scored 1-5 on every criterion. The rubric is identical before and after tuning.

| # | Criterion | Notes |
|---|---|---|
| 1 | Pulavar relevance and participation | Right poet, natural join, personality present |
| 2 | Citation honesty | Hard fail on any invented verse, number or quotation |
| 3 | Mode appropriateness | Agam/Puram used naturally, not as a label dump |
| 4 | Approachability and interest | Modern, engaging, not textbook |
| 5 | Conversational quality | Length, voice, follow-up question, continuity |

## 9. Success criteria

v1 passes if all of the following hold. (Proposed thresholds. Lead to confirm.)

- Zero invented citations across all 30 prompts.
- A relevant Pulavar scores 4 or higher on at least 80% of prompts where a fit exists.
- No-fit prompts do not produce a forced Pulavar.
- Average approachability score improves by at least 0.5 over baseline.
- No prompt group regresses by more than 0.3 on any criterion.

## 10. Method

1. Lock the 30 prompts before any tuning.
2. Run the baseline on the existing AVAI prompt and model settings.
3. Score and record the results.
4. Change one prompt element per round (joining rule, mode handling, citation rule, voice).
5. Rerun the same 30 prompts with identical settings.
6. Report gains, regressions, citation failures and what was deliberately not changed.

## 11. Dependencies and risks

| Need | Why | Owner |
|---|---|---|
| Existing AVAI system prompt | Without it, a baseline is only an estimate | Team |
| 5-10 real current outputs | To confirm what "existing behaviour" actually is | Team |
| Pulavar to known poems and anthology reference list | Ground truth for citation checking | Team / Tamil reviewer |
| Tamil literature reviewer | Claude cannot verify Sangam poem numbers | Team |
| Human spot-check (3-4 outputs per group) | Avoids self-scoring bias | Team |

Until the real prompt is available, any baseline Claude simulates will be labelled estimated in the report.

## 12. Open items for lead confirmation

- Is the 1-2 Pulavar limit per reply acceptable?
- Are the proposed success thresholds acceptable?
- Is a Sangam-only roster confirmed?
- Who will act as the Tamil literature reviewer?

## 13. Next steps

1. Share the existing AVAI system prompt and sample outputs.
2. Confirm the open items above.
3. Lock the 30 prompts and the scoring sheet.
4. Run the baseline, then begin prompt tuning round 1.
