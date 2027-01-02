# YAZHI.md — open-sangam

Status: current · Owner: Preethi · Verified: 2027-01-02 against `main`
Scope: Open Sangam: the interactive reader and corpus bridging classical Tamil literature and modern readers, including the cited அவை (Avai) agents. This file is the standard identity file; the harness lives in `AGENTS.md`, the detail in `.yazhi/` and `docs/`. This file links, never restates.

## Vision

Classical Tamil literature becomes a living, layered learning experience for modern readers everywhere — sourced, cited, and reviewed.

## Mission

- Maintain a canonically validated corpus and layered reader (Sangam Tamil, modern Tamil, English) with a strict single-language interface.
- Label unreviewed text as draft and require scholar/native sign-off before launch claims.
- Keep Avai answers grounded in cited verses or abstain when no source exists; never destroy source data.

## Ownership

| Role | Who / where | Owns |
|---|---|---|
| Federal lead | Preethi (Open Sangam — harness §3; confirm in Linear) | Product outcome, priorities, final goal, scope-change approval |
| Repo owner / reviewer | Open Sangam federal lead; scholars and native reviewers for Tamil text | Harness, CI gates, security-sensitive and contract review |
| Contributors | Pulavars, agents and community contributors | Small focused PRs under `AGENTS.md` |
| Shared workflow | [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) maintainers | Portable skills; link, never copy |
| Consumers / producers | readers and Avai API consumers; shared `yazhi-skills` | Contract merge order via `org-cross-repo-change` |

## Contribution

Follow the read order below, then the **Clean focused PR contract** in `AGENTS.md`: one outcome per PR, one branch/worktree from `origin/main`, typical ≤300 changed lines (split at ~400), evidence command + result in the PR body, named-owner review within 48 hours, honest gaps.

Use the shared [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) workflow by name: `yazhi-code-orient`, `yazhi-code-frame`, `yazhi-code-design`, `yazhi-code-implement`, `yazhi-code-test`, `yazhi-code-standards`, `yazhi-git`, `yazhi-git-commit`, `yazhi-git-pr`, `yazhi-code-handoff`, `org-healthy-code`, `org-impactful-change`, `org-cross-repo-change`, `yazhi-review`, `tamil-review`, `secure-code-review`. Link them; do not copy their text into this repo.

Single-language policy (`docs/LANGUAGE_POLICY.md`); unreviewed text is a draft; `obsidian-vault/` is generated and never hand-edited; corpus changes refresh `data/pipeline/manifest.json` in the same PR; Avai answers cite or abstain; no API keys in the repo; Tamil review gates apply.

## Final goals

1. Provide a scholar-verified, layered classical Tamil reader and corpus across Sangam works, Pathinenkilkkanakku, epics and artifacts.
2. Ship Avai answers that cite their sources and abstain when unsourced, with citation validation in CI.
3. Pass the native/scholar sign-off and release gates for the public beta under the single-language policy.

## Read order

1. [`YAZHI.md`](./YAZHI.md) (this file) — identity, ownership and structure.
2. [`AGENTS.md`](./AGENTS.md) — harness, rules, CI gates and clean focused PR contract.
3. [`.yazhi/README.md`](./.yazhi/README.md) — repo-specific agent map.
4. [`.yazhi/STRUCTURE.md`](./.yazhi/STRUCTURE.md) — the `.yazhi/` layout standard.
5. [`docs/README.md`](./docs/README.md) — doc index; product overview lives in [`README.md`](./README.md).
6. [`docs/LANGUAGE_POLICY.md`](./docs/LANGUAGE_POLICY.md) and [`agents/avai/README.md`](./agents/avai/README.md) — language policy and Avai runbook.

## Structure (`.yazhi/` layout)

| Path | Owns |
|---|---|
| `YAZHI.md` | This identity file: vision, mission, ownership, contribution, final goals, structure |
| `AGENTS.md` | Harness summary: read order, hard rules, repo map, gate, clean focused PR contract |
| `CLAUDE.md` | One line: `@AGENTS.md` |
| `.pi/skills -> ../.yazhi/skills` | Pi project discovery symlink (committed) |
| `.yazhi/README.md` | This repo's internal agent map and doc table |
| `.yazhi/STRUCTURE.md` | The `.yazhi/` layout standard, skill contract and harness |
| `.yazhi/skills/README.md` | Skill index, reading order and maintenance rules |
| `.yazhi/skills/<name>/SKILL.md` | One repo-specific procedure per directory (when present) |
| `docs/README.md` | Current doc index; retired plans live in `archives/` |
| `README.md` | Product overview, install and quick start |

## Skills

No repo-local `.yazhi/skills/<name>/SKILL.md` procedures exist yet. Use the shared [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) catalogue; add a repo-local skill only when the knowledge is specific to this tree and not already owned by `yazhi-skills` (contract in `.yazhi/STRUCTURE.md` §3).

## Cross-repo

- Consumes: corpus and source data held in-repo; optional model providers configured through environment variables.
- Produced for: readers on the web/mobile reader and Avai API clients.
- Shared skills: `yazhi-skills` (portable) — link, do not copy.

## Rules for this file

- `Status` / `Verified` lines are the freshness contract; update them on every PR that changes an invariant, a store, or a gate.
- Specific beats generic: name the real module, test, and command.
- No secrets, prompts, corpus text, or personal data. Link details; do not restate `AGENTS.md`.
