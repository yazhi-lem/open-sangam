# .yazhi/skills/ — repo-local procedures (open-sangam)

Status: current · Owner: Preethi · Verified: 2027-01-02
Scope: repo-specific `SKILL.md` procedures for `open-sangam`. Shared workflow is in [`../dev/skills.md`](../dev/skills.md) and the [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) catalogue.

No repo-local `SKILL.md` files exist yet. Add one only when the procedure is specific to this repository (real modules, tests, commands) and cannot live in `yazhi-skills`.

## Reading order

0. `../../YAZHI.md` — identity, ownership and final goals.
1. `../../AGENTS.md` — router to `YAZHI.md`.
2. `../README.md` — this repo's `.yazhi/` map.
3. `../dev/standard.md` — layout standard; `../dev/gate.md` — exact commands.
4. Shared `yazhi-skills` — portable `skill-authoring` contract and workflow skills.

## Maintenance

- Add a skill here only for repo-specific knowledge; link shared skills instead of copying them.
- Frontmatter stays `name` + `description`; follow the shared `skill-authoring` skill.
- Register a new skill in this file, `../README.md`, and `../../YAZHI.md` in the same PR.
- When a module moves or a gate changes, update the owning doc and `../dev/map.md`/`../dev/gate.md` in the same PR.
