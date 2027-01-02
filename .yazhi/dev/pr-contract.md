# Clean focused PR contract (repeated pattern)

Status: current · Verified: 2027-01-02 against `main`
Scope: the PR rules shared by every Yazhi repo. Linked from `YAZHI.md`; never pasted into `AGENTS.md`.

1. **One outcome per PR.** One issue or behaviour, one short-lived branch, one worktree from `origin/main`. Never commit on `main` or push directly to a protected branch. Stage only files this change owns; never commit another agent's dirty tree.
2. **Keep it reviewable.** Typical PR ≤300 changed lines; split at ~400. Never mix a refactor, feature, docs rewrite and contract change. If the outcome sentence needs "and", split the PR.
3. **Link the source of truth.** Open or cite the issue, ADR or plan; if none exists, open as draft until the intent is written.
4. **Evidence, not adjectives.** PR body fills: What / Why / Test plan (exact command, where it ran, result) / Evidence / Contract impact (or "none") / Status (`done`, `draft`, `plan only`) / Gaps. "Tests pass" without a command is not evidence.
5. **Cross-repo contract?** Name the consumer repo and merge order: consumer tolerance first, producer next, cleanup last (`org-cross-repo-change`).
6. **Human gates remain.** Request the named owner for auth, secrets, CI, migrations or a large diff. A second human reviews within 48 hours; a green check on an older SHA is not a gate. Merge only when the reviewed head SHA is unchanged, every **BLOCK** is closed and evidence is in the body; then remove the worktree and delete the branch.
7. **Aram and language gates.** No foreign cloud or API call on the default path; no secrets or personal data. Tamil is native text in Noto Sans Tamil with no letter-spacing; every user-visible Tamil string is a draft until native review. Child-facing, legal or data-moving changes name their counsel/security gate in the PR.
