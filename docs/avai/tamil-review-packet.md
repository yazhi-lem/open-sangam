# அவை — the app-copy review packet (#214)

**Status: reviewed and signed 2026-12-29** · **Owner: #214** · **Reviewer: Preethi (2026-12-29)** · **Live rows: 302**
**Scope:** how to review and sign the அவை app's Tamil copy in one sitting. The copy is in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md); the data rows, lexicon, gate reasons and model answers are other threads in [`native-review.md`](native-review.md).
**Verified:** 2026-12-18 against `2b3f6a90`; every count below is counted from the worksheet's tables, not estimated.

A reviewer opening a 272-row worksheet has no plan. This is the order, the time,
the rubric, and the four questions that need a decision. It signs nothing: only
the named reader can, by filling `Reviewer:` and `Signed:`.

## Four passes, in risk order

Not row order. A sitting cut short has read what matters.

| Pass | What | Rows | Live | Est. |
|---|---|---|---|---|
| **1. When nothing works** | launcher, முப்பால் verdicts, roster states, fallback prose, page title — six rows developer-only, marked in the worksheet | 179–217, 192a–192i | 47 | 25 min |
| **2. The first minute** | onboarding, intro, ask, discuss, route labels | 13–28, 29–60, 70–81, 82–103, 172–178 | 89 | 45 min |
| **3. Names and labels** | app name, tabs, home, records, roles, topics, stage and rejection labels | 1–12, 61–69, 104–131, 132–171 | 87 | 40 min |
| **4. Lore** | modes, மண்டபம், ஔவை உலகம் zones, pre-reads, ஓலைச் சுவடி | 218–282, 236a–236r | 79 | 45 min |

278 numbered (`1–282`, skipping `229`, `237`, `238`, `239`), **275 live numbered** —
rows 8 and 9 are `(removed)` and row 192 is `(removed)` — plus the 27 lettered
rows (`192a–192i`, `236a–236r`), giving **302 live rows** (305 table rows
total). The decisions are recorded in [`tamil-review-batch-a.md`](tamil-review-batch-a.md) …
[`tamil-review-batch-m.md`](tamil-review-batch-m.md); the sign-off is in
[`TAMIL_REVIEW.md`](TAMIL_REVIEW.md). About **2.5 hours**; the estimate is
elapsed reading time. Pass 1 is first because a reader who meets an error, an
empty answer or a silence is the reader about to lose trust, and that copy is
the least reviewed.

## Four decisions the copy needs

1. **English inside Tamil copy — 14 rows, three kinds.** 11 carry English words:
   `(.md)/(.json)/(.bib)` 113–115, **`அவை – சங்க இலக்கிய AI` 181 — the one token
   a visitor reads** (settled in batch A, #261: the token is dropped; this
   list describes the 2026-12-18 state of the worksheet),
   `Enter`/`Shift + Enter` 190, `Backend Error` 203, `HTTP`
   204, `Error Details` 205, `Avai Backend Unreachable` 206, `How to start the
   backend` 208, `The poets are resting` 212. Two are paths only (209, 210 —
   decision 2) and one is a placeholder only (217). Rows 207, 211 and 213 are pure
   Tamil and need no decision here. Of the fallback rows, 203–205, 212 and 213 are
   what a **deployed visitor** sees; **206–211 are developer-only**
   (`import.meta.env.DEV`). Decide per row: keep the English half, move it to a
   secondary line, or drop it. The developer-only half can stay technical.
2. **Internal paths — 2 rows, both developer-only.** 209 says to run something
   from the `agents/` directory, 210 names `./start_open_sangam.sh`. No visitor
   sees them, so this is low stakes: keep them for whoever runs the backend, or
   move them to a docs line.
3. **Numerals — 12 rows, all Western.** `படி 1 / 3` (28), `காட்சி 1 / 3` (59),
   `சுற்று 1` (99), `1 சான்று தேடுகிறார்` (74); **no Tamil numeral glyph**
   (`௦`–`௯`) anywhere. Confirm that is the house rule.
