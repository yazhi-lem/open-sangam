# அவை — native review index

**Status: app copy signed 2026-12-29; other surfaces unsigned** · **Owner: parottaaah** (index) · **Reviewer: Preethi** (named on #156, #183, #184, #255) · **Verified: 2026-12-30** (app-copy counts recounted from `TAMIL_REVIEW.md`; other rows last verified 2026-12-19 against `af0758f7`)
**Scope:** the one entry point for every Tamil surface in அவை that is waiting for a native-speaker sign-off.

Most of it is not signed yet; a row that is signed says so. One named reviewer
fills the field in each row; the row names the exact file to open, so there is no
second worksheet to find. Code cannot sign any of them.

| Surface | File the reviewer edits | Sign-off field | Owning issue | Opened by |
|---|---|---|---|---|
| App copy — 248 live rows from `avaiCouncil.js` (§ Strings 169 of 171, rows 8 and 9 removed; 69 across § அவை மண்டபம் / ஔவை உலகம் / நூலகம் incl. 18 lettered rows `236a–236r`; 10 in § ஓலைச் சுவடி) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md), walked through by [`tamil-review-packet.md`](tamil-review-packet.md) | `Reviewer:` / `Signed:` — **signed: Preethi, 2026-12-29** | #214 | valav-lem |
| App surface — 54 live rows (45 of 46 numbered, row 192 removed in batch A, plus 9 lettered rows `192a–192i`: launcher, முப்பால் verdict, fallbacks, roster, page title) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § App surface strings | same two fields — **signed: Preethi, 2026-12-29** | #214 | valav-lem |
| Pure-Tamil lexicon — 63 loans, 6 allowed, **0 `reviewed`** | `data/knowledge/tani_tamil_lexicon.json` → `review`, per-entry `reviewed` | `reviewer`, `signed_off` | #156 (B4) | PREETHI2107 |
| Gate reason strings — 23 (5 அறம் · 10 பொருள் · 3 இன்பம் templates, 5 status names) | `agents/avai/reasons_ta.py` → `ARAM_TEMPLATES`, `PORUL_TEMPLATES`, `INBAM_TEMPLATES`, `EVIDENCE_STATUS_TA`; listed in [`avai-gate-and-abstention-tamil-review.md`](avai-gate-and-abstention-tamil-review.md) | `Reviewer:` / `Signed:` in that worksheet | #156 | PREETHI2107 |
| Canonical collection totals — 4 works (kurunthokai 401 · natrinai 400 · ainkurunooru 500 · purananooru 400) cited from documented editions, `reviewStatus: reviewed`, reviewed by PREETHI2107 on 2026-12-15 | `data/knowledge/collection_facts.json` | `countSource`, `reviewStatus`, `reviewer` / `reviewedOn` | #197 | parottaaah |
| முப்பொருள் values + sutra citations — 53 `source_reviewed: false` | `data/knowledge/conventions.json`, [`mupporul-review-packet.md`](mupporul-review-packet.md) | `source_reviewed` | #155 (closed; review outstanding) | PREETHI2107 |
| mullaippattu edition — 4 records differ | `data/texts/mullaippattu/` plus a written ruling in [`../data/pipeline-scripts.md`](../data/pipeline-scripts.md) | the ruling itself | #187 | PREETHI2107 |
| Native Android app copy (`avai-android/`) — UI strings, pulavar voices, thinai cards, room presets, yaappu fault messages, model instructions | [`../../avai-android/README.md`](../../avai-android/README.md) § Tamil review lists each file | `Reviewer:` / `Signed:` in that README | — | valav-lem |
| Model answers — 100-answer citation sample | [`citation-gate.md`](citation-gate.md): the method, the verdicts and the command that writes the table | per-row `reviewer` column; cited-answer rate | #200 | valav-lem |
| Claim-level Tamil judgement rules — tiṇai assertion vs request vocabulary, akam-only coverage, poet attribution vocabulary, and the new footnote instruction sentence (`agents/avai/instructions.py` rule 4) | [`avai-claims-tamil-review.md`](avai-claims-tamil-review.md) | per-row `Decision` + signature | #220 | parottaaah |
| Helpline reply and the distress phrases that trigger it, plus the model-facing literature hint | `agents/avai/care.py` (`CARE_MESSAGE_TA`, `_FIRST_PERSON`, `_TOPIC`), `agents/avai/api/app.py` (`_LITERATURE_HINT`) | sign-off record in the PR that reviews them | #299 | valav-lem |
| Abstention copy — 7 messages (`insufficient_evidence`, `fabricated_reference`, `incorrect_attribution`, `conflicting_evidence`, `out_of_scope`, `unicode_corruption`, `prompt_injection`), plus the `harness_rejected` alias of `insufficient_evidence` | `agents/avai/citation_validator.py` → `ABSTENTION_MESSAGES_TA`; listed in [`avai-gate-and-abstention-tamil-review.md`](avai-gate-and-abstention-tamil-review.md) | `Reviewer:` / `Signed:` in that worksheet | #364 | PREETHI2107 |
| Reference resolution — 70 case-marked work names, 5 locator cases, line units (`வரி`/`அடி`/`line`), ordinals, the collection-total rule, the year/edition stems (`பதிப்ப-`/`ஆண்ட-`/`edition`/`year`), 2 tool error strings (`agents/avai/tools/corpus.py`: `பாடல் எண் தவறானது`, `பாடலைக் கண்டுபிடிக்க முடியவில்லை`) | [`avai-p1-tamil-reference-review.md`](avai-p1-tamil-reference-review.md) | per-row `Decision` + signature | #221 | parottaaah |
| Prompt-tuning dataset — 30 prompts / 38 turns, the Tamil, Tanglish and English prompt wording (`native_review: draft_pending`; v1.2 carries the wording corrections from the #255 review, the sign-off is still outstanding) | `agents/avai/prompts/prompts_v1.json` | `native_review` + reviewer and date in `revisions` | #255 | parottaaah |

## Batch records

Pass 1 of [`tamil-review-packet.md`](tamil-review-packet.md) is read in
issue-sized batches (#261–#273). A batch record lists one decision per row and
signs nothing; the two sign-off fields stay in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).

| Batch | Rows | Record | Issue |
|---|---|---|---|
| A | 179–197 | [`tamil-review-batch-a.md`](tamil-review-batch-a.md) | #261 |
| A addendum | 192a–192i | [`tamil-review-batch-a-addendum.md`](tamil-review-batch-a-addendum.md) | #261 |
| B | 198–217 | [`tamil-review-batch-b.md`](tamil-review-batch-b.md) | #262 |
| C | 13–28 | [`tamil-review-batch-c.md`](tamil-review-batch-c.md) | #263 |
| D | 29–44 | [`tamil-review-batch-d.md`](tamil-review-batch-d.md) | #264 |
| E | 45–60 | [`tamil-review-batch-e.md`](tamil-review-batch-e.md) | #265 |
| F | 70–81, 172–178 | [`tamil-review-batch-f.md`](tamil-review-batch-f.md) | #266 |
| G | 82–103 | [`tamil-review-batch-g.md`](tamil-review-batch-g.md) | #267 |
| H | 1–12, 61–69 | [`tamil-review-batch-h.md`](tamil-review-batch-h.md) | #268 |
| I | 104–131 | [`tamil-review-batch-i.md`](tamil-review-batch-i.md) | #269 |
| J | 132–161 | [`tamil-review-batch-j.md`](tamil-review-batch-j.md) | #270 |
| K | 162–171 | [`tamil-review-batch-k.md`](tamil-review-batch-k.md) | #271 |
| L | 218–245, 236a–236r | [`tamil-review-batch-l.md`](tamil-review-batch-l.md) | #272 |
| M | 246–282 | [`tamil-review-batch-m.md`](tamil-review-batch-m.md) | #273 |

## What the gates do today

- **Site:** `.github/workflows/deploy-cloudflare-pages.yml` sets
  `VITE_ENABLE_AVAI: 'true'`, which a signed `TAMIL_REVIEW.md` requires
  (`Reviewer: Preethi`, `Signed: 2026-12-29`).
- **Android:** `mobile/scripts/avaiReviewGate.mjs` reads those same two fields
  and now builds the APK with அவை on. It cannot be forced on by an environment
  variable, and it does not read a second sign-off file.
- **Tests that hold the line:**
  `frontend/src/data/avaiTamilReview.test.js` (every Tamil literal is listed;
  the site follows the worksheet's sign-off) and
  `mobile/scripts/avaiReviewGate.test.mjs` (the APK gate itself).

## Order that unblocks the most

1. **#197 + முப்பொருள் + #187** — data first: these change what an answer is
   allowed to say, not how the app draws it.
2. **#156 B4 + the reason templates** — one PR, per-entry `reviewed: true`.
3. **#214 app copy** — fill `Reviewer:`/`Signed:` in `TAMIL_REVIEW.md`, then
   flip the site flag **and** the APK gate in that same PR, so there is one
   revert point.
