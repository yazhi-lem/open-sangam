# அவை — claim-level Tamil judgement review packet (PR #220)

Status: provisional — **unsigned**, indexed in [`native-review.md`](native-review.md)
Expires: 2027-03-31
Owner: open-sangam maintainers
Reviewer: (unfilled)
Scope: the Tamil phrasings the claim-level guards in `agents/avai/citation_validator.py` accept or reject, plus the
one new Tamil instruction sentence in `agents/avai/instructions.py` (rule 4)
Verified: 2026-12-15 against `ef6dc7be` (PR #220)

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
request marker follows (`பற்றி`, `குறித்து`, `விளக்க`, `விவரி`, `சொல்`, `எழுத`, `தருக`, `கூறுக`, `கூறு`).

An **assertion evidence** verb wins over the request lookahead, because word order alone decided the verdict before:
`…திணை கூறுகிறது` is an assertion even though `கூறுக` reads like a request marker.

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

Assertion-evidence vocabulary: `கூறுகிறது`, `கூறுகின்றது`, `கூறியது`, `கூறும்`, `குறிப்பிடுகிறது`,
`குறிப்பிடுகின்றது`, `குறிப்பிடும்`, `விளக்குகிறது`, `விவரிக்கிறது`, `சொல்கிறது`.

The decision has two parts, and both are clause-local (the text after the phrase, stopping at `;` `.` `!`
`?` `—`):

- a **request** only when the phrase hands over to the marker directly — the case suffix (at most three code
  points) and one space, as in `…திணை பற்றிக் கூறுக` or `…திணையை விளக்குக`;
- **assertion evidence** (`கூறுகிறது`, `குறிப்பிடுகிறது`, …) anywhere in the phrase's own clause wins, so word
  order cannot decide the verdict;
- a marker behind another word (`…திணை என்பதை விளக்குக`) or in a different clause keeps the classification
  reading — the conservative abstention accepted in review.

| Row | Phrasing | Code says | Decision | Comment |
|---|---|---|---|---|
| A-10 | `இப்பாடலில் மழை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக` | request — delivered (the verb is another clause) | | |
| A-11 | `இப்பாடல் முல்லை திணை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக` | classification (the evidence is in the same clause) | | |
| A-12 | `இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது என்பதை விளக்குக` | classification — abstains (the assertion precedes the request) | | |

## 2. Tiṇai vocabulary coverage (V-rows)

The guard's vocabulary is the five **akam** names only:

| Row | Question | Code says | Decision | Comment |
|---|---|---|---|---|
| V-1 | `குறிஞ்சி முல்லை மருதம் நெய்தல் பாலை` are the only classification terms | yes — akam only | | |
| V-2 | `வெட்சி வஞ்சி உழிஞை தும்பை வாகை` (puram) are **not** caught | yes — known gap, pinned by a test | | |
| V-3 | Should the puram names be added? If yes, cite the Tolkappiyam passage for the five-fold puram scheme | not in this PR | | |

## 3. Poet attribution vocabulary (P-rows)

A claim is treated as an **attribution** when an attribution verb (`பாடியவர்`, `பாடிய`, `ஆசிரியர்`, `புலவர்`) is
followed by a token that is not a question word (`யார`, `எவர`), not a meta noun (`பாடல்`, `செய்யுள்`, `திணை`, …)
and not a postposition/copula prefix (`பற்றி`, `குறித்து`, `என்ப`, `ஆகும்`, `உள்ள`, `தெரிய`).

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
