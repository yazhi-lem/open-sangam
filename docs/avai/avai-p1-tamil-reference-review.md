# அவை — Tamil reference-resolution review packet (AVAI P1, PR #221)

Status: provisional — **unsigned**, indexed in [`native-review.md`](native-review.md)
Expires: 2027-03-31
Owner: open-sangam maintainers
Reviewer: (unfilled)
Scope: the Tamil spellings AVAI P1 resolves for `<work> <number>` queries — line units, ordinal markers, line-unit case endings, case-marked work-name spellings, and the year/edition nouns that stop a date being read as a locator.
Verified: 2026-12-15 against commit `a54b54e0` (PR #221) and `agents/avai/poem_names.py` at that commit

## What this file is for

AVAI P1 turns "மதுரைக்காஞ்சி 5-ஆம் வரி" into one exact corpus record. That decision now depends on
Tamil spelling: what counts as "line", which case endings a line unit may take, which endings the
resolver treats as counts rather than locators, and how a work name may be inflected. Developers
wrote those spellings; this packet lists every one so a native Tamil literary/language reviewer can
accept, reject, or send each back for discussion.

It is **not** a sign-off and it is not a gate. Nothing here is approved. This packet carries no
signature. It **is** listed in [`native-review.md`](native-review.md), which is the single entry
point for every Tamil surface awaiting sign-off; the current site and APK gates read
`TAMIL_REVIEW.md`, not this file. Green tests and green CI are **not** linguistic
approval — they only prove the code does what the tables say.

## How to record a decision

Fill **Decision** (`Accept` / `Reject` / `Needs discussion`) and **Comment** per row, then sign at
the bottom. To comment on PR #221 instead, cite the row id (`L-1`, `R-2`, `S-1`, `A-1`, `U-1`,
`Q-1`, `N-1`…). A decision that changes the accepted set is a follow-up code change in its own PR —
do not edit the tables to match what you wish the code did.

## What is new, and what already existed

Only new behaviour needs new approval, so the split matters.

| Surface | On `main` (`a9ec20a7`) | In PR #221 |
|---|---|---|
| 18 nominative work names (குறுந்தொகை … மலைபடுகடாம்) | present | unchanged — **not under review** |
| Case-marked work names (70 rows) | **absent** | **new** — Item 6 |
| Line units வரி / அடி; ordinals ஆம் / ஆவது / வது / எண் | **absent** — a number was only a record number | **new** — Items 1–5, 7 |
| "Collection total" rule (`400 பாடல்கள்` is not verse 400) | **absent** — the count rebuilt `purananooru_400` and was answered as verse 400 | **new** — context for Items 2 and 5 |

"Twenty pre-existing consonant-final spellings" means pre-existing in the P1 branch history: they
are new to `main` and are reviewed here.

On the parent commit the resolver **reconstructed an id from the supplied number** rather than
looking the number up: `extract_verse_id` returned `f"{poem_id}_{number}"`, and `get_verse` then
tried zero-padded spellings of that string. It never asked what the number meant for that work, so
the reconstruction produced a valid record only when the supplied number happened to be the work's
stored locator. For the 13 section-numbered works the number was read as a section — that is why
`மதுரைக்காஞ்சி 5-ஆம் வரி` was answered with section 5's record — and a line number, or a number past
the last section, became an id no file carries. `பதிற்றுப்பத்து`, whose numbering starts at 11, is
the clearest case: `பதிற்றுப்பத்து 1` rebuilt `pathitrupathu_1`, which matches no record.

Rules live in `agents/avai/poem_names.py` at `a54b54e0`: the five locator cases at `:175`
(யில், யின், யை, யால், க்கு in `_GLIDING_CASE_ENDINGS`), the 20 written-out spellings at `:185`
(`_CONSONANT_FINAL_CASE_ALIASES`), the generated gliding forms at `:177` (`_GENERATED_CASE_ALIASES`),
`_REFERENCE_FILLERS` at `:407`, `_COLLECTION_TOTAL_STEMS` at `:452`, `_LINE_UNIT_TOKENS` at `:471`
(வரி, அடி, line), `_LINE_ORDINALS` at `:476`, `_EDITION_YEAR_STEMS` at `:548`, `_is_edition_year` at
`:556`, `_LINE_UNIT_CASE_ENDINGS` at `:592`, `_names_a_line` at `:595`, `resolve_reference` at `:646`.

