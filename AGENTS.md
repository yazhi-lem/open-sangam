# AGENTS.md — open-sangam

Status: current · Owner: Open Sangam federal lead (Linear) · Verified: 2027-01-02 against `main`

Scope: the agent and developer harness for changing `open-sangam`. Read this before the first edit of a session. The links below own current detail; this file is the map and the gate.

## Read order

1. [`YAZHI.md`](./YAZHI.md) — identity: vision, mission, ownership, contribution, final goals.
2. [`.yazhi/README.md`](./.yazhi/README.md) — repo-specific agent map; `.yazhi/STRUCTURE.md` is the layout standard.
3. [`README.md`](./README.md) — product, stack and structure.
4. [`docs/README.md`](./docs/README.md) — current docs index, rules, generated-data warning.
5. [`docs/LANGUAGE_POLICY.md`](./docs/LANGUAGE_POLICY.md) — strict single-language interface policy.
6. [`agents/avai/README.md`](./agents/avai/README.md) — Avai agent runbook and environment variables.
7. [`docs/avai/native-review.md`](./docs/avai/native-review.md) — Tamil review status and packet.
8. [`skills/README.md`](./skills/README.md) — repo-local skills pointer.

## Hard rules

1. **Single-language interface.** Follow `docs/LANGUAGE_POLICY.md`; do not mix languages in one surface.
2. **Unreviewed text is a draft.** Label it as a draft; scholar/native sign-off is a gate before a launch claim (`README.md`, `docs/avai/native-review.md`).
3. **Never edit `obsidian-vault/` by hand.** It is generated from `content/articles/` and the backend export script; essays remain canonical in `content/articles/` (`docs/README.md`).
4. **Never-destroy data rule.** Corpus and pipeline changes preserve source data and refresh `data/pipeline/manifest.json` in the same PR when legitimate (`ci.yml` manifest guard, `docs/data/pipeline-scripts.md`).
5. **Citations or abstain.** Avai answers cite corpus/verse sources and abstain when no source exists; never invent a citation (`README.md`, `agents/avai/README.md`).
6. **No API keys in the repo.** Agents read keys from environment/`.env`; the deterministic fast eval runs without a key. Default path must not silently depend on a foreign cloud API.
7. **Retired plans stay in `archives/`.** Do not relink archived plans as current.

## Repo map

| Path | Owns |
|---|---|
| `frontend/` | React 19 + Vite + Tailwind reader UI |
| `agents/avai/` | சங்க அவை agents, API, evaluations, citation validator |
| `backend/python/` | Scraper, normalizer, validator, vectorizer, pipeline |
| `data/` | Schemas, poem texts, library catalog, knowledge graph |
| `content/` | Long-form articles (canonical source) |
| `mobile/` | Android shell and pure-Node mobile guard tests |
| `docs/` | Architecture, API, governance, library, runbooks |
| `obsidian-vault/` | Generated Obsidian export — do not hand-edit |
| `skills/` | Repo-local skills directory |
| `archives/` | Retired plans |

## Development loop

1. **Orient** with `yazhi-code-orient`: read the read order and the touched test/surface.
2. **Frame** with `yazhi-code-frame`: one outcome, out-of-scope, main risk.
3. **Implement in slices** with `yazhi-code-implement`; keep the tree runnable.
4. **Test** with `yazhi-code-test`: run the matching CI job locally.
5. **Document** the owning doc and folder index in the same change.
6. **Hand off** with `yazhi-code-handoff` and `org-impactful-change`.

## Gate

```bash
# Frontend (CI: lint-and-build)
cd frontend && npm ci && npm run lint && npm test && npm run build

# Mobile guards (CI: lint-and-build)
cd mobile && npm test

# Corpus and backend (CI: corpus-and-python)
pip install -r backend/python/requirements.txt
cd backend/python
python -m normalizer.validate_corpus
python -m pipeline.manifest --out /tmp/manifest-after.json
python -m pipeline.manifest --compare data/pipeline/manifest.json /tmp/manifest-after.json
python -m pytest tests -q

# Avai agents (CI: avai-tests; no API key needed)
pip install -r agents/avai/requirements.txt
cd agents
python -m pytest avai/tests -q
python -m avai.evals.fast_eval
python -m avai.evals.eval_pulavar_citations
```

## Shared skills — leverage `yazhi-skills`

The portable workflow lives in the [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) collection. Install it once (`claude plugin marketplace add yazhi-lem/yazhi-skills`, then `claude plugin install yazhi-skills@yazhi-skills`) or run `./install.sh` from a clone. Do not copy shared skill text into this repo — cite the skill by name.

| Step | Skill |
|---|---|
| Orient (read-only) | `yazhi-code-orient` |
| Frame one outcome | `yazhi-code-frame` |
| Design across a boundary | `yazhi-code-design`, `code-architect` |
| Implement in slices | `yazhi-code-implement`, `yazhi-code-standards` |
| Test and prove | `yazhi-code-test` |
| Branch, commit, PR | `yazhi-git`, `yazhi-git-commit`, `yazhi-git-pr`, `yazhi-code-handoff` |
| PR scope and evidence | `org-healthy-code`, `org-impactful-change` |
| Cross-repo contract | `org-cross-repo-change` |
| Review | `yazhi-review`, `reviewer-matrix`, `yazhi-pr-comment` |
| Tamil text and UI | `tamil-review`, `language-native-review`, `tamil-content-writing`, `tamil-localization` |
| Security-sensitive diff | `secure-code-review`, `pr-loophole-review`, `llm-security-review` |

Repo-local skills, when present, add rules specific to this tree. Shared skills own the portable workflow. If this file conflicts with the repository tree, trust the tree, fix this file in a small PR, and note it.

## Clean focused PR contract (mandatory)

1. **One outcome per PR.** One issue or behaviour, one short-lived branch, one worktree from `origin/main`. Never commit on `main` or push directly to a protected branch. Do not commit another agent's dirty tree; stage only files this change owns.
2. **Keep it reviewable.** Typical PR ≤300 changed lines; split at ~400. Never mix a refactor, feature, docs rewrite, and contract change. If the outcome sentence needs "and", split the PR.
3. **Link the source of truth.** Open or cite the issue, ADR, or plan. If none exists, open the PR as draft until the intent is written.
4. **Evidence, not adjectives.** The PR body must fill: What / Why / Test plan (exact command, where it ran, result) / Evidence / Contract impact (or "none") / Status (`done`, `draft`, or `plan only`) / Gaps. "Tests pass" without a command is not evidence.
5. **Cross-repo contract?** Name the consumer repo and merge order: consumer tolerance first, producer next, cleanup last (`org-cross-repo-change`).
6. **Human gates remain.** Request the named owner for auth, secrets, CI, migrations, or a large diff. A second human reviews within 48 hours; a green check on an older SHA is not a gate. Merge only when the reviewed head SHA is unchanged, every **BLOCK** is closed, and evidence is in the body. Then remove the worktree and delete the branch.
7. **Aram and language gates.** No foreign cloud or API call on the default path; no secrets or personal data. Tamil is native text in Noto Sans Tamil with no letter-spacing; every user-visible Tamil string is a draft until native review. Child-facing, legal, or data-moving changes name their counsel/security gate in the PR.
