# Atomic autonomous growth (repeated pattern)

Status: current · Verified: 2027-01-02 against `main`
- **One issue → one branch → one PR → one merged outcome**; cross-repo contracts follow `org-cross-repo-change`.
- **Self-contained repo:** `AGENTS.md` → `YAZHI.md` → `.yazhi/README.md` → `.yazhi/dev/`; gates run locally from documented commands; no chat-only knowledge.
- **`agent-ready` queue:** agents take labelled issues, prove with command+result and open a PR; never push to `main` or merge their own PR.
- **Hard turn-downs:** stale docs/code, superseded plans and one-time workflows are deleted, not archived beside current work; no second source of truth, hand-edited generated files, default-path foreign cloud, or new dependency without owner sign-off.
- **Budget and escalation:** PR ≤300 lines, one behaviour, one owner; experimental tracks carry a kill criterion/date; monthly prune; owner gates only Aram/legal/child data, security-sensitive changes, cross-repo contracts and releases.

Repo note: Keep the corpus manifest guard and single-language policy; unreviewed Tamil stays a draft until a named native reviewer.
