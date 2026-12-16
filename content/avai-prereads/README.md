# அவை முன்வாசிப்புகள் — Avai pre-reads

Short readings for the சங்க நூலகம் section of the அவை app (`/avai`,
below the மண்டபம்). Valav's plan (2026-12-16): **one new pre-read every
three days.**

Each `*.md` file here (except this README) is one pre-read, in Tamil only.
`frontend/scripts/build-prereads.mjs` turns them into
`frontend/src/data/avaiPrereads.generated.json` on `npm run dev` / `npm run
build` (or `npm run prereads`). Do not edit the JSON by hand.

## Scheduling

Write ahead. A pre-read whose `date` is in the future is built into the app
but **not shown until that day** (the app compares with the reader's date),
and home shows when the next one is due. So a queue of dated files publishes
itself every three days without a redeploy.

`npm run prereads:new -- <slug>` creates the next file with the date set three
days after the last one. `avaiPrereads.test.js` fails if two pre-reads share a
date, if the gap between two is not three days, or if visible text carries
Latin letters.

Because the JSON is in the app bundle, a scheduled pre-read can be read in the
source before its day. Do not queue anything that must stay private.

## Front matter

```yaml
---
title: "…"                 # Tamil
slug: my-slug               # Latin, for the URL only; never shown
date: 2026-12-16
room: puram                 # agam | puram — which room it belongs to
verses: [purananooru_192]   # corpus ids; shown as Tamil chips that open the reader
summary: "…"               # one Tamil line for the card
minutes: 3                  # reading time
reviewed: false             # true once the native reviewer signs it
---
```

The body is Markdown: `##` headings, `>` for verse lines, lists. No links and
no Latin text: verses are cited through `verses`, which the app renders as
chips into the reader.

## Review

Every pre-read is a draft until `reviewed: true`. They are listed for the
native reviewer with the rest of the app's Tamil in
`docs/avai/TAMIL_REVIEW.md` § Pre-reads.