## The rule (verified behaviour)

A number after a work name is that work's own locator: verse number for the 26 numbered works,
section number for the 13 sectioned works, and a **line only when a line unit is explicit**. An
explicit singular line unit — வரி, அடி, line, any case, optionally after an ordinal, optionally
carrying one of the five curated case endings — forces a line lookup. Any *other* ending on a line
unit refuses the whole reference: no exact record, and the number is **not** re-read as a section.
Plural forms (வரிகள், அடிகள், lines) and plural counts (400 பாடல்கள், 1,000 poems) are never verse
numbers.

Verified with மதுரைக்காஞ்சி, whose section 1 covers lines 1–13 and section 5 covers lines 57–61:

| Query | Result |
|---|---|
| `மதுரைக்காஞ்சி 5` | section 5 → `maduraikanchi_005` |
| `மதுரைக்காஞ்சி 5-ஆம் பாடல்` | section 5 → `maduraikanchi_005` |
| `மதுரைக்காஞ்சி 5-ஆம் வரி` | line 5 → `maduraikanchi_001` |
| `மதுரைக்காஞ்சி 5 வரிகள்` | no reference (a count, not a locator) |
| `மதுரைக்காஞ்சி 5 வரியான பாடல்` | no reference |

---

## Item 1 — Accepted line-unit inflections

Every row currently resolves as a line: `மதுரைக்காஞ்சி 5 <form>` → line 5 → `maduraikanchi_001`,
`exact_match: true`. Accepted only because the ending is one of the five curated locator cases
**and** `tani_tamil.is_inflection` accepts it.

| # | Form | Why it needs linguistic confirmation | Decision | Comment |
|---|---|---|---|---|
| L-1 | வரியில் | locative — confirm natural for a line locator | | |
| L-2 | வரியின் | genitive — "of line 5" | | |
| L-3 | வரியை | accusative — "line 5" as object | | |
| L-4 | வரியால் | instrumental — "by line 5" | | |
| L-5 | வரிக்கு | dative — "to line 5" | | |
| L-6 | அடியில் | locative of அடி | | |
| L-7 | அடியின் | genitive of அடி | | |
| L-8 | அடியை | accusative of அடி | | |
| L-9 | அடியால் | instrumental of அடி | | |
| L-10 | அடிக்கு | dative of அடி | | |

## Item 2 — Endings currently refused

Every row currently produces **no reference at all**: `resolve_reference` returns `state='none'`
(the number is skipped, not re-read as section 5) and no work scope reaches retrieval.
`search_verses` returns `[]` for these exact strings, but `retrieve_passages` has no exact record to
place, so its BM25 stage runs **unscoped over the whole corpus**. A refused reference therefore does
**not** mean zero retrieval results — it can return passages from other works, every one marked
`exact_match: False` (verified: `மதுரைக்காஞ்சி 5 வரியான பாடல்` returned 8 passages, none exact — see
*Reproduce a row*).

The rows below ask only whether each ending should stay refused. The table does not claim the
reviewer should agree with the current refusal, and it makes no claim about what the ending means.

| # | Form | Question for the reviewer | Decision | Comment |
|---|---|---|---|---|
| R-1 | வரியான | `மதுரைக்காஞ்சி 5 வரியான பாடல்` is refused today. Should வரியான stay outside the locator set, or be accepted in contexts you will specify? | | |
| R-2 | வரியாக | `மதுரைக்காஞ்சி 5 வரியாக` is refused today. Should this ending locate a line in this product? | | |
| R-3 | வரியிடம் | `மதுரைக்காஞ்சி 5 வரியிடம்` is refused today. Does வரி take this ending at all, and if it does, should it locate a line? | | |
| R-4 | வரியும் | `மதுரைக்காஞ்சி 5 வரியும்` is refused today. Is the யும் reading intended to pick out line 5, or does it say something else about line 5 that this product should not answer with the line? | | |
| R-5 | வரியே | `மதுரைக்காஞ்சி 5 வரியே` is refused today. Same question as R-4 for the யே reading. | | |
| R-6 | வரியோடு | `மதுரைக்காஞ்சி 5 வரியோடு` is refused today. Should this ending locate line 5? | | |
| R-7 | வரியொடு | `மதுரைக்காஞ்சி 5 வரியொடு` is refused today. Same question as R-6 for the second written form. | | |

