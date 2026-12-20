# அவை — native review index

**Status: unsigned** · **Owner: parottaaah** (index) · **Reviewer: Preethi** (named on #156, #183, #184) · **Verified: 2026-12-18 against `2b3f6a90`**
**Scope:** the one entry point for every Tamil surface in அவை that is waiting for a native-speaker sign-off.

Most of it is not signed yet; a row that is signed says so. One named reviewer
fills the field in each row; the row names the exact file to open, so there is no
second worksheet to find. Code cannot sign any of them.

| Surface | File the reviewer edits | Sign-off field | Owning issue | Opened by |
|---|---|---|---|---|
| App copy — 224 live rows from `avaiCouncil.js` (§ Strings 169 of 171, rows 8 and 9 removed, plus 55 in § அவை மண்டபம்) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md), walked through by [`tamil-review-packet.md`](tamil-review-packet.md) | `Reviewer:` / `Signed:` | #214 | valav-lem |
| App surface — 46 rows (launcher, முப்பால் verdict, fallbacks, roster, page title) | [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) § App surface strings | same two fields | #214 | valav-lem |
| Pure-Tamil lexicon — 63 loans, 6 allowed, **0 `reviewed`**. Sign entries in any order; the file stays `pending` until the last one, then `native_review: "signed"` with `reviewer` and `signed_off` in the same commit — the loader refuses a header that disagrees with its entries (#254) | `data/knowledge/tani_tamil_lexicon.json` → `review`, per-entry `reviewed` | `reviewer`, `signed_off` | #156 (B4) | PREETHI2107 |
| Gate reason strings — 23 (5 அறம் · 10 பொருள் · 3 இன்பம் templates, 5 status names) | `agents/avai/reasons_ta.py` | sign-off record in the PR that flips them | #156 | PREETHI2107 |
| Canonical collection totals — 4 works (kurunthokai 401 · natrinai 400 · ainkurunooru 500 · purananooru 400) cited from documented editions, `reviewStatus: reviewed`, reviewed by PREETHI2107 on 2026-12-15 | `data/knowledge/collection_facts.json` | `countSource`, `reviewStatus`, `reviewer` / `reviewedOn` | #197 | parottaaah |
| முப்பொருள் values + sutra citations — 53 `source_reviewed: false` | `data/knowledge/conventions.json`, [`mupporul-review-packet.md`](mupporul-review-packet.md) | `source_reviewed` | #155 (closed; review outstanding) | PREETHI2107 |
| mullaippattu edition — 4 records differ | `data/texts/mullaippattu/` plus a written ruling in [`../data/pipeline-scripts.md`](../data/pipeline-scripts.md) | the ruling itself | #187 | PREETHI2107 |
| Native Android app copy (`avai-android/`) — UI strings, pulavar voices, thinai cards, room presets, yaappu fault messages, model instructions | [`../../avai-android/README.md`](../../avai-android/README.md) § Tamil review lists each file | `Reviewer:` / `Signed:` in that README | — | valav-lem |
| Model answers — 100-answer citation sample | [`citation-gate.md`](citation-gate.md): the method, the verdicts and the command that writes the table | per-row `reviewer` column; cited-answer rate | #200 | valav-lem |
| Claim-level Tamil judgement rules — tiṇai assertion vs request vocabulary, akam-only coverage, poet attribution vocabulary, and the new footnote instruction sentence (`agents/avai/instructions.py` rule 4) | [`avai-claims-tamil-review.md`](avai-claims-tamil-review.md) | per-row `Decision` + signature | #220 | parottaaah |
| Scope vocabulary — the Tamil literary terms that decide whether a question is answerable (`agents/avai/scope.py` → `LITERARY_TERMS`, 30 terms: the பா, பொருள் and tiṇai words, Tolkappiyam's அணியியல் figures, eight புறத்திணை names). **No reviewer yet**: the terms are correctness-relevant, since a term missing from the list makes a literary question get the out-of-scope message | `agents/avai/scope.py` | a `reviewed_by` note on the list | #250 | vizi-lem |
| Reference resolution — 70 case-marked work names, 5 locator cases, line units (`வரி`/`அடி`/`line`), ordinals, the collection-total rule, the year/edition stems (`பதிப்ப-`/`ஆண்ட-`/`edition`/`year`), 2 tool error strings (`agents/avai/tools/corpus.py`: `பாடல் எண் தவறானது`, `பாடலைக் கண்டுபிடிக்க முடியவில்லை`) | [`avai-p1-tamil-reference-review.md`](avai-p1-tamil-reference-review.md) | per-row `Decision` + signature | #221 | parottaaah |

## What the gates do today

- **Site:** `.github/workflows/deploy-cloudflare-pages.yml` holds
  `VITE_ENABLE_AVAI: 'false'` while `TAMIL_REVIEW.md` has no `Reviewer`.
- **Android:** `mobile/scripts/avaiReviewGate.mjs` reads those same two fields
  and builds the APK with அவை off. It cannot be forced on by an environment
  variable, and it does not read a second sign-off file.
- **Tests that hold the line:**
  `frontend/src/data/avaiTamilReview.test.js` (every Tamil literal is listed;
  the site stays gated while unsigned) and
  `mobile/scripts/avaiReviewGate.test.mjs` (the APK gate itself).

## Order that unblocks the most

1. **#197 + முப்பொருள் + #187** — data first: these change what an answer is
   allowed to say, not how the app draws it.
2. **#156 B4 + the reason templates** — one PR, per-entry `reviewed: true`.
3. **#214 app copy** — fill `Reviewer:`/`Signed:` in `TAMIL_REVIEW.md`, then
   flip the site flag **and** the APK gate in that same PR, so there is one
   revert point.

## How to count what is left

The rows above say which file to open; this command says how much is still in
front of the reviewer, per surface:

```bash
cd backend/python
python -m knowledge.review_gaps             # summary + per-surface table
python -m knowledge.review_gaps --markdown  # paste into an issue or PR
```

At `2b3f6a90` (2026-12-18) it reports **392 rows to sign**: 224 app copy
(§ Strings + § அவை மண்டபம் strings), 46 app surface (§ App surface strings),
63 loans, 6 allowed and 53 முப்பொருள் source rows. The two worksheet surfaces
are the two rows of the table above, and 224 + 46 is the **270 live of 272
numbered** the worksheet states: rows 8 and 9 are numbered `(removed)`, carry no
Tamil and are not counted. Re-run the command for the current figure; the
snapshot here is dated on purpose.

At the same commit it prints the 23 gate reason templates with no pending
figure and leaves them out of the total — they have no per-row field, so they
are a reading load rather than a backlog. The canonical totals are the only
surface already signed: 4/4, PREETHI2107, 2026-12-15. The #187 ruling is not
counted because it is a written decision, not a field.

A sign-off means a named person and a real `YYYY-MM-DD` date, and the rule is
the build gate's, not a second one: `mobile/scripts/avaiReviewGate.mjs`
(`isNamedReviewer`, `isRealIsoDate`) reads the same nine cases the module's
tests pin, so the count cannot say "0 pending" while the APK or site is still
gated. `TBD`, `TBD.`, `anonymous`, `X`, `—` and `20261220` report as
**unsigned**, and so does a bare `source_reviewed: true` or
`reviewStatus: reviewed`, so the number does not shrink until someone has
actually read the row. A source that is missing, unreadable or unparsable, or a
surface that has a sign-off field and reports no rows at all, exits 2 instead of
counting.
