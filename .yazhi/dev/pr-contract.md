# Clean focused PR contract (repeated pattern)

Status: current · Verified: 2027-01-02 against `main`

1. **One outcome per PR.** One issue or behaviour, one short-lived branch, one worktree from `origin/main`. Never push to `main` or commit another agent's dirty tree.
2. **Small.** Typical ≤300 changed lines; split at ~400. Never mix refactor, feature, docs rewrite and contract change.
3. **Source of truth.** Link the issue, ADR or plan; draft until intent is written.
4. **Evidence, not adjectives.** PR body: What changed / Why / Test plan (command, where, result) / Evidence / Contract impact / Status (`done`, `draft`, `plan only`) / Gaps / Risk. No command, no evidence.
5. **Cross-repo contract?** Name consumer and order: consumer tolerance → producer → cleanup (`org-cross-repo-change`).
6. **Human gates.** Named owner reviews auth, secrets, CI, migrations and large diffs; second human within 48h; merge only on the reviewed head SHA with every **BLOCK** closed; then delete branch/worktree.
7. **Aram and language.** No foreign cloud/API on the default path; no secrets/personal data; Tamil is native Noto Sans Tamil with no letter-spacing, native-reviewed; child/legal/data changes name the gate.
