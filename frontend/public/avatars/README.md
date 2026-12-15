# Pulavar avatar assets

This folder is empty of finals on purpose: the roster and the artwork are owned in different
places, and that mismatch is worth stating before anyone drops PNGs here.

- **Who exists** — `GET /avai/capabilities` (`agents/avai/health.py` → `AGENT_CATALOG`). Not a
  constant in the frontend.
- **How a poet looks** — `frontend/src/data/pulavars.js` (`PULAVAR_DISPLAY`, keyed by id) merged
  onto the backend roster by `frontend/src/data/pulavarRoster.js`.
- **What renders today** — `avatarEmoji` (e.g. `ResearchDesk.jsx`), with `🪶` as the neutral
  fallback for a poet we have no extras for.

Every display entry carries `imageUrl: '/avatars/<id>.png'`, but **no component reads
`imageUrl` yet** — swapping emoji for artwork is a UI change (component + fallback on image
error), not an asset drop. Do both or neither; a file nobody requests is dead weight.

## Roster

| id | பெயர் | Role | Accent | Corpus verses |
|---|---|---|---|---|
| `nakkirar` | நக்கீரர் | Convener, chief critic | `#d97706` | 17 (+9 as நக்கீரனார்) |
| `avvaiyar` | ஔவையார் | Q&A, ethics, tiṇai wisdom | `#059669` | 9 (+16 as அவ்வையார்) |
| `kapilar` | கபிலர் | Poem search & recreation, Kurinji | `#2563eb` | 230 — most of any poet |
| `tholkappiyar` | தொல்காப்பியர் | Grammar, muthal/karu/uri scenarios | `#7c3aed` | — |
| `paranar` | பரணர் | Imagery & visual prompts | `#db2777` | 73 |
| `swarm` | சங்க அவை | Assembly — a glyph, not a face | `#ea580c` | — |

Accent colours double as the UI tint, so an avatar should carry its own accent rather than a
new one. Any roster change starts in `health.py`, not here.

## Reference images (`refs/`)

From Wikimedia Commons. Credit the CC BY files; the CC0 files are public domain, credited
anyway.

**Style set** — one artist (`User:Valluvar Vallalar Vattam`), monochrome line art in a circular
medallion, seated figure on a lotus plinth with a Tamil nameplate. This is the most coherent
direction for a matching set.

| File | Subject | Licence | Source |
|---|---|---|---|
| `refs/nakkirar-cc0-valluvar.jpg` | நக்கீரர் — bearded sage, rosary, palm-leaf | CC0 | [File](https://commons.wikimedia.org/wiki/File:%E0%AE%A8%E0%AE%95%E0%AF%8D%E0%AE%95%E0%AF%80%E0%AE%B0%E0%AE%B0%E0%AF%8D_(Nakkeerar).jpg) |
| `refs/avvaiyar-cc0-valluvar.jpg` | ஔவையார் — depicted **young**, palm-leaf + stylus | CC0 | [File](https://commons.wikimedia.org/wiki/File:%E0%AE%92%E0%AE%B3%E0%AE%B5%E0%AF%88%E0%AE%AF%E0%AE%BE%E0%AE%B0%E0%AF%8D_(Avvaiyar).jpg) |
| `refs/kapilar-cc0-valluvar.jpg` | கபிலர் — long hair, beard, manuscript on knee | CC0 | [File](https://commons.wikimedia.org/wiki/File:%E0%AE%95%E0%AE%AA%E0%AE%BF%E0%AE%B2%E0%AE%B0%E0%AF%8D_(Kapilar).jpg) |
| `refs/tholkappiyar-cc0-valluvar.jpg` | தொல்காப்பியர் — moustache, stylus, cadjan | CC0 | [File](https://commons.wikimedia.org/wiki/File:%E0%AE%A4%E0%AF%8A%E0%AE%B2%E0%AF%8D%E0%AE%95%E0%AE%BE%E0%AE%AA%E0%AF%8D%E0%AE%AA%E0%AE%BF%E0%AE%AF%E0%AE%B0%E0%AF%8D_(Tolkappiyar).jpg) |
| `refs/pulavar-generic-ccbysa.svg` | Generic புலவர் line-art figure | CC BY-SA 4.0 | [File](https://commons.wikimedia.org/wiki/File:%E0%AE%AA%E0%AF%81%E0%AE%B2%E0%AE%B5%E0%AE%B0%E0%AF%8D.svg) |

**Pose / drape reference**

| File | Subject | Licence | Source |
|---|---|---|---|
| `refs/avvaiyar-statue-marina-ccby4.jpg` | Avvaiyar statue, Marina Beach, Chennai | CC BY 4.0, Yercaud-elango | [File](https://commons.wikimedia.org/wiki/File:Avvaiyar_Statue-1-marina-chennai-India.jpg) |

**Gaps:** no பரணர் plate in the CC0 series, and no Avvaiyar-as-elder — the persona bio says
மூதாட்டி while the reference is young. Paranar can derive from the generic `புலவர்.svg`
line-art (change hair, add spear, drum and sea motifs for the `imagery` role). The `swarm` slot
should stay a council glyph.

## Commissioning brief

- **Format:** square 1:1, `/avatars/<id>.png` at 512×512 plus a 1024 plate, on the app's cream
  `#F9F3E6` or transparent — the Avai panels are dark, so test both.
- **Style:** keep the medallion line-art language; one tint per poet from the accent column.
- **Composition:** head-and-shoulders at the avatar crop. The UI renders 40–64 px circles; a
  full-body seated figure is unreadable that small.
- **No Tamil nameplate inside the avatar** — the plinth text is for the full-size plate only.

Prompt drafts, for image-to-image against the corresponding `refs/*.jpg`:

```
Nakkirar     line-art circular medallion portrait, elder Tamil poet-judge, long grey beard,
             rudraksha beads, angavastram over bare torso, palm-leaf and stylus, stern gaze,
             amber tint, cream background, 1:1 avatar crop
Avvaiyar     same series, elderly Tamil poetess, white hair knotted, simple cotton saree,
             walking staff and palm-leaf, warm compassionate eyes, emerald tint
Kapilar      same series, mountain poet with matted hair, kurinji blossoms, bee and honeycomb
             motif, bundle of cadjan leaves, blue tint
Tholkappiyar same series, grammarian with moustache and long hair, stacks of cadjan, stylus
             mid-inscription, precise expression, purple tint
Paranar      same series, war-poet with spear and small drum, sea wind, torn banner,
             cinematic framing, pink tint
Swarm        circular mandala glyph of five poet silhouettes around a central lamp,
             orange tint, no faces, same line-art weight
```
