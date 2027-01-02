# `.yazhi/` structure — the standard for every Yazhi repo

Status: current · Owner: Yazhi federal maintainers · Verified: 2027-01-02 against `main`
Scope: What `.yazhi/` is, what each file owns, and the layout every Yazhi repo
copies. This file is the standard; `.yazhi/README.md` is this repo's map.
Portable skills stay in `yazhi-skills`; this directory is repo-specific by
design (a private repo must never leak into a public repo).

## 1. What `.yazhi/` is

Internal agent knowledge: procedures, maps, and gates an agent reads before
changing the repo. It is **not** the runtime tool registry (`skills/` at the
root) and **not** authored documentation (`docs/`). Three readers:

| Reader | How it finds `.yazhi/` |
|---|---|
| Pi | `.pi/skills -> ../.yazhi/skills` symlink; project trust gates loading |
| Claude Code | point at `.yazhi/skills/` explicitly (see `AGENTS.md`) |
| Human | `YAZHI.md` → `AGENTS.md` → `.yazhi/README.md` → this file |

## 2. The tree (every Yazhi repo has exactly this shape)

```
<repo>/
├── YAZHI.md                 # standard identity file (see §4) — thin, links here
├── AGENTS.md                # harness summary: read order, hard rules, gate
├── CLAUDE.md                # one line: @AGENTS.md
├── .pi/skills -> ../.yazhi/skills   # Pi discovery symlink (committed)
└── .yazhi/
    ├── README.md            # this repo's map: skills table, doc table, rules
    ├── STRUCTURE.md         # this file: the layout standard (portable)
    └── skills/
        ├── README.md        # skill index + reading order + maintenance
        └── <skill-name>/    # one directory per skill, name == directory
            └── SKILL.md     # the whole unit; no README/index alongside
```

Adding a file to `.yazhi/` needs a reason: a new top-level file must be
linked from `.yazhi/README.md` in the same PR, or it is a stray. A repo with
no repo-local skills yet keeps only `skills/README.md` there; the shared
`yazhi-skills` catalog owns the portable workflow.

## 3. Skill contract (`.yazhi/skills/<name>/SKILL.md`)

Adapted from `yazhi-skills` `skill-authoring`; scored out of 8.

### 3.1 Frontmatter

Exactly two keys: `name` (kebab-case, == directory) and `description`
(starts `Use when` + a concrete trigger scenario, ≤1024 chars, ≥2 sentences).

### 3.2 Body quality bar (8 points)

| Points | Rule |
|---|---|
| 2 | Body length 350–850 words (1 if 300–900) |
| 2 | ≥25 digits — concrete numbers, not adjectives (1 if ≥10) |
| 1 | A real table (≥6 rows) |
| 1 | ≥2 sibling skill names in backticks that exist in `.yazhi/skills/` |
| 1 | `## Anti-patterns` / `## Common failure modes` section |
| 1 | ≥3 numbered workflow steps |

Plus, by hand: 2–3 sentences of framing, specific-beats-generic (real module,
test, command), link shared rules instead of copying them.

### 3.3 What belongs where

| Knowledge | Owner |
|---|---|
| Repo-specific procedure (module, test, gate) | `.yazhi/skills/<name>/SKILL.md` |
| Portable rule (`code-designer`, `code-architect`, `org-healthy-code`) | `yazhi-skills` — link, do not copy |
| Architecture detail | `docs/` — link from the skill, keep only the decision |
| Current state / known gaps | repo `CONTEXT.md` / docs index — link, do not restate |
| Vision, mission, ownership, contribution, final goals | `YAZHI.md` |

## 4. Standard `YAZHI.md` (repo root, every Yazhi repo)

The portable identity file. Structure is identical everywhere; content is
instantiated per repo. It stays **thin**: invariants and gates live in
`AGENTS.md`, detail lives in `.yazhi/` and `docs/` — `YAZHI.md` links, never
restates, so there is one source of truth per fact.

```markdown
# YAZHI.md — <repo-name>

Status: current · Owner: <name> · Verified: <YYYY-MM-DD> against `main`
Scope: <one line: what this repo is and who consumes it>

## Vision
<the long-term change this repo serves, one or two sentences>

## Mission
<what this repo does now; 2–3 bullets, concrete>

## Ownership
<table: role | who / where | owns — federal lead, repo reviewer, contributors,
shared workflow, consumers/producers>

## Contribution
<read order + pointer to the Clean focused PR contract in AGENTS.md + shared
yazhi-skills workflow + repo-specific language/safety gates>

## Final goals
<3 numbered end goals, honest about current state>

## Read order
1. `YAZHI.md` (this file) — identity and structure
2. `AGENTS.md` — harness, hard invariants, gate
3. `.yazhi/README.md` — repo-specific internal map
4. `.yazhi/STRUCTURE.md` — the `.yazhi/` layout standard
5. `docs/README.md` — doc index; retired plans in `archives/`

## Structure (`.yazhi/` layout)
<the §2 tree, one line per row: file -> owns>

## Skills
<registry table: skill -> trigger -> produces; link `.yazhi/skills/README.md`;
point to shared yazhi-skills for portable workflow>

## Cross-repo
- Consumes: <repos + contract>
- Produced for: <repos>
- Shared skills: `yazhi-skills` (portable) — link, do not copy

## Rules for this file
- Status/Verified lines are the freshness contract.
- Specific beats generic; no secrets, prompts, corpus text, personal data.
```
