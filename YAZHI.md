# YAZHI.md — open-sangam

Status: current · Owner: Preethi · Verified: 2027-01-02 against `main`
Scope: Open Sangam: the interactive reader and corpus bridging classical Tamil literature and modern readers, including the cited அவை (Avai) agents. This file is the identity and entry point; details are fragmented under `.yazhi/dev/` and linked from there.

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
| Contributors | Pulavars, agents and community contributors | Small focused PRs under `.yazhi/dev/pr-contract.md` |
| Shared workflow | [`yazhi-skills`](https://github.com/yazhi-lem/yazhi-skills) maintainers | Portable skills; link, never copy |
| Consumers / producers | readers and Avai API consumers; shared `yazhi-skills` | Contract merge order via `org-cross-repo-change` |

## Contribution

Chain: `AGENTS.md` → `YAZHI.md` → [`.yazhi/README.md`](./.yazhi/README.md) → `.yazhi/dev/`. Do not restate the rules here; follow the fragment that owns the question:

- [`.yazhi/dev/pr-contract.md`](./.yazhi/dev/pr-contract.md) — clean focused PR contract (shared pattern)
- [`.yazhi/dev/skills.md`](./.yazhi/dev/skills.md) — shared `yazhi-skills` workflow (shared pattern)
- [`.yazhi/dev/rules.md`](./.yazhi/dev/rules.md) — repo-specific hard rules
- [`.yazhi/dev/gate.md`](./.yazhi/dev/gate.md) — exact commands and proof
- [`.yazhi/dev/map.md`](./.yazhi/dev/map.md) — repo map, read order and cross-repo contracts
- [`.yazhi/dev/languages.md`](./.yazhi/dev/languages.md) — language policy: C, Rust, Blood (optional) (shared pattern)
- [`.yazhi/dev/autonomy.md`](./.yazhi/dev/autonomy.md) — atomic autonomous growth rules (shared pattern)

Repo-specific rules and commands live in [`.yazhi/dev/rules.md`](./.yazhi/dev/rules.md) and [`.yazhi/dev/gate.md`](./.yazhi/dev/gate.md).

## Final goals

1. Provide a scholar-verified, layered classical Tamil reader and corpus across Sangam works, Pathinenkilkkanakku, epics and artifacts.
2. Ship Avai answers that cite their sources and abstain when unsourced, with citation validation in CI.
3. Pass the native/scholar sign-off and release gates for the public beta under the single-language policy.

## `.yazhi`

Entry map: [`.yazhi/README.md`](./.yazhi/README.md) · layout standard: [`.yazhi/dev/standard.md`](./.yazhi/dev/standard.md).

## Rules for this file

- `Status` / `Verified` lines are the freshness contract; update them on every PR that changes an invariant, a store, or a gate.
- Vision, ownership and final goals are owned by the federal lead; changes need their review.
- No secrets, prompts, corpus text, or personal data.
