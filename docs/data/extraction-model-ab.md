# Extraction model A/B — Inna Narpathu

**Date:** 2026-11-30 · **Prompt version:** `2026-11-30.2` · **Bench:**
`agents/avai/scripts/bench_extraction_models.py` · **Poem:** `inna-narpathu`

Status: **draft decision record.** Nothing here is reviewed Tamil; every drafted
layer stays `verified: false` and no draft has been merged into `normalized/`.

## 1. Question

Which model drafts the reader's Tamil layers well enough for a Tamil reviewer to
correct — at the lowest cost — and does the workspace's zero-data-retention
guardrail even allow it?

## 2. Candidates and reachability

`--probe` sends one 8-token call per model. `google/gemini-2.5-flash` is the
current default in `agents/avai/config.py`, so it was probed first.

| Model | $/M in | $/M out | Probe |
|---|---|---|---|
| `google/gemini-2.5-flash` | 0.30 | 2.50 | **blocked** — `404 ZDR violation` |
| `mistralai/mistral-nemo` | 0.029 | 0.030 | reachable, 1359 ms |
| `google/gemma-3-12b-it` | 0.05 | 0.15 | reachable, 843 ms |
| `mistralai/mistral-small-3.2-24b-instruct` | 0.075 | 0.20 | reachable, 1483 ms |
| `google/gemma-3-27b-it` | 0.08 | 0.16 | reachable, 1500 ms |
| `qwen/qwen3-32b` | 0.08 | 0.28 | reachable, but returns empty content at 8 tokens |
| `openai/gpt-4o-mini` | 0.15 | 0.60 | reachable, 1047 ms |

The guardrail rejects models with no zero-retention endpoint. It is a workspace
data-policy setting, not something a script should work around: the extractor
raises, it does not silently fall back.

## 3. Method

Same Tamil prompts (`agents/avai/extraction_instructions.py`), same verses
(1, 2, 7), same layers (`urai`, `english`, `glossary`), temperature 0.2 — 9
calls per model. Deterministic scoring only:

- **schema** — `validate_payload()`: required key present, non-empty, Tamil
  script where the layer demands Tamil, glossary entries with `form` + `gloss`
- **Tamil ratio** — Tamil letters ÷ (Tamil + Latin letters)
- **Latin words** — code-mixing count in Tamil layers
- **glossary grounding** — share of glossed `form`s that actually occur in the verse
- **cost** — tokens × pricing from `GET /models`
- **latency** — wall clock per call

## 4. Mechanical results

| Model | draft/abstain/invalid/fail | $ for 9 calls | mean ms | Tamil ratio | Latin words | glossary grounded |
|---|---|---|---|---|---|---|
| `mistralai/mistral-nemo` | 9/0/0/0 | 0.000262 | 7497 | 1.0 | 0 | 0.65 |
| `google/gemma-3-12b-it` | 9/0/0/0 | 0.000517 | **3785** | 1.0 | 0 | **0.935** |
| `google/gemma-3-27b-it` | 9/0/0/0 | 0.000653 | 8121 | 1.0 | 0 | 0.667 |
| `mistralai/mistral-small-3.2-24b-instruct` | 9/0/0/0 | 0.001085 | 11428 | 1.0 | 0 | 0.837 |
| `openai/gpt-4o-mini` | 9/0/0/0 | 0.001900 | **3747** | 1.0 | 0 | 0.933 |
| `qwen/qwen3-32b` | 6/0/0/3 | 0.002267 | 56351 | 1.0 | 0 | — (failed) |

Projected for the whole poem (40 verses × 5 layers ≈ 200 calls, same layer mix):
**$0.006 nemo · $0.012 gemma-3-12b · $0.015 gemma-3-27b · $0.024 mistral-small
· $0.042 gpt-4o-mini · $0.050 qwen3-32b.**

