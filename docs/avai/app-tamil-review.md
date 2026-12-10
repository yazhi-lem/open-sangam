# சங்க அவை app — Tamil review

Status: **waiting for a named native reviewer.** Until the sign-off table
below is filled in, `VITE_ENABLE_AVAI` stays `false` in
`.github/workflows/deploy-cloudflare-pages.yml`, so merging cannot publish
unreviewed Tamil.

## Scope

The `/avai` app in `frontend/src/components/avai/app/` and its copy module
`frontend/src/data/avaiCouncil.js` (about 120 strings: onboarding, tab bar,
home, ask, discuss, records, errors). Backend-supplied text (gate reasons,
record ids, cite-as lines) is out of scope; it is shown as the API sends it.

The copy is a draft. `avaiCouncil.test.js` proves there is no Latin letter in
the app's own copy and that every topic names a council poet; it cannot judge
whether the Tamil is natural, correct, or in the right register.

## What changed after the #184 review

| Before | Now | Why |
|---|---|---|
| `முன்பு` (Back) | `பின்செல்` | `முன்பு` reads as "previously", not "back one step" |
| `3 இல் 1` | `படி 1 / 3` | the locative form read as "one out of three" |
| `உரை (.md)` (markdown format) | `எழுத்து (.md)` | `உரை` is commentary, not plain text |

The rest of the copy was not changed; it still needs the same review.

## Sign-off

One row per reviewer. A reviewer signs the copy as a whole or lists the
strings that must change; entries that fail review come out of
`avaiCouncil.js` before the flag is turned on.

| Reviewer (native Tamil) | Date | Decision | Notes |
|---|---|---|---|
| _pending_ | | | |

## Reviewer checklist

- [ ] Register is consistent: formal product Tamil, no mixing of நீ/நீங்கள்.
- [ ] Sandhi joins and வல்லினம் மிகும் doubling are correct (மரம் + கிளை →
      மரக்கிளை; அதைக் கேட்டேன்).
- [ ] No English-calque word order; verb-final sentences read naturally.
- [ ] Poet names, work names and tiṇai terms match the corpus
      (`data/texts/`, `frontend/src/data/poems.js`).
- [ ] No visible raw verse id except the monospace technical id allowed by
      `docs/LANGUAGE_POLICY.md`.
- [ ] Every topic points at a poet whose own poems cover it (the
      `avaiCouncil.test.js` check is necessary, not sufficient).