## Item 3 — Accusative written with -க்

The curated set in `poem_names.py` holds five case endings; the accusative written with the
euphonic -க் is not among them, so the resolver refuses rather than guessing. Both rows currently
produce no reference (`state='none'`). Whether that written form should be accepted is the question
below; the code takes no position on it.

| # | Form | Question for the reviewer | Decision | Comment |
|---|---|---|---|---|
| S-1 | வரியைக் | same case as L-3 (யை) with -க் added; currently no reference. Should it be an accepted locator? | | |
| S-2 | அடியைக் | same question as S-1 for அடி | | |

## Item 4 — Ablative form

Currently produces no reference.

| # | Form | Question for the reviewer | Decision | Comment |
|---|---|---|---|---|
| A-1 | வரியிலிருந்து | `மதுரைக்காஞ்சி 5 வரியிலிருந்து` is refused today. Is "from line 5" a locator this product should answer — for instance as the start of a range — or should it stay refused? | | |

## Item 5 — Units and ordinal markers

| # | Form | Current implementation behaviour | Question for the reviewer | Decision | Comment |
|---|---|---|---|---|---|
| U-1 | வரி (unit) | `மதுரைக்காஞ்சி 5 வரி` → line 5 | Is வரி the register this product should use for "line"? | | |
| U-2 | அடி (unit) | `மதுரைக்காஞ்சி 5 அடி` → line 5; with a work name adjacent the unit wins, so `மதுரைக்காஞ்சி 5 அடி உயரம்` also reads as line 5 | Is அடி acceptable as the line unit here, given it is also used for "foot/measure"? | | |
| U-3 | ஆம் | `5-ஆம் வரி`, `5ஆம் வரி`, `5 ஆம் வரி` → line 5 | The resolver accepts three written forms (hyphen, joined, spaced). Are all three acceptable in this product, or should some be refused? | | |
| U-4 | ஆவது | `5-ஆவது வரி` → line 5 | Should ஆவது be accepted as an ordinal here? | | |
| U-5 | வது | `5 வது வரி` → line 5 | Should வது (ஆம் without the initial ஆ) be accepted in this product? | | |
| U-6 | எண் (after the number) | `மதுரைக்காஞ்சி 5 எண் வரி` → line 5; எண் is skipped between the number and the unit, the same way an ordinal is | Should எண் be accepted between the number and the unit? | | |

