# சுவடி: research leaves on Sangam life and emotions

A leaf answers one question about how people lived (food, dress, music, work) or
felt (love, loneliness, grief, joy), with the verses that support it.

## Where things are stored

| Store | Holds | Use for சுவடி? |
|---|---|---|
| `data/library/suvadi/` | Starters and leaves, one JSON file per leaf, in git | **Yes.** Reviewable, versioned, survives a redeploy |
| `data/knowledge/graph.json` | Curated Sangam world behind `/graph` and `/world` | Leaves link to its nodes; nothing here writes it |
| `data/generated/interaction_graph.json` | Overlay grown by Avai answers, git-ignored | Usage growth only; lost when a Cloud Run disk is replaced |
| `data/generated/agent_artifacts.jsonl`, research records DB | People's own questions and answers | **No.** Private |
| `data/library/artifacts.json` | Museum and manuscript objects with rights | No. Physical objects, not research notes |

A database is not needed at this size. Consider one when leaves pass a few
thousand or people edit them in the app.

## The path from question to article

1. **Starter**: `starters.json` has 30 questions, 15 on life and 15 on emotions.
   `today` holds a news fact with its date and source, or `null`. Avai has no web
   access, so news is added by a person, never by the model.
2. **Collect**: `python -m knowledge.suvadi collect --next 3` asks Avai and saves
   drafts. Verse text is copied from the corpus. An answer without a real verse,
   or with English in it, is refused.
3. **Check**: `python -m knowledge.suvadi check` compares every line with the corpus.
4. **Review**: a Tamil reader checks the claims, then sets `status` to `reviewed`
   and fills `reviewedBy`. The check proves the verse is real, **not** that Avai
   understood it. `reviewNotes` lists known mistakes, and a
   leaf cannot be reviewed until they are fixed and cleared.
5. **Article**: `python -m knowledge.suvadi preread <id>` starts a pre-read in the
   next three-day slot. It refuses an unreviewed leaf.

`.github/workflows/suvadi-research.yml` runs steps 2 and 3 every three days and
opens a draft PR. It needs the `SARVAM_API_KEY` repository secret and starts once
it is on the default branch.

After editing `starters.json`, run `python -m knowledge.suvadi index` and update
`docs/avai/TAMIL_REVIEW.md`.