4. **One name for the app — 55 rows.** `அவை` in 55, and 8 of those say
   `சங்க அவை` (1, 13, 43, 179, 187, 204, 207, 213); the window title (217) renders
   `${COPY.appName} · திறந்த சங்கம்`. Settle short name, long name, and where each
   is used.

Two things checked and consistent, so they need a glance only: **no Grantha
letter** (`ஜ ஶ ஷ ஸ ஹ`) in any live row, and **one register** (`உங்கள்` in 8 rows,
no bare `உன்`).

**Interpolation is not copy.** 203 and 204 carry `{status}`, 205 carries
`{detail}`, 217 carries `${COPY.appName}`. A replacement must keep them exactly
or the renderer shows nothing.

## What makes a row a blocker

| Blocker | Shape |
|---|---|
| Meaning wrong or ambiguous | "சேவையகம்" where the reader needs "இப்போது பதில் சொல்ல முடியவில்லை" |
| Grammar or agreement error | wrong case after a postposition |
| Wrong or mixed register | நீங்கள் on one screen, நீ on the next |
| Two words for one concept | அவை / சங்க அவை, or two words for மண்டபம் |
| A string a reader cannot act on | "பிழை ஏற்பட்டது" with no next step |
| A Grantha letter or unreviewed Sanskrit loan | against the B4 rule (#156) |
| A number or unit that misleads | "1 சான்று" when the answer cites two |

Not blockers: a synonym you prefer, punctuation taste, `·` versus `—`. Write them
down as suggestions; do not hold the sign-off.

## Procedure

1. Read the worksheet in the four passes above. One decision per row: `ok`, a
   replacement text, `English-only` (say why), or `remove`.
2. Send the replacements to whoever holds the PR. They edit:

   | Rows | File |
   |---|---|
   | 1–171, 218–272 | `frontend/src/data/avaiCouncil.js` |
   | 172–192 | `frontend/src/components/avai/FloatingAvai.jsx` |
   | 193–202 | `frontend/src/components/avai/muppalGates.js` |
   | 203–213 | `frontend/src/i18n/avaiFallbackStrings.js` |
   | 214–216 | `frontend/src/i18n/avaiRosterStrings.js` |
   | 217 | `frontend/src/pages/Avai.jsx` |

   The worksheet has no source-file column, so this table is the mapping; a row's
   `Key` names the symbol inside that file.
3. **Also put each replacement into that row's `Current text` cell.** Nothing
   regenerates the worksheet, and the coverage test only asserts a string appears
   *somewhere* in it — so without this step both suites stay green while the
   signed sheet shows text the app no longer has.
4. Then run both checks, and only these two:

   ```bash
   cd frontend && node --test src/data/avaiTamilReview.test.js   # coverage
   cd mobile   && npm test                                       # the build gate
   ```

   `npm test -- <file>` does not narrow here: the script is
   `node --test "src/**/*.test.js"`, so the argument runs the suite again.
5. When every row is `ok` or applied, fill `Reviewer:` and `Signed:` at the top
   of the worksheet — a person's name and a real `YYYY-MM-DD`. § Sign-off
   explains the rules and does not repeat the fields. A placeholder, one letter,
   `TBD` or `2026-02-30` is rejected by `mobile/scripts/avaiReviewGate.mjs`.
6. **One PR** records the sign-off and flips both gates
   (`VITE_ENABLE_AVAI: 'true'` in `deploy-cloudflare-pages.yml`, same worksheet
   for the APK), so a revert is one commit.

Not a sign-off: "signed except for 12 rows", a signature on the index only, or a
signature on a branch where the replacements are unapplied. The gate reads two
fields and cannot tell a conditional approval from a complete one.

## Out of scope

Data rows that change what an answer may say (முப்பொருள், canonical totals,
lexicon, gate reasons, the edition ruling), the 100-answer citation gate
([`citation-gate.md`](citation-gate.md)), and the prompts behind the poet
personas. Each is its own row in [`native-review.md`](native-review.md).

Until the sign-off lands the site keeps `VITE_ENABLE_AVAI: 'false'` and the APK
builds with அவை off. That is the correct state, not a fault.
