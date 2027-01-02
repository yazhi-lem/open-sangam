# Atomic autonomous growth

Status: current · Verified: 2027-01-02 against `main`
Scope: how agents grow this repo without asking the owner for every step.

## Contract

- **One issue → one branch → one PR → one merged outcome.** Cross-repo contracts use `org-cross-repo-change` merge order; never bundle a repo reset with a feature.
- **The repo is self-contained.** `AGENTS.md` → `YAZHI.md` → `.yazhi/README.md` → `.yazhi/dev/*.md`; every gate runs locally from a documented command, with no knowledge that lives only in chat.
- **Agent-ready queue.** An agent may take any issue labelled `agent-ready`, orient and frame it, implement the smallest slice, prove it with a command + result, and open a PR. Agents never push to `main` or merge their own PR.
- **Hard turn-downs.** Stale docs/code, superseded plans and one-time workflows are deleted, not archived beside current work; a new doc replaces or deletes an old one in the same PR. No second source of truth, no hand-edited generated artefacts, no foreign cloud on the default path, no new dependency without owner sign-off.
- **Growth budget.** Default PR ≤300 changed lines, one behaviour, one owner; every experimental track carries a kill criterion and a date; run a monthly prune pass.
- **Escalation.** Only Aram/legal/child-data, security-sensitive changes, cross-repo contracts and release tags need the owner; everything else runs through the federal reviewer + 48-hour gate.

## Repo note

Autonomous work keeps the corpus manifest guard and single-language policy; unreviewed Tamil text stays a draft until a named native reviewer.
