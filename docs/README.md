# docs/

Status: current · Owner: Arivu · Verified: 2026-11-20 against `main`

| Folder | What's in it |
|---|---|
| [`./`](.) | [`architecture.md`](architecture.md): how production runs today · [`LANGUAGE_POLICY.md`](LANGUAGE_POLICY.md): strict single-language interface · [`reader-tamil-review.md`](reader-tamil-review.md): reader glossary empty-state Tamil awaiting native sign-off (#260) |
| [`api/`](api) | Endpoint contracts (`/avai/ask`, Cloud Functions) · the `/avai/ask` PRD |
| [`avai/`](avai) | [native review index](avai/native-review.md) (every Tamil surface awaiting sign-off) · Pulavar answer format + citation validator · launch runbook · [readiness](avai/avai-readiness.md) ([PDF](avai/avai-readiness.pdf)) · latency improvement plan · orchestration and output contract plan · [data/Obsidian refresh plan](avai/avai-data-obsidian-plan.md) (draft) · [முப்பொருள் source review packet](avai/mupporul-review-packet.md) (provisional) · [claims Tamil review packet](avai/avai-claims-tamil-review.md) (provisional) · [reference-resolution Tamil review packet](avai/avai-p1-tamil-reference-review.md) (provisional) · [100-answer citation gate](avai/citation-gate.md) (not yet run) · [app-copy review packet](avai/tamil-review-packet.md) (provisional) · [v2 language packs and English avai](avai/avai-v2-language-packs-plan.md) (draft) · [prompt tuning and evaluation plan v1.1](avai/avai-prompt-tuning-eval-plan.md) (frozen; the source plan behind `agents/avai/eval/`) · [FOSS-native Android reference](avai/avai-android-reference.md) (draft, not built) |
| [`data/`](data) | Pipeline scripts (the never-destroy rule) · data collection plan · governance · editorial style guide |
| [`library/`](library) | Tamil artifact library register (old roadmap retired 2026-11-21) |
| [`research/`](research) | Research prompts and corpus scans · [`tamil-wiki-scout.md`](research/tamil-wiki-scout.md): what Tamil Wikipedia/Wikisource hold for the epic-story expansion, and their licences · [`tamilwiki-classification.md`](research/tamilwiki-classification.md): what `tamil.wiki` `Category:Finalised` actually contains, classified |
| [`brochures/`](brochures) | Public Tamil + English brochures with their HTML source |

Agent runbook: [`../agents/avai/README.md`](../agents/avai/README.md). Docker e2e VM stack: [`avai/docker-e2e-vm.md`](avai/docker-e2e-vm.md). Mobile: [`../mobile/README.md`](../mobile/README.md) (build, signing) · device pass before shipping: [`../mobile/DEVICE_CHECKLIST.md`](../mobile/DEVICE_CHECKLIST.md) · what each APK's note must say: [`../mobile/RELEASE_NOTES.md`](../mobile/RELEASE_NOTES.md). Current state: [`../README.md`](../README.md). Repo-local skills: [`../skills/README.md`](../skills/README.md). Retired plans: [`../archives/`](../archives).
The `obsidian-vault/` tree is generated data — do not edit it by hand; `content/articles/` is the only source for essays.