Two things the table already shows: every model obeyed the JSON contract, and
**`tamilRatio` is 1.0 for all of them** — it cannot rank Tamil quality, only
catch English leaking into a Tamil layer. Cost differences of 4× on a 200-call
run are cents, so cost is not the deciding axis; reading the drafts is.

## 5. What the numbers hide

Verse 1, `urai`, all six models, same prompt. Six confident, incompatible
readings:

| Model | Draft (excerpt) |
|---|---|
| `mistral-nemo` | "ஒரு பெண் ஒரு ஆணிடம் சொல்கிறார்… 'என் கணவன் இறந்ததால்… என்னை விடுதலையாக்கிவிடு.'" — **invented**: no husband, no death, no plea in the verse |
| `mistral-small` | "இப்பாடல் ஒரு பெண்ணின் அழகைப் பற்றி பேசுகிறது" — invented subject |
| `gemma-3-27b` | "ஒருவன் தன் மனைவியின் அழகைப் பற்றிப் பேசுகிறான்" — invented narrator |
| `gpt-4o-mini` | "தன் தந்தையின் அழகான புதல்வனைப் பற்றி பேசுகிறார்… விரும்புகிறார்" — invented wish |
| `qwen3-32b` | "அழகும் அறிவும் பொருந்திய நிலை வியக்கத்தக்கதாக" — vague, unfalsifiable |
| `gemma-3-12b` | "பந்தமில்லாத மனையின் அழகு, தந்தையில்லாத புதல்வனின் அழகு, அந்தணரின் தூய்மை…" — closest to the verse's four "…என்னா" questions |

None abstained. The contract says abstain instead of guessing; every model
guessed, in fluent Tamil, which is exactly the failure mode the அறம் rule
மெய்ப்பொருள் exists to catch. Mechanical scores would have passed all six.

## 6. Root cause: the source edition, not the model

`data/texts/inna-narpathu/normalized/*.json` reproduces a Project Madurai
edition (`pmuni0025`) that joins and splits words its own way:

- `வனப்பின்னா` is `வனப்பு என்னா` (a question) — joined
- `பந்தமில் லாத` is `பந்தமில்லாத` — split mid-word
- `அந்தண ரில்லிருந் தூணின்னா@` — split, plus a stray `@`

A scan of all 40 verses: **27/40 contain impossible Tamil word starts**
(`னழகின்னா`, `றுணிவின்னா`, `னுரை` — ன/ண/ற never begin a Tamil word) and **21/40
contain `@`**. Word-level layers therefore gloss fragments unless the model is
told the convention: `gemma-3-12b` scored 1.0 on glossary grounding for verse 7
by glossing `றுணிவின்னா`, `னுரை` and `லிலாதான்` verbatim — perfect grounding
score, worthless glossary.

## 7. Prompt v2: `SOURCE_EDITION_NOTE`

`build_extraction_prompt(..., edition_note=True)` adds a Tamil note naming the
convention and the `@` marker, and tells the model to abstain when a word
boundary stays ambiguous. Same model, same verse, same cost:

| | Verse 1 `urai` |
|---|---|
| v1 | "பந்தமில்லாத மனையின் அழகு, தந்தையில்லாத புதல்வனின் அழகு, அந்தணரின் தூய்மை ஆகியவற்றைப்போல, மந்திரங்கள் வாயால் வெளிப்படுவது அரிது." |
| v2 | "பந்தமில்லாத மனையின் அழகு என்ன, தந்தையற்ற புதல்வனின் அழகு என்ன, அந்தணர்கள் இல்லாத தூணின் அழகு என்ன என்று கேட்பது போல, மந்திரம் வாயால் விடவில்லையே என்ற ஏக்கம் தொனித்துக் கொண்டிருக்கிறது." |

