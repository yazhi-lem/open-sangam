# Reader — native review of the glossary empty state

Status: **unsigned** · Owner: valav-lem · Reviewer: _(named native reviewer)_ · Opened: 2026-12-20
Scope: the reader's user-visible Tamil strings that were added without a native
sign-off, starting with the glossary empty state from #153/#260.

## Why this file exists

`AGENTS.md` hard rule 4: a native speaker reviews user-visible Tamil. #260
replaced the bare `—` in the reader's glossary list with a named empty state in
both languages, and the review of that PR raised a BLOCK because the new Tamil
string had no reviewer. Code cannot sign it; this is the row a reviewer fills.

## Strings awaiting sign-off

| # | String | File | Where it shows | Reviewer | Signed |
|---|---|---|---|---|---|
| 1 | `சொற்பொருள் இன்னும் இல்லை` | [`frontend/src/data/readerLayers.js`](../frontend/src/data/readerLayers.js) (`glossaryEntryText`) | Reader → சொல்லகராதி list, a word with no stored gloss/etymology/root/urichol (#260) | | |
| 2 | `இந்தச் சொல்லுக்கு இன்னும் சொற்பொருள் பதிவு இல்லை. பதிவுகள் அறிஞர் சரிபார்ப்புக்குப் பின் சேர்க்கப்படும்.` | [`frontend/src/components/reader/WordGlossary.jsx`](../frontend/src/components/reader/WordGlossary.jsx) | Click-to-define sheet, word with no stored gloss | | |

Row 2 predates #260 and is marked a draft in its component's file header; it is
listed here because it is the same empty state and signs in the same sitting.

## Sign-off

One named reviewer fills `Reviewer:` (a person's name) and `Signed:` (a real
`YYYY-MM-DD` date) in each row above. Until then the Tamil is a draft, as
`WordGlossary.jsx` already says in its header comment.

Reviewer: ____________________  Signed: __________
