# Rules — open-sangam

Status: current · Verified: 2027-01-02 against `main`
Scope: hard rules specific to this tree. Shared PR and skill workflow live in [`pr-contract.md`](./pr-contract.md) and [`skills.md`](./skills.md).

- **Single-language interface.** Follow `docs/LANGUAGE_POLICY.md`; do not mix languages in one surface.
- **Unreviewed text is a draft.** Label it as a draft; scholar/native sign-off is a gate before a launch claim (`README.md`, `docs/avai/native-review.md`).
- **Never edit `obsidian-vault/` by hand.** It is generated from `content/articles/` and the backend export script; essays remain canonical in `content/articles/` (`docs/README.md`).
- **Never-destroy data rule.** Corpus and pipeline changes preserve source data and refresh `data/pipeline/manifest.json` in the same PR when legitimate (`ci.yml` manifest guard, `docs/data/pipeline-scripts.md`).
- **Citations or abstain.** Avai answers cite corpus/verse sources and abstain when no source exists; never invent a citation (`README.md`, `agents/avai/README.md`).
- **No API keys in the repo.** Agents read keys from environment/`.env`; the deterministic fast eval runs without a key. Default path must not silently depend on a foreign cloud API.
- **Retired plans are deleted.** Do not relink removed plans as current; git history keeps them.