v2 reads the four questions as questions; v1 flattens them into one claim. Verse
7 improved the same way ("ஆற்றல் இலாதான்…" read as "he who is not skilled in
warfare, what is the beauty of his army?"). Cost delta: none.

`extract_layers.py` therefore sends the note by default; `--no-edition-note`
exists only to reproduce v1.

## 8. Decision

Two tiers, after the Chinese-model round in §10:

1. **`deepseek/deepseek-v4-flash` — primary.** It was the only model that both
   resolved the edition convention *and* read the four rhetorical questions as
   questions, without inventing a narrative (§10.2). Fastest measured
   (1.5 s/call). Whole-poem cost ≈ **$0.030**.
2. **`google/gemma-3-12b-it` — cheap fallback.** 2.3× cheaper (≈ $0.012) and
   reads the verse as written, but drops or flattens the last question. Use it
   when volume matters more than the last 20% of reading accuracy.

**Run executed 2026-11-30** (`promptVersion 2026-11-30.2`, `--model
google/gemma-3-12b-it`, all 40 verses × 5 layers):

| Metric | Value |
|---|---|
| Calls | 200 |
| Drafted | 198 |
| Abstained | 0 |
| Invalid | 2 (`innanarpathu_007`: a glossary entry with no gloss, empty `culturalNotes`) |
| Failed | 0 |
| Prompt tokens | 126,735 |
| Completion tokens | 34,283 |
| **Cost** | **$0.0115 (≈ ₹1.02)** |
| Mean latency | 2,680 ms |
| Output | `data/texts/inna-narpathu/extracted/*.json`, 295 KB |

Rejected, with the reason:

- `mistral-nemo` — 2× cheaper, but invented a death and a plea in verse 1. Cheap
  wrong Tamil costs a reviewer more than it saves.
- `gpt-4o-mini` — 3.7× the price, invented detail, no quality gain.
- `gemma-3-27b`, `mistral-small-3.2` — both invented narrators at 1.3–2× the price.
- `qwen3-32b` — 1/3 of glossary calls returned unusable content; slowest (56 s).

## 9. Agaram

There is no Agaram model on OpenRouter (315 models, zero matches for
`agaram`, `tamil`, `indic`, `sarvam`, `bharat`). To bench it, the endpoint must
be OpenAI-compatible:

```bash
python -m avai.scripts.bench_extraction_models --run \
  --models <agaram-model-id> \
  --api-base https://<agaram-host>/v1 \
  --api-key-env AGARAM_API_KEY
```

`agents/avai/config.py` already has a self-hosted/OpenAI-compatible backend
path, so a working Agaram endpoint can also become a normal Avai backend.
Blocked on: base URL, model id, and key env name.

## 10. Chinese models — second round

Same method as §3, but with `--edition-note` (v2 prompt) on verses 1 and 7, 6
calls per model, `google/gemma-3-12b-it` as the baseline.

### 10.1 Reachability and mechanical results

| Model | $/M in→out | draft/abst/inv/fail | $ / 6 calls | mean ms | glossary grounded |
|---|---|---|---|---|---|
| `deepseek/deepseek-v4-flash` | 0.09 → 0.18 | 6/0/0/0 | 0.000902 | **1548** | 1.0 |
| `qwen/qwen3.5-9b` | 0.085 → 0.125 | 5/0/1/0 | 0.000597 | 1577 | 1.0 |
| `minimax/minimax-m3.1-flash` | 0.075 → 0.30 | 6/0/0/0 | 0.001255 | 2067 | 1.0 |
| `qwen/qwen3-30b-a3b-instruct-2507` | 0.10 → 0.30 | 6/0/0/0 | 0.002048 | 7465 | 1.0 |
| `deepseek/deepseek-v3.2` | 0.26 → 0.38 | 6/0/0/0 | 0.002455 | 18048 | 0.433 |
| `google/gemma-3-12b-it` (baseline) | 0.05 → 0.15 | 6/0/0/0 | 0.000390 | 3332 | 0.933 |
| `deepseek/deepseek-v4.1-flash` | 0.051 → 0.567 | 0/0/0/6 | 0 | — | — |
| `z-ai/glm-4.7-flash` | 0.061 → 0.40 | 0/0/0/6 | 0 | — | — |
| `moonshotai/kimi-k3` | 0.192 → 16.0 | 1/0/0/5 | 0.016281 | 6750 | — |

**Systematic failure worth recording:** every model that failed with `OpenRouter
returned an empty message` is a reasoning model — `deepseek-v4.1-flash`,
`glm-4.7-flash`, `kimi-k3`, and earlier `qwen3-32b`. With
`response_format: json_object` and a 1200-token budget they spend the whole
budget thinking and return no content. Retrying does not help; the adapter
reports it rather than inventing a draft. If one of these is wanted, the call
needs reasoning disabled or a much larger `--max-tokens`.

### 10.2 Verse 1 `urai` — the reading that decides it

| Model | Draft |
|---|---|
| **`deepseek-v4-flash`** | "பந்தமில்லாத (உறவில்லாத) மனைவி இருப்பதால் வீட்டிற்கு என்ன அழகு? தந்தையில்லாத புதல்வனால் என்ன அழகு? அந்தணர் இல்லாத ஊரில் உணவு என்ன பயன்? மந்திரம் வாய்விட்டுப் போனால் அதனால் என்ன பயன்? என வினாக்கள் மூலம் ஒவ்வொன்றின் இன்றியமையாமையை விளக்குகிறார்." — **all four questions, in order, plus the rhetorical point** |
| `gemma-3-12b` | four questions, but the fourth collapses into "மந்திரம் வாயால் விடவில்லையா?" and the point is left implicit |
| `qwen3.5-9b` | keeps the shape, then adds "இந்த உலகம் பயனற்றது" — a conclusion the verse does not make |
| `deepseek-v3.2` | "மனைவி இல்லாத வீட்டின் அழகு" — reads பந்தம் as wife; invents "வேள்வி" (a sacrifice) |
| `minimax-m3.1-flash` | garbled: "தந்தையிடம் இல்லாத புதல்வனாக இருந்தாலும்… அவனது மனப்பூர்வமான வனப்பு இருக்கிறதா" |
| `qwen3-30b-a3b` | degenerate repetition: "அந்தணர் இல்லாத ஊரில் உள்ள தூணைப் போல" three times in one paragraph |

Verse 7 confirms the same ordering: `deepseek-v4-flash` produced four parallel
"…என்ன பயன்?" questions consistent with the verse; `deepseek-v3.2` and
`qwen3-30b` invented akam love-plots (a heroine, a friend, a lover who left);
`qwen3.5-9b` glossed the broken fragment `றுணியை` as if it were a word.

### 10.3 Glossary, all models

Every model still emits the edition's split fragments as separate entries
(`பந்தமில்`, `லாத`, `தந்தையில்`). `deepseek-v4-flash` and `minimax` at least
resolve the joined ones correctly (`வனப்பின்னா = அழகு என்ன`), where
`gemma-3-12b` writes `வனப்பின்னா=அழகு என்னா` but then drops the `என்னா` reading
elsewhere. This is a normalizer defect (§6), not a model one.

## 11. Open items

- The 200-call run is done (§8), but **the glossary layer is still not worth
  reviewing**: on verse 1 it glosses `பந்தமில்` as "அரண்மனை" (palace) and keeps
  `லாத` as its own word. 27/40 verses need a word-boundary repair in the
  normalizer before word-level drafts mean anything.
- Abstentions: 0 out of 200, and 0 out of 54 in the Chinese-model round. The
  contract's escape hatch has never fired, even on verses whose text is
  visibly broken — the note in §7 is doing the work, not the abstain rule.
  Worth a targeted test before trusting it.
- `deepseek-v4-flash` has not yet been run over the whole poem (§10.1 cost
  ≈ $0.030). The 40 files on disk were drafted with `gemma-3-12b`.
- Native Tamil review is still the gate: these are drafts, `verified: false`.
- If `google/gemini-2.5-flash` is wanted back, the workspace ZDR guardrail has
  to change — a data-policy decision, not a config tweak.
