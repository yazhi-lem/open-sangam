# .yazhi/ — agent map (open-sangam)

Status: current · Owner: Preethi · Verified: 2027-01-02 against `main`
Entry chain: `AGENTS.md` → [`YAZHI.md`](../YAZHI.md) → this file → `.yazhi/dev/`.

## Dev fragments

| Doc | Owns |
|---|---|
| [`dev/standard.md`](./dev/standard.md) | Repeated pattern: the agent docs layout standard |
| [`dev/pr-contract.md`](./dev/pr-contract.md) | Repeated pattern: clean focused PR contract |
| [`dev/skills.md`](./dev/skills.md) | Repeated pattern: shared `yazhi-skills` workflow |
| [`dev/rules.md`](./dev/rules.md) | Repo-specific hard rules |
| [`dev/gate.md`](./dev/gate.md) | Repo-specific commands and proof |
| [`dev/map.md`](./dev/map.md) | Repo map, read order and cross-repo contracts |
| [`dev/languages.md`](./dev/languages.md) | Repeated pattern: C, Rust, Blood (optional) language policy |
| [`dev/autonomy.md`](./dev/autonomy.md) | Repeated pattern: atomic autonomous growth rules |
| [`skills/README.md`](./skills/README.md) | Repo-local procedures and their index |

## Rules for this directory

- Keep docs small and single-purpose; split a new concern into `.yazhi/dev/<name>.md`.
- `YAZHI.md` links here and never restates `.yazhi/` detail; `AGENTS.md` only routes.
- Add a row above in the same PR that adds a file.
- Shared skills live in [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills); link them, do not copy their text.
- No secrets, prompts, corpus text or personal data.
