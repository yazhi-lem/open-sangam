# .yazhi/skills/ — internal procedures (open-sangam)

Status: current · Owner: Preethi · Verified: 2027-01-02
Scope: repo-specific `SKILL.md` files for `open-sangam`. These are not the shared catalogue; they are the procedures an agent or developer reads before changing this repository.

No repo-local `SKILL.md` files exist yet. Use the shared [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) catalogue for portable workflow; add a skill here only when the procedure is specific to this repository (real modules, tests, commands) and cannot live in `yazhi-skills`.

| Skill | Trigger | What it produces |
|---|---|---|
| _none yet_ | Add a repo-specific procedure here when one is justified | Follow `.yazhi/STRUCTURE.md` §3 |

## Reading order

0. `../../YAZHI.md` — the standard identity file.
1. `../../AGENTS.md` — the harness and clean focused PR contract.
2. `../README.md` — the internal knowledge map.
3. `../STRUCTURE.md` §3 — the skill contract and quality bar.
4. Shared `yazhi-skills` — portable workflow (`yazhi-code-orient`, `yazhi-code-frame`, `yazhi-code-implement`, `yazhi-code-test`, `yazhi-git`, `yazhi-code-handoff`).

## Quality gate

Every skill added here must satisfy the contract in [`../STRUCTURE.md`](../STRUCTURE.md) §3: frontmatter `name` + `description`, 350–850 word body, a ≥6-row table, concrete numbers, sibling links, numbered steps, and an anti-patterns section. Where `scripts/check_local_skills.py` exists, run it; otherwise run the repo's documented gate and list the checks in the PR.

## Maintenance

- Add a skill here only when the knowledge is **specific to this repo** and not already owned by the shared catalogue.
- Keep the frontmatter to `name` and `description`; keep the body procedural.
- When a module moves or a gate changes, update the owning skill, `../README.md`, and `../../AGENTS.md` in the same PR.
- Shared rules stay in `yazhi-skills`; link them instead of copying them.
