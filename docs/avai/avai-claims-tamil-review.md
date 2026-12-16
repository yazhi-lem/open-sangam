# அவை — claim-level Tamil judgement review packet (PR #220)

Status: provisional — **unsigned**, indexed in [`native-review.md`](native-review.md)
Expires: 2027-03-31
Owner: open-sangam maintainers
Reviewer: (unfilled)
Scope: the Tamil phrasings the claim-level guards in `agents/avai/citation_validator.py` accept or reject, plus the
one new Tamil instruction sentence in `agents/avai/instructions.py` (rule 4)
Verified: 2026-12-15 against `d8fde7e1` (PR #220)

## What this file is for

PR #220 added claim-level guards that read Tamil *wording*, not just the corpus: a claim that classifies a poem's
tiṇai, or names its author, is rejected when the cited record does not support it. Deciding which phrasing counts as
an assertion and which as a request is a Tamil judgement call written by developers. This packet lists every such
decision in one place, so a native Tamil literary/language reviewer can accept, reject, or send each back.

It is **not** a sign-off and it is **not** a gate. Nothing here is approved, and green tests are not linguistic
approval — they only prove the code does what these tables say.

## How to record a decision

Fill **Decision** (`Accept` / `Reject` / `Needs discussion`) and **Comment** per row, then sign at the bottom. A
decision that changes the accepted set is a follow-up code change in its own PR — do not edit the tables to match
what you wish the code did.

## 1. Tiṇai assertion vocabulary (A-rows)

A claim is treated as a tiṇai **classification** when it says `<tiṇai> திணை` (with at most the case suffix `த்`/`ப்`
between) or `திணை: <tiṇai>`. It is treated as a **request about the concept** — and therefore delivered — when a
request marker follows (`பற்றி`, `குறித்து`, `விளக்க`, `விவரி`, `சொல்`, `எழுத`, `தருக`, `கூறுக`, `கூறுங்கள்`).

The request vocabulary is **imperative-only**. Two consequences, both deliberate:

- the bare stem `கூறு` is **not** a request marker any more — it also reads as the noun "part", and it matched
  inside finite verbs;
- `கூறுக` and `தருக` only count when they end their word, so `…திணை கூறுகிறது` / `கூறுகின்றன` cannot be read as a
  request.

A request phrased with the bare stem therefore abstains. That is the conservative direction the review asked for: an
assertion read as a request ships a false answer, a request read as an assertion only abstains.

An **assertion evidence** verb wins over the request lookahead, because word order alone decided the verdict before:
`…திணை கூறுகிறது` is an assertion even though it contains `கூறுக`.

| Row | Phrasing | Code says | Decision | Comment |
|---|---|---|---|---|
| A-1 | `இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது` | classification | | |
| A-2 | `இப்பாடல் குறிஞ்சி திணை` | classification | | |
| A-3 | `இதன் திணை: குறிஞ்சி` | classification | | |
| A-4 | `இப்பாடல் குறிஞ்சி திணை பற்றிக் கூறுக` | request — delivered | | |
| A-5 | `…திணையை விளக்குக` | request — delivered | | |
| A-6 | `இப்பாடல் முல்லை திணை கூறுகிறது` | classification (assertion evidence) | | |
| A-7 | `இப்பாடல் முல்லை திணை எனக் கூறுகிறது` | classification (assertion evidence) | | |
| A-8 | `…திணையைச் சேர்ந்ததா` (a question form) | classification — rejected | | |
| A-9 | `குறிஞ்சி திணை என்பதை விளக்குக` | classification — abstains (a word sits between the phrase and the request marker) | | |

Assertion-evidence vocabulary — a **root plus a finite ending**, so every person, number and tense is covered:

- roots: `கூறு-`, `குறிப்பிடு-`, `விளக்கு-`, `விவரி-`, `சொல-`, `தருக-`, `எழுத-`
- endings: `கிற`, `கின்ற`, `ிய`, `ன`, `ின`, `ும்`, `ுவ`, `ப்பட்ட`, `த்த`, `ந்த`, `ப்ப`, `க்`, `த்`

The previous list enumerated singular forms only, so the plural `கூறுகின்றன` fell through to the request lookahead
and a *contradicted* classification shipped as a delivered answer. Rows A-13…A-15 are that fix.

| Row | Phrasing | Code says | Decision | Comment |
|---|---|---|---|---|
| A-10 | `இப்பாடலில் மழை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக` | request — delivered (the verb is another clause) | | |
| A-11 | `இப்பாடல் முல்லை திணை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக` | classification (the evidence is in the same clause) | | |
| A-12 | `இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது என்பதை விளக்குக` | classification — abstains (the assertion precedes the request) | | |
| A-13 | `இப்பாடல் முல்லை திணை கூறுகின்றன` | classification (plural evidence) — abstains | | |
| A-14 | `இப்பாடல் முல்லை திணை கூறுகின்றார்` | classification (plural evidence) — abstains | | |
| A-15 | `இப்பாடல் முல்லை திணை கூறினார்` | classification (past evidence) — abstains | | |
| A-16 | `இப்பாடல் முல்லை திணை கூறு` | classification — abstains (the bare stem is not a request marker) | | |
| A-17 | `இப்பாடல் முல்லை திணை கூறுங்கள்` | request — delivered | | |

## 2. Tiṇai vocabulary coverage (V-rows)

The guard's vocabulary is the five **akam** names only:

| Row | Question | Code says | Decision | Comment |
|---|---|---|---|---|
| V-1 | `குறிஞ்சி முல்லை மருதம் நெய்தல் பாலை` are the only classification terms | yes — akam only | | |
| V-2 | `வெட்சி வஞ்சி உழிஞை தும்பை வாகை` (puram) are **not** caught | yes — known gap, pinned by a test | | |
| V-3 | Should the puram names be added? If yes, cite the Tolkappiyam passage for the five-fold puram scheme | not in this PR | | |

## 3. Poet attribution vocabulary (P-rows)

There are two decisions, and only one of them needs the name.

**Contradiction** — the cited record *does* name a poet (`kurunthokai_100` → `கபிலர்`). The claim's name is
compared with the corpus, so a name is read out of **both** word orders:

- verb-first — an attribution verb (`பாடியவர்`, `பாடிய`, `ஆசிரியர்`, `புலவர்`) followed by a token that is not a
  question word (`யார`, `எவர`), not a meta noun (`பாடல்`, `செய்யுள்`, `திணை`, …) and not a postposition/copula
  prefix (`பற்றி`, `குறித்து`, `என்ப`, `ஆகும்`, `உள்ள`, `தெரிய`); **one copula token is allowed between the verb and
  the name** (`…பாடியவர் என்பவர் <name> ஆவார்`, `…பாடியவர் யாரெனில் <name>`);
- name-first — `<name>` immediately before `பாடியது` / `பாடினார்` / `பாடியுள்ளார்` / `பாடியவர்`, where a token
  ending in an object, genitive or adverbial case suffix (`ை`, `ைப்`, `ின்`, `ால்`, `து`, …) or a pronoun
  (`இவர்`, `அவர்`, `இது`, …) is not a name.

A claim that names nobody (`…பாடிய புலவரின் கருத்து`, `…ஆசிரியர் குறிப்பு தெரியவில்லை`) is not a contradiction and is
left to generic grounding.

**Unsupported** — the cited record names *no* poet (`poet: null`; all 400 Purananooru records). The name is not
needed here: *any* authorship wording is unsupported. The guard is therefore a **presence test**, so word order and
copulas cannot decide it, and it exempts the three phrasings that are not attributions:

- a **question** — `யார்`, with its case suffixes (`யாரால்`, `யாரை`, `யாருடைய`);
- a **request** — `…புலவர் பற்றிக் கூறுக`, `…பாடியவர் யாரெனக் கூறுக`;
- an **admission** — `தெரியவில்லை`, `அறியப்படவில்லை`, `தெரியாது`.

`யாரெனில்` / `யாரென` ("if you ask who…") is deliberately **not** a question: it introduces a name, and treating it
as a question is how a fabricated attribution was laundered.

| Row | Phrasing | Code says | Decision | Comment |
|---|---|---|---|---|
| P-1 | `இப்பாடலைப் பாடியவர் பாரதம் பாடிய பெருந்தேவனார்` | attribution — rejected when the record has no poet | | |
| P-2 | `இதைப் பாடியவர் மதுரைக் கணக்காயனார்` | attribution | | |
| P-3 | `இப்பாடலைப் பாடியவர் யார்?` | question — not an attribution | | |
| P-4 | `இப்பாடலைப் பாடிய புலவர் தெரியவில்லை` | admission — not an attribution | | |
| P-5 | `சங்கப் புலவர் பற்றிக் கூறுக` | not an attribution | | |
| P-6 | `இப்பாடல் புலவர் பெருந்தேவனார் பாடியது` | attribution | | |
| P-7 | `இதைப் பாடியவர் மதுரைக் கணக்காயனார்` where the corpus records `கபிலர்` | contradiction — rejected (the corpus records a different author) | | |
| P-8 | `இதைப் பாடியவர் பரணனார்` where the corpus records `பரணர்` | accepted — an honorific variant sharing the name stem | | |
| P-9 | `கபிலர் பாடிய குறுந்தொகை 100` | not an attribution — a work name is not an author | | |
| P-10 | `கபிலர் பாடிய பாடல்களில் …` / `…பாடிய செய்யுட்களில் …` | not an attribution — an inflected object is not an author (stems `பாடல`, `செய்யுட`, `திணைய`, `வரிக`, `புலவர`, `ஆசிரியர` are matched, not a list of forms) | | |
| P-11 | `இதை மதுரைக் கணக்காயனார் பாடியது` (name first) | attribution — rejected when the record has no poet | | |
| P-12 | `இதை மதுரைக் கணக்காயனார் பாடியுள்ளார்` | attribution — rejected when the record has no poet | | |
| P-13 | `இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்` (copula) | attribution — rejected when the record has no poet | | |
| P-14 | `இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்` (`யாரெனில்`, not a question) | attribution — rejected when the record has no poet | | |
| P-15 | `இதைப் பாடியவர் யாரெனக் கூறுக` (a request) | not an attribution — delivered | | |
| P-16 | `இப்பாடலைப் பாடியவர் பெயர் தெரியவில்லை` (an admission) | not an attribution — delivered | | |
| P-17 | `இதை மதுரைக் கணக்காயனார் பாடியது` where the corpus records `கபிலர்` | contradiction — rejected (name-first) | | |
| P-18 | `இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்` where the corpus records `கபிலர்` | contradiction — rejected (copula slot skipped) | | |
| P-19 | `இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்` where the corpus records `கபிலர்` | contradiction — rejected (`யாரெனில்` is not a question) | | |
| P-20 | `இப்பாடலைப் பாடிய புலவரின் கருத்து இது` where the corpus records `கபிலர்` | not an attribution — names nobody, delivered | | |
| P-21 | `கபிலர் பாடியது` where the corpus records `கபிலர்` | accepted — the corpus author, name-first | | |

## 4. Instruction copy (I-rows)

`agents/avai/instructions.py` rule 4 is new Tamil copy the model sees (not shown to users, but it changes what a
Tamil user is allowed to read). It states that a footnote definition carries a verse id only.

| Row | Copy | Decision | Comment |
|---|---|---|---|
| I-1 | `அடிக்குறிப்பு வரையறையில் ([^1]: kurunthokai_100) பாடல் அடையாள எண் மட்டுமே இருக்க வேண்டும்; அதன் பின்னால் விளக்க உரை எழுதக் கூடாது. விளக்கம் தேவைப்பட்டால் அதை விடையின் மையப் பகுதியில் மேற்கோளுடன் எழுத வேண்டும்.` | | |

## Sign-off

| Field | Value |
|---|---|
| Reviewer | |
| Signed | |
| Commit reviewed | |

Until those fields are filled this packet is unsigned and no release may claim native Tamil approval for these
rules. This packet is listed in [`native-review.md`](native-review.md); filling its rows is the change that signs
them.
