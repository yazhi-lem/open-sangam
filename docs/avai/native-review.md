# அவை — native review index

**Status: unsigned** · **Owner: parottaaah** (index) · **Reviewer: Preethi** (named on #156, #183, #184, #255) · **Verified: 2026-12-27 against `5f1ce1e9`**
**Scope:** the one entry point for every Tamil surface in அவை that is waiting for a native-speaker sign-off.

Most of it is not signed yet; a row that is signed says so. One named reviewer
fills the field in each row; the row names the exact file to open, so there is no
second worksheet to find. Code cannot sign any of them.

| Surface | File the reviewer edits | Sign-off field | Owning issue | Opened by |
|---|---|---|---|---|
| App copy — 224 live rows from `avaiCouncil.js` (§ Strings 169 of 171, rows 8 and 9 removed, plus 55 in § அவை மண்டபம்) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md), walked through by [`tamil-review-packet.md`](tamil-review-packet.md) | `Reviewer:` / `Signed:` | #214 | valav-lem |
| App surface — 46 rows (launcher, முப்பால் verdict, fallbacks, roster, page title) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § App surface strings | same two fields | #214 | valav-lem |
| அவை மண்டபம் floating stone slab + assistant shell — 2 rows reused (`COPY.tabs.ask` row 5, `COPY.mandapam.controls.close` row 236l), no literal of its own; shell body empty until PR 3B/4 | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § அவை மண்டபம் — the floating stone slab | same two fields | #214 (gate) · #334 (surface) | Tyson-444 |
| Pure-Tamil lexicon — 63 loans, 6 allowed, **0 `reviewed`** | `data/knowledge/tani_tamil_lexicon.json` → `review`, per-entry `reviewed` | `reviewer`, `signed_off` | #156 (B4) | PREETHI2107 |
| Gate reason strings — 23 (5 அறம் · 10 பொருள் · 3 இன்பம் templates, 5 status names) | `agents/avai/reasons_ta.py` | sign-off record in the PR that flips them | #156 | PREETHI2107 |
| Canonical collection totals — 4 works (kurunthokai 401 · natrinai 400 · ainkurunooru 500 · purananooru 400) cited from documented editions, `reviewStatus: reviewed`, reviewed by PREETHI2107 on 2026-12-15 | `data/knowledge/collection_facts.json` | `countSource`, `reviewStatus`, `reviewer` / `reviewedOn` | #197 | parottaaah |
| முப்பொருள் values + sutra citations — 53 `source_reviewed: false` | `data/knowledge/conventions.json`, [`mupporul-review-packet.md`](mupporul-review-packet.md) | `source_reviewed` | #155 (closed; review outstanding) | PREETHI2107 |
| mullaippattu edition — 4 records differ | `data/texts/mullaippattu/` plus a written ruling in [`../data/pipeline-scripts.md`](../data/pipeline-scripts.md) | the ruling itself | #187 | PREETHI2107 |
| Native Android app copy (`avai-android/`) — UI strings, pulavar voices, thinai cards, room presets, yaappu fault messages, model instructions | [`../../avai-android/README.md`](../../avai-android/README.md) § Tamil review lists each file | `Reviewer:` / `Signed:` in that README | — | valav-lem |
| Model answers — 100-answer citation sample | [`citation-gate.md`](citation-gate.md): the method, the verdicts and the command that writes the table | per-row `reviewer` column; cited-answer rate | #200 | valav-lem |
| Claim-level Tamil judgement rules — tiṇai assertion vs request vocabulary, akam-only coverage, poet attribution vocabulary, and the new footnote instruction sentence (`agents/avai/instructions.py` rule 4) | [`avai-claims-tamil-review.md`](avai-claims-tamil-review.md) | per-row `Decision` + signature | #220 | parottaaah |
| Reference resolution — 70 case-marked work names, 5 locator cases, line units (`வரி`/`அடி`/`line`), ordinals, the collection-total rule, the year/edition stems (`பதிப்ப-`/`ஆண்ட-`/`edition`/`year`), 2 tool error strings (`agents/avai/tools/corpus.py`: `பாடல் எண் தவறானது`, `பாடலைக் கண்டுபிடிக்க முடியவில்லை`) | [`avai-p1-tamil-reference-review.md`](avai-p1-tamil-reference-review.md) | per-row `Decision` + signature | #221 | parottaaah |
| Prompt-tuning dataset — 30 prompts / 38 turns, the Tamil, Tanglish and English prompt wording (`native_review: draft_pending`; v1.2 carries the wording corrections from the #255 review, the sign-off is still outstanding) | `agents/avai/prompts/prompts_v1.json` | `native_review` + reviewer and date in `revisions` | #255 | parottaaah |

## Batch records

Pass 1 of [`tamil-review-packet.md`](tamil-review-packet.md) is read in
issue-sized batches (#261–#273). A batch record lists one decision per row and
signs nothing; the two sign-off fields stay in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).

| Batch | Rows | Record | Issue |
|---|---|---|---|
| A | 179–197 | [`tamil-review-batch-a.md`](tamil-review-batch-a.md) | #261 |

## What the gates do today

- **Site:** `.github/workflows/deploy-cloudflare-pages.yml` sets
  `VITE_ENABLE_AVAI: 'true'` on the 25 Dec owner order (`1a2b2818`), so the
  public build ships `/avai` with this copy while the worksheet is unsigned.
  The order is not a sign-off; with no order line in the workflow the gate test
  requires `'false'`.
- **Android:** `mobile/scripts/avaiReviewGate.mjs` reads those same two fields
  and builds the APK with அவை off. It cannot be forced on by an environment
  variable, and it does not read a second sign-off file.
- **Tests that hold the line:**
  `frontend/src/data/avaiTamilReview.test.js` (every Tamil literal is listed;
  the deploy flag is `'false'` while unsigned unless the workflow names the
  owner order) and
  `mobile/scripts/avaiReviewGate.test.mjs` (the APK gate itself).

## Order that unblocks the most

1. **#197 + முப்பொருள் + #187** — data first: these change what an answer is
   allowed to say, not how the app draws it.
2. **#156 B4 + the reason templates** — one PR, per-entry `reviewed: true`.
3. **#214 app copy** — fill `Reviewer:`/`Signed:` in `TAMIL_REVIEW.md`, then
   flip the site flag **and** the APK gate in that same PR, so there is one
   revert point.
