# Agent docs layout standard (repeated pattern)

Status: current · Verified: 2027-01-02 against `main`
Scope: the chain every Yazhi repo follows: `AGENTS.md` → `YAZHI.md` → `.yazhi/README.md` → `.yazhi/dev/*.md`.

## Chain and fragments

| File | Owns |
|---|---|
| `AGENTS.md` | Thin router: point to `YAZHI.md`; no rules pasted here |
| `YAZHI.md` | Identity: vision, mission, ownership, contribution, final goals; links to `.yazhi/` |
| `.yazhi/README.md` | Index of the fragmented dev docs and repo-local skills |
| `.yazhi/dev/pr-contract.md` | Repeated pattern: clean focused PR contract |
| `.yazhi/dev/skills.md` | Repeated pattern: shared `yazhi-skills` workflow |
| `.yazhi/dev/standard.md` | Repeated pattern: this layout standard |
| `.yazhi/dev/rules.md` | Repo-specific hard rules |
| `.yazhi/dev/gate.md` | Repo-specific commands and proof |
| `.yazhi/dev/map.md` | Repo map, read order, cross-repo contracts |
| `.yazhi/dev/languages.md` | Repeated pattern: C, Rust, Blood (optional) language policy |
| `.yazhi/dev/autonomy.md` | Repeated pattern: atomic autonomous growth rules |
| `.yazhi/skills/README.md` | Repo-local procedures (only when specific to this repo) |

## Rules

- Keep each doc small and single-purpose; if a doc grows two concerns, split it under `.yazhi/dev/`.
- `YAZHI.md` links, never restates `.yazhi/` detail; `AGENTS.md` only routes.
- Shared skill contract is owned by `yazhi-skills` `skill-authoring`; link, do not copy.
- A new `.yazhi/` file must be linked from `.yazhi/README.md` in the same PR.
- No secrets, prompts, corpus text or personal data in agent docs.
