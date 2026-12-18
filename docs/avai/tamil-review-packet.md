# அவை — the app-copy review packet (#214)

**Status: ready to review, unsigned** · **Owner: #214** · **Reviewer: named native reader** · **Batch: 270 live rows**
**Scope:** how to review and sign the அவை app's Tamil copy in one sitting. The copy itself is in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md); the data rows, the lexicon, the gate reasons and the model answers are other threads in [`native-review.md`](native-review.md) and are out of scope here.
**Verified:** 2026-12-18 against `2b3f6a90`; every count below is derived from the tables in `TAMIL_REVIEW.md` on that tree.

This packet exists because a reviewer opening a 272-row worksheet has no plan. It
gives the order, the time, the rubric, and the four questions that actually need a
decision. It does not sign anything: only the named reader can do that, by filling
`Reviewer:` and `Signed:` in the worksheet.

## The four passes, in risk order

Read in this order, not row order. If the sitting is cut short, the copy that
matters most has already been read.

| Pass | What it is | Rows | Live | Est. |
|---|---|---|---|---|
| **1. When nothing works** | launcher block, முப்பால் verdict labels, roster states, `AVAI_FALLBACK_STRINGS` (offline/error/steps), page title — 6 of these are developer-only, marked in the worksheet's Concern column | 179–217 | 39 | 25 min |
| **2. The first minute, and the question** | onboarding, intro, ask, discuss, route labels | 13–28, 29–60, 70–81, 82–103, 172–178 | 89 | 45 min |
| **3. Names and labels** | app name, tabs, home, records, council roles, topic groups, stage and rejection labels | 1–12, 61–69, 104–131, 132–171 | 87 | 40 min |
| **4. Lore and flavour** | modes, மண்டபம், ஔவை உலகம் zones, சங்க அறிவு நூலகம் pre-reads | 218–272 | 55 | 45 min |

Totals: 272 numbered rows, **270 live** — rows 8 and 9 are marked `(removed)` and
need no review. A reader at a comfortable pace finishes in about **2.5 hours**;
the estimate is elapsed reading time, not a target to beat.

Why that order: a reader who meets a backend error, an empty answer or a silence
is the reader who is about to lose trust, and that copy is also the least
reviewed — it is written by a developer in a hurry, it is bilingual, and it names
internal paths (below). The lore is the copy that is read for pleasure and can
survive a second sitting.

## The four decisions this review actually has to make

Derived by counting the worksheet, so they are not invented:

1. **English inside Tamil copy — 14 rows.** `COPY.ta.title` is
   `அவை – சங்க இலக்கிய AI` (row 181). The fallback block is bilingual by
   construction, and split by audience — five rows are what a **deployed visitor**
   sees (`சேவையகப் பிழை • Backend Error (HTTP {status})` 203, 204, 205,
   `புலவர்கள் இப்போது ஓய்வில் உள்ளனர் • The poets are resting` 212, 213), and six
   are **developer-only**, rendered under `import.meta.env.DEV` (206–211).
   Decide per row: keep the English half (it helps whoever runs the backend),
   keep it as an expandable secondary line, or drop it — the app is Tamil-only,
   and a visitor who cannot act on "backend" gets nothing from the word. The
   developer-only half can stay technical; that is a different reader.
   Also: `(.md)`, `(.json)`, `(.bib)` (113–115), `Enter`/`Shift + Enter` (190).
2. **Internal paths — 2 rows, both developer-only.** Row 209 says to run
   something `from the agents/ directory`, 210 names `./start_open_sangam.sh`.
   No deployed visitor sees them (`import.meta.env.DEV`), so this is a low-stakes
   call: keep them for whoever runs the backend, or move them to a docs line.
   Worth knowing before you spend judgment on them, which is why they are listed
   as a decision and not as a blocker.
3. **Numerals — 12 rows, all Western.** `படி 1 / 3` (28), `காட்சி 1 / 3` (59),
   `சுற்று 1` (99), `1 சான்று தேடுகிறார்` (74) and so on; **no Tamil numeral
   glyph** (`௦`–`௯`) is used anywhere. Say whether that is the house rule (it is
   consistent) or which surfaces use Tamil numerals.