Not line units, for contrast: `5-ஆம் பாடல்` and bare `5` are the *record* (section 5 on an idyll);
plural `வரிகள்` / `அடிகள்` currently produce no reference. `எண்` **before** the number stays a
filler, matching the existing house usage of எண் as "number" (`agents/avai/instructions.py`: "பாடல்
எண்", "அடையாள எண்"): `மதுரைக்காஞ்சி எண் 5` → section 5.

Context, verified: on a verse-numbered work (குறுந்தொகை, நற்றிணை …) a line unit is accepted but
**cannot be located**, because those works store no line ranges; no exact record is returned and
retrieval stays inside the named work. Whether "குறுந்தொகை 100-ஆம் வரி" should mean *line 5 of poem
100* is a product decision, not a spelling one — it is kept separate, in *Product question* below.

---

## Item 6a — The 20 written-out consonant-final work-name spellings

Every row currently resolves the work name inside a verse reference (e.g. `புறநானூற்றில் 1-ஆம்
பாடல்`). Written out because no table here encodes the final-உ / final-ம் sandhi they need. New in
PR #221; the 18 nominative names are not under review. For பதிற்றுப்பத்து (N-11, N-12) the work's
numbering begins at 11 — its stored ids run `pathitrupathu_11` to `pathitrupathu_90` — so the
smallest reference that resolves is `பதிற்றுப்பத்தில் 11-ஆம் பாடல்`. A smaller number still parses
as a reference but names no record.

| # | Form | Work | Decision | Comment |
|---|---|---|---|---|
| N-1 | புறநானூற்றில் | புறநானூறு | | |
| N-2 | புறநானூற்றை | புறநானூறு | | |
| N-3 | புறநானூற்றின் | புறநானூறு | | |
| N-4 | புறநானூற்றால் | புறநானூறு | | |
| N-5 | அகநானூற்றில் | அகநானூறு | | |
| N-6 | அகநானூற்றை | அகநானூறு | | |
| N-7 | அகநானூற்றின் | அகநானூறு | | |
| N-8 | ஐங்குறுநூற்றில் | ஐங்குறுநூறு | | |
| N-9 | ஐங்குறுநூற்றை | ஐங்குறுநூறு | | |
| N-10 | ஐங்குறுநூற்றின் | ஐங்குறுநூறு | | |
| N-11 | பதிற்றுப்பத்தில் | பதிற்றுப்பத்து | | |
| N-12 | பதிற்றுப்பத்தை | பதிற்றுப்பத்து | | |
| N-13 | முல்லைப்பாட்டில் | முல்லைப்பாட்டு | | |
| N-14 | முல்லைப்பாட்டை | முல்லைப்பாட்டு | | |
| N-15 | குறிஞ்சிப்பாட்டில் | குறிஞ்சிப்பாட்டு | | |
| N-16 | குறிஞ்சிப்பாட்டை | குறிஞ்சிப்பாட்டு | | |
| N-17 | பரிபாடலில் | பரிபாடல் | | |
| N-18 | பரிபாடலை | பரிபாடல் | | |
| N-19 | மலைபடுகடாத்தில் | மலைபடுகடாம் | | |
| N-20 | மலைபடுகடாத்தை | மலைபடுகடாம் | | |

N-19/N-20 use the final -ம் → -த்த் link; confirm that is the normal written form.

Two asymmetries to rule on while here:

- **Instrumental is missing for three works.** புறநானூறு has ற்றால் (N-4); அகநானூறு and ஐங்குறுநூறு
  have no equivalent, so `அகநானூற்றால்` / `ஐங்குறுநூற்றால்` do not resolve. Add them for uniformity,
  or leave them out?
- **Final-உ dative, sociative and ablative are absent by design** — `புறநானூற்றுக்கு`,
  `புறநானூற்றோடு`, `புறநானூற்றிலிருந்து` do not resolve; the code comment says they wait for exact
  spellings from a native reviewer. Supply them (or reject them) here. The same question for the
  ten gliding-name stems is Q-5.

## Item 6b — The 50 generated gliding spellings

For each ை/ி-final stem the five locator endings யில் · யின் · யை · யால் · க்கு are appended after
the ய் glide (e.g. குறுந்தொகை → குறுந்தொகையில், குறுந்தொகைக்கு). All 50 currently resolve. One
decision per stem is enough unless a specific form is wrong; full spellings are in
`agents/avai/poem_names.py:178-184`.

| # | Work (stem) | Decision | Comment |
|---|---|---|---|
| N-21 | குறுந்தொகை | | |
| N-22 | நற்றிணை | | |
| N-23 | கலித்தொகை | | |
| N-24 | மதுரைக்காஞ்சி | | |
| N-25 | நெடுநல்வாடை | | |
| N-26 | பட்டினப்பாலை | | |
| N-27 | பொருநராற்றுப்படை | | |
| N-28 | சிறுபாணாற்றுப்படை | | |
| N-29 | பெரும்பாணாற்றுப்படை | | |
| N-30 | திருமுருகாற்றுப்படை | | |

Sociative and ablative forms of these ten stems are **not** in the table and do not resolve; that
question is Q-5, not a per-stem decision here.

## Item 7 — Questions added after the read-only audit

Six questions the packet did not previously ask. Each was re-tested at `00cd00d1`; each shows the
exact phrase, what the code does today, and the decision being asked for. None of them prescribes an
answer.

### Q-1 — Unit written before the number

| Phrase | Current implementation behaviour |
|---|---|
| `மதுரைக்காஞ்சி வரி 5` | `WorkReference(work_id='maduraikanchi', number=5, scheme='line_range')` → `maduraikanchi_001`, `exact_match: true` |
| `மதுரைக்காஞ்சி அடி 5` | same as the row above |

A unit token immediately before the number is treated as naming a line, the same as a unit after it.
Should this order be a locator in this product?

| Decision | Comment |
|---|---|
| | |

### Q-2 — Ordinal combined with a case ending

| Phrase | Current implementation behaviour |
|---|---|
| `மதுரைக்காஞ்சி 5-ஆம் வரியில்` | line 5 → `maduraikanchi_001`, `exact_match: true` |
| `மதுரைக்காஞ்சி 5-ஆம் அடியை` | line 5 → `maduraikanchi_001`, `exact_match: true` |

An ordinal followed by one of the five curated endings is accepted as one locator. Should that
combination be accepted?

| Decision | Comment |
|---|---|
| | |

### Q-3 — Case-marked work name with a line unit

| Phrase | Current implementation behaviour |
|---|---|
| `முல்லைப்பாட்டில் 5-ஆம் வரி` | line 5 → `mullaippattu_01`, `exact_match: true` |
| `முல்லைப்பாட்டு 5-ஆம் வரி` | same record as the row above |

The case-marked work name (N-13) and the line unit resolve together. The exact record comes first
with `exact_match: true`; any remaining retrieval slots are filled by non-exact matches, which may
come from other works. Is a case-marked work name with an explicit line unit acceptable?

| Decision | Comment |
|---|---|
| | |

### Q-4 — Do the refused endings apply to both வரி and அடி?

| Phrase pair | Current implementation behaviour |
|---|---|
| `மதுரைக்காஞ்சி 5 வரியான` / `மதுரைக்காஞ்சி 5 அடியான` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியாக` / `மதுரைக்காஞ்சி 5 அடியாக` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியிடம்` / `மதுரைக்காஞ்சி 5 அடியிடம்` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியும்` / `மதுரைக்காஞ்சி 5 அடியும்` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியே` / `மதுரைக்காஞ்சி 5 அடியே` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியோடு` / `மதுரைக்காஞ்சி 5 அடியோடு` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியொடு` / `மதுரைக்காஞ்சி 5 அடியொடு` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியைக்` / `மதுரைக்காஞ்சி 5 அடியைக்` | both `state='none'` |
| `மதுரைக்காஞ்சி 5 வரியிலிருந்து` / `மதுரைக்காஞ்சி 5 அடியிலிருந்து` | both `state='none'` |

The resolver treats the two units symmetrically today: an ending refused for வரி is refused for அடி
as well. Should that symmetry hold for every ending, or do any of them behave differently for அடி?

| Decision | Comment |
|---|---|
| | |

### Q-5 — Sociative and ablative for the ten gliding-name stems

| Phrase | Current implementation behaviour |
|---|---|
| `குறுந்தொகையோடு 5` | `state='none'` |
| `குறுந்தொகையொடு 5` | `state='none'` |
| `குறுந்தொகையிலிருந்து 5` | `state='none'` |
| same three endings on the other nine stems | all `state='none'` |

All 30 tested forms were refused: the three endings, on each of குறுந்தொகை, நற்றிணை, கலித்தொகை,
மதுரைக்காஞ்சி, நெடுநல்வாடை, பட்டினப்பாலை, பொருநராற்றுப்படை, சிறுபாணாற்றுப்படை,
பெரும்பாணாற்றுப்படை and திருமுருகாற்றுப்படை. Should any of these forms resolve, and if so with
which spelling?

| Decision | Comment |
|---|---|
| | |

### Q-6 — Accusative sandhi on the work name

| Phrase | Current implementation behaviour |
|---|---|
| `குறுந்தொகையைக் 5-ஆம் வரி` | `state='none'` — the work name is not matched, so no reference at all |
| `புறநானூற்றைக் 5-ஆம் வரி` | `state='none'` as the row above |

Neither accusative-with-க form is in the work-name tables (compare N-2 `புறநானூற்றை` and the 50
gliding spellings). Should the -க் spellings be accepted for work names, and if so for which works?
This is the work-name counterpart of S-1/S-2, which ask the same about a line unit.

| Decision | Comment |
|---|---|
| | |

---

## Item 8 — Year and edition nouns (added in round 2)

`நற்றிணை 2019 பதிப்பு` resolved as **verse 2019** of நற்றிணை, which does not exist, and the
"empty rather than a different poem" rule then emptied the tool. A number followed by a year/edition
noun now contributes no reference at all, so the ask falls through to ordinary retrieval.

The vocabulary is `_EDITION_YEAR_STEMS` (`poem_names.py:548`), matched as **stems** because Tamil
infects the noun, and the ordinal between the number and the noun is skipped the same way the line-unit
rule skips it:

| Row | Phrase | Code says | Decision | Comment |
|---|---|---|---|---|
| Y-1 | `நற்றிணை 2019 பதிப்பு` (பதிப்பு / பதிப்புகள் / பதிப்பின் / பதிப்பாக) | no reference — a date, not a locator | | |
| Y-2 | `நற்றிணை 2019-ஆம் ஆண்டு` (ஆண்டு / ஆண்டில் / ஆண்டின்) | no reference — the ordinal is skipped | | |
| Y-3 | `நற்றிணை 2019 ஆம் ஆண்டு` · `2019ஆம் ஆண்டு` | no reference | | |
| Y-4 | `2019 edition` · `2019 editions` · `2019 year` | no reference | | |
| Y-5 | `நற்றிணை 2019-ஆம் ஆண்டுப் பதிப்பு` | no reference — stem matches both nouns | | |
| Y-6 | `நற்றிணை 2019` (bare number, no year noun) | **still resolves as verse 2019** — stated limitation, because a resolver without context cannot tell a year from a locator | | |
| Y-7 | `குறுந்தொகை 100-ஆம் பாடல்` · `குறுந்தொகை 5-ஆம் வரி` | unchanged — the ordinal skip does not touch a verse or line locator | | |

Two questions for the reviewer:

- Are these four stems the right ones for this product ("பதிப்பு", "ஆண்டு", "edition", "year"), or is
  something missing that a Tamil reader would write for "published in…"?
- Y-6 is a deliberate limitation rather than a decision. If a bare year should be refused too, it needs
  a context rule this packet does not propose.

---

## What the automated tests do, and do not, prove

- They prove the resolver behaves as the tables say, for the exact strings tested.
- They do **not** judge whether a spelling is correct, natural, or current Tamil. Any string added
  to these tables keeps the suite green — including a wrong one. Green CI is not approval.

## Reproduce a row

From the repository root:

```bash
cd agents
python -c "import sys; sys.path.insert(0, '.'); from avai.poem_names import resolve_reference; print(resolve_reference('மதுரைக்காஞ்சி 5 வரியில்'))"
python -c "import sys; sys.path.insert(0, '.'); from avai.poem_names import resolve_reference; print(resolve_reference('மதுரைக்காஞ்சி 5 வரியான பாடல்'))"
python -c "import sys; sys.path.insert(0, '.'); from avai.tools.retrieval import retrieve_passages; r = retrieve_passages('மதுரைக்காஞ்சி 5 வரியான பாடல்'); print(len(r), sum(1 for p in r if p['exact_match']))"
python -m pytest avai/tests/test_poem_names.py -q
```

Expected first output: `ReferenceResolution(state='resolved', references=(WorkReference(work_id='maduraikanchi', number=5, scheme='line_range'),))`.
Expected second output: `ReferenceResolution(state='none', references=())`. Expected third output:
`8 0` — eight non-exact passages, none of them an exact match for the refused reference.

## Product question — a line inside a verse-numbered poem

This section is **not** part of the linguistic sign-off. It records one product decision that the
spelling tables cannot settle.

On a verse-numbered work (குறுந்தொகை, நற்றிணை …) a line unit is accepted but cannot be located,
because those works store no line ranges: no exact record is returned and retrieval stays inside the
named work. Whether "குறுந்தொகை 100-ஆம் வரி" should mean *line 5 of poem 100* is a product decision,
not a spelling one. Flag it if the current silence is wrong; answering it changes what the resolver
looks up, not how Tamil is spelled.

| Question | Decision | Comment |
|---|---|---|
| Should a line inside a verse-numbered poem resolve, and if so to what? | | |

## Sign-off

| Field | Value |
|---|---|
| Reviewer | |
| Signed | |
| Rows reviewed | |
| Rows to change in a follow-up PR | |
| Notes | |

Signing the rows above records a linguistic decision on the spellings in this packet. It does
**not** answer the product question about resolving a line inside a verse-numbered poem (see
*Product question* above), which stays open after this packet is signed.

Until `Reviewer` and `Signed` are filled this packet is unsigned and no release may claim native
Tamil approval for these spellings. This packet is listed in
[`native-review.md`](native-review.md); filling its rows is the change that signs them.