4. **One name for the app — 55 rows.** `அவை` appears in 55 rows and 8 of them say
   `சங்க அவை` (rows 1, 13, 43, 179, 187, 204, 207, 213), while the window title
   (217) renders `${COPY.appName} · திறந்த சங்கம்`. Settle the short name, the long
   name and where each is used; right now both name the same thing.

Two things checked and found consistent, so they only need a glance:

- **Purity.** No Grantha letter (`ஜ ஶ ஷ ஸ ஹ`) appears in any live row — the copy
  is already within the தனித்தமிழ் rule, so the review is not hunting for loans.
  What looks like one would be worth naming in the PR, because the test does not
  check this.
- **Register.** `உங்கள்` (formal) in 8 rows and no bare `உன்` anywhere: one
  register, kept. Confirm it is the intended one rather than an accident.

**Placeholders are not copy.** Rows 203 (`{status}`), 205 (`{detail}`) and 217
(`${COPY.appName}`) carry interpolation, and row 204 carries a sentence that
reads on from it; a replacement text must keep them exactly, or the renderer
shows nothing.

## What makes a row a blocker

Approve or reject, not "looks fine":

| Blocker | Example shape |
|---|---|
| Meaning wrong or ambiguous for a reader who does not know the backend | "சேவையகம்" where the reader needs "இப்போது பதில் சொல்ல முடியவில்லை" |
| Grammar or agreement error (case, number, verb form) | wrong case after a postposition |
| The wrong register, or two registers in one surface | நீங்கள் in one screen, நீ in the next |
| Two words for one concept across the app | அவை / சங்க அவை, or two words for "மண்டபம்" |
| A Tamil string a reader cannot act on | "பிழை ஏற்பட்டது" with no next step |
| A Grantha letter or an unreviewed Sanskrit loan in user-facing copy | against the B4 rule (#156) |
| A number or unit that misleads | "1 சான்று" when the answer cites two |

Not a blocker, and worth writing down rather than blocking on: a synonym you
prefer, punctuation taste, whether a bullet is a `·` or a `—`. Record those as
suggestions so they are not lost, but do not hold the sign-off for them.

## What the reviewer does

1. Open [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) and read the four passes above, in
   that order. Rows are numbered; the file is the worksheet, this packet is the
   method.
2. For each row, one of four decisions:
   - `ok` — nothing to change;
   - **replacement text** — paste the Tamil you want instead;
   - `English-only` — this string should not be Tamil at all (say why);
   - `remove` — the string should not be shown.
3. Hand the list of replacements to whoever holds the PR. They edit the source
   file named in the row's key (`avaiCouncil.js`, `AvaiShell.jsx`,
   `MuppalVerdict.jsx`, `avaiFallbackStrings.js`, …), then run:

   ```bash
   cd frontend && npm test -- src/data/avaiTamilReview.test.js   # coverage
   cd mobile   && npm test                                       # the build gate
   ```

   Both must pass: the first fails if a changed string is no longer listed, the
   second is the gate that keeps an unsigned APK from carrying அவை.
4. When every row is `ok` or applied, fill `Reviewer:` and `Signed:` — a person's
   name and a real `YYYY-MM-DD` date. A placeholder, a single letter, `TBD` or a
   date like `2026-02-30` is rejected by `mobile/scripts/avaiReviewGate.mjs` and
   does not sign anything.
5. **One PR** records the sign-off and flips both gates
   (`VITE_ENABLE_AVAI: 'true'` in `deploy-cloudflare-pages.yml`, and the same
   worksheet for the APK), so a revert is one commit.

Not a sign-off: "signed except for 12 rows", a signature on the index only, or a
signature on a branch where the replacements are unapplied. The gate reads two
fields and cannot tell a conditional approval from a complete one, so the
conditional kind has to stay out of the file.

## Out of scope here

- **Data rows** that change what an answer may say — முப்பொருள், canonical totals,
  lexicon, gate reasons, the edition ruling: each is its own row in
  [`native-review.md`](native-review.md).
- **Model answers** — the 100-answer citation gate, [`citation-gate.md`](citation-gate.md).
- **Prompts and poet personas** — internal, not user-visible copy (#156).

## After the sign-off

The gates flip in that one PR, and #214 closes. Until then the site keeps
`VITE_ENABLE_AVAI: 'false'` and the APK builds with அவை off — which is the
correct state, not a fault.
