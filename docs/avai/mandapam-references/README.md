# Avai Mandapam — Architectural & Megalithic Reference Packet (Atomic Review)

- **Reviewer**: `@PREETHI2107` (Preethi)
- **Status**: `draft` — ready for atomic architectural & visual sign-off
- **Branch**: `feat/avai-stellate-mandapam-refs`
- **Scope**: reference photographs, the Blender kit (`sangam-mandapam-kit.glb`), hall geometry (`mandapamPlan.js`, `mandapamStone.js`, `MandapamScene.jsx`), and mobile framing (`MandapamView.jsx`, `avai.css`).
- **Period**: the stone vocabulary comes from the references, which are medieval (Kakatiya, 12th–13th century) and later. No Sangam-era hall survives to copy; only the standing stone (REF-09 to 11) is older than the Sangam age. Treat this as an imagined அவை, not a reconstruction.

- **Provenance (open)**: no source, author or licence is recorded for the 14 third-party reference images (`REF-03` is a capture of our own page). REF-01 and REF-02 look like generated plates; REF-04, REF-05, REF-06 and REF-07 are screenshots of a web image viewer. Until that is settled, treat them as visual inspiration: they do not support a claim that any proportion here is canonical.

> **How to review atomically**: Each section below (`ATOM-01` to `ATOM-08`) maps one group of reference images directly to its 3D implementation and verification render. Reply per `ATOM-ID` using `APPROVE`, `SUGGESTION`, or `BLOCK` so individual elements can be tuned without holding up approved pieces.

- **Geometry audited at**: `5af27699` · **Re-checked for drift at**: `5f1ce1e9`

## Geometry history — why some references depict a plan we no longer draw

This packet was opened while the hall was modelled on a **stellate** (star-plan)
Kakatiya reading. Commit `894517fb` built that plan. Commit `5af27699` replaced it
with the current **straight-edged arithmetic plan** (*ratha* classification
unconfirmed — the measured profile supports neither a five- nor a seven-ratha
reading; see [`SIGNOFF.md`](SIGNOFF.md), Audit A).

Both steps are recorded here rather than rewritten, because the photographs were
collected for the stellate study — they are kept as precedent, not as evidence of
the shipped outline:

| Reference | What the image shows | Valid evidence for the shipped geometry? |
|---|---|---|
| REF-06 | Rectilinear pillared mandapam, flat slab roof, Nandi approach | **Yes** — same plan family as the shipped straight-edged outline |
| REF-07 | Stellate plan seen from above | **No** — the shipped outline is strictly straight; read as historical precedent only |
| REF-08 | Stellate plinth under restoration | **Partly** — the interlocking masonry courses are precedent; the star outline is not |

A reviewer who approves an `ATOM` is approving the implementation named in that
`ATOM`'s **Files** line, not the plan drawn in every photograph beside it. The
`ATOM` sections below were written against the stellate study; where a number in
them no longer matches `5f1ce1e9`, `SIGNOFF.md` now says so explicitly instead of
quietly carrying the old figure.

---

## ATOM-01 — Sacred Proportions, Pancharatha Layout & Carved Kirtimukha Decor

- **What was extracted**: A stepped courtyard perimeter whose middle third stands out on every side (20 corner points; an earlier note gave its modules as `2-6-6-6-2 = 20`, which neither adds up nor matches the outline), *Stambha Lakṣaṇa* pillar canon, `3 : 6 : 6 : 1/2 : 6` *Kalasha* finial, `5 : 1 : 3 : 2` double-tier *Padmapītha* lotus pedestal, and 5 WebP decor chunks (`decor-frieze.webp`, `decor-medallion.webp`, `decor-scroll-l.webp`, `decor-scroll-r.webp`, `decor-lotus-drop.webp`).
- **Explicitly excluded**: The reclining Purusha/Buddha figure inside the mandala diagram is **not** modeled.
- **Files**: `mandapamPlan.js` (`pancharathaOutline`), `build_sangam_mandapam.py` (`add_kalasha_finial`, `build_padmapitha_ring`), `frontend/public/brand/avai/textures/decor-*.webp`.

| REF-01: Vastu Layout, Stambha, Kalasha & Padmapitha | REF-02: Kirtimukha Decor Source |
| :---: | :---: |
| ![REF-01](refs/ref-01-vastu-stambha-kalasha-padma.jpg) | ![REF-02](refs/ref-02-kirtimukha-decor-source.jpg) |

---

## ATOM-02 — 30 Pillars on One 10 m Grid, Straight `2 : 4 : 8 : 4 : 2` Edges & Stone Bricks

- **Grid**: a 6 × 6 grid of points, 10 m apart, centred on the lamp. Of its 36 points the middle 4 stay open for the debate court, and 2 more on the entry side stay open as the doorway: `36 − 4 − 2 = 30`. A lotus bud hangs from the beam where each of those two would stand.
- **Edges**: both roofs and the plinth use one straight stepped outline. Each side is 20 units and divides exactly `2 : 4 : 8 : 4 : 2`, which a test measures.
- **Stone bricks**: separate blocks with worn edges, laid in running bond and toothed at the corners. They make the plinth wall (four courses), the stepped courses under the lotus, and a low courtyard wall open at the four axes. Stairs, beams and roofs carry a matching stone-brick surface.
- **Plinth (REF-08)**: footing, lotus curve, brick wall, roll, recessed neck with the carved frieze, floor edge; 3.6 m high with true mitred corners.
- **Lattice**: 16 open eight-point-star ceilings between the low and the tall pillars, and a modelled lattice parapet, 40 panels to a side on each roof.
- **Files**: `mandapamPlan.js`, `mandapamStone.js`, `build_sangam_mandapam.py` (`build_jali_coffer`, `build_jali_rail`, `build_kudu_arch`).

| REF-06: Kakatiya Front Elevation | REF-07: Kakatiya Stellate Aerial | REF-08: Stellate Construction Reference |
| :---: | :---: | :---: |
| ![REF-06](refs/ref-06-kakatiya-mandapam-front.jpg) | ![REF-07](refs/ref-07-kakatiya-stellate-aerial.jpg) | ![REF-08](refs/ref-08-kakatiya-stellate-construction.jpg) |

---

## ATOM-03 — Carved Block-and-Neck Pillars & Cusped Arches

- **Pillars (REF-01, REF-12)**: stepped footing, turned-down lotus, then square blocks carved with an eight-petal lotus or a cut gem, fluted and eight-sided drums with beaded rings, and a pot-and-petal capital with four curled brackets. 20 outer pillars stand 10 m high and 10 inner ones 18 m; the taller model has more drums, not stretched ones.
- **Arches (REF-04, REF-05)**: a scalloped arch in every bay, with a raised rib, a boss on each cusp and a hanging bud. The tall pillars carry arches at both roof levels: 20 + 12 + 12 = 44.
- **Files**: `build_sangam_mandapam.py` (`build_bay_pillar`, `build_hanging_lotus`, `build_torana_arch`), `mandapamPlan.js` (`gridPoints`, `pillarPlacements`, `archPlacements`).

| REF-04: Open Airy Torana Colonnade | REF-05: Twin S-Curved Torana Brackets | REF-12: Carved Saduram-Kattu Pillars |
| :---: | :---: | :---: |
| ![REF-04](refs/ref-04-colonnade-torana-arches-interior.jpg) | ![REF-05](refs/ref-05-torana-s-bracket-closeup.jpg) | ![REF-12](refs/ref-12-pillars-saduram-kattu.jpg) |

---

## ATOM-04 — Open Tiers & Roofline

- **Open sky**: one continuous floor under two roofs. The tall inner pillars rise through the low roof to carry the high one, with a sky shaft over the debate circle.
- **Roofline**: curved drooping eaves with a repeating horseshoe arch, 24 miniature shrines on the roof corners (REF-15), and three stepped courses of stone brick closing in under the lotus.
- **Files**: `mandapamStone.js`, `mandapamPlan.js` (`CROWN_COURSES`, `haraKutaPlacements`).

| REF-13: Stepped Colonnade Terraces | REF-14: Concentric Hollow Shaft & Corner Finials | REF-15: Karṇāṭa Drāviḍa Progressive Multiplication |
| :---: | :---: | :---: |
| ![REF-13](refs/ref-13-stepped-colonnade-terraces.jpg) | ![REF-14](refs/ref-14-octagonal-hollow-tiers.jpg) | ![REF-15](refs/ref-15-karnata-dravida-progressive-multiplication.jpg) |

---

## ATOM-05 — Ancient Tamil Megalithic Anthropomorphic AVAI Monolith (Refined Small Emblem Inside Bigger Floating Bubble)

- **Silhouette**: measured off the REF-10 photograph — deep square wings lifting slightly at the tips, slender waist, wide flared foot.
- **Lotus**: 144 petals in six rows of 24 round 144 stamens. Each row stands more upright than the one outside it and covers its gaps. Every petal has nine ribs, a rippled margin, a curled point and forked veins.
- **Placement**: 8 m tall inside the 31 m Bubble, which is about half as wide as the hall. It sways instead of spinning, so it never turns edge-on. A 5.6 m copy stands on the south-west plinth.
- **Files**: `scripts/blender/build_sangam_mandapam.py` (`build_avai_monolith`), `mandapamPlan.js` (`BUBBLE`), `MandapamScene.jsx`.

| REF-09: Mottur Megalithic Monolith A | REF-10: Front Winged Silhouette B | REF-11: Weathered Stone Relief & Thickness |
| :---: | :---: | :---: |
| ![REF-09](refs/ref-09-avai-monolith-mottur-a.jpg) | ![REF-10](refs/ref-10-avai-monolith-mottur-b.jpg) | ![REF-11](refs/ref-11-avai-monolith-stone-texture.jpg) |

---

## ATOM-06 — Āgama Breathability, Axial Sūtra & Four Vāstu Koṇas

- **Checked by `mandapamPlan.test.js`**:
  - all 30 pillars on the 10 m grid, no two on one point, each under its own roof, with the doorway on the entry axis;
  - every arch lands on two grid points; every side measures `2 : 4 : 8 : 4 : 2`;
  - plinth bricks fill each course with no gap or overlap, and joints never line up between courses;
  - no petal touches the Bubble.
- **Site**:
  - Axial *Sūtra*: *Makara-Torana* (`72 m`) → bronze *Dhvajastambha* (`61 m`) → lotus *Balipīṭha* (`43.5 m`) → `12 m` *Sopāna* stairs → *Brahmasthāna* Debate Circle (`r = 12.2 m`).
  - Four diagonal *Vāstu Koṇas* (`r = 62 m`): *Īśānya* stepped granite *Teppakulam* + *Neerazhi* pavilion, *Āgneya* oil-lamp fire shrine, *Nairṛtya* grounded `AvaiMonolith` stone plinth, *Vāyavya* open 4-pillar breeze pavilion.

---

## ATOM-07 — Mobile Portrait Full View & Compact Single-Row HUD

- **Problem shown in REF-03**: On narrow mobile viewports, fixed vertical FOV cropped the left/right edges of the Mandapam and pushed the Floating Bubble behind the 2-row viewpoint chip bar.
- **Fix**: Aspect-aware camera distance/target compensation in `viewCameraGoal(view, aspect)`, single-row horizontal scrollable `.av-space-views`, and a mobile `.av-space-dock` that stays clear of the stone switch.
- **Full screen**: the side panel is gone. It repeated the அகம் / புறம் switch in the header and the கேள் and அவை tabs, so the hall now has the whole screen. Zones open from their labels in the உலகம் view.
- **Files**: `MandapamView.jsx`, `MandapamScene.jsx`, `avai.css`.

| Before (REF-03) | After — Mobile Puram (Day) | After — Mobile Agam (Night) |
| :---: | :---: | :---: |
| ![REF-03](refs/ref-03-mobile-fullview-before.jpg) | ![Mobile Puram](renders/render-05-mobile-puram.png) | ![Mobile Agam](renders/render-06-mobile-agam.png) |

---

## ATOM-08 — Live 3D Verification Renders (Blender Kit + Desktop WebGL)

| Blender Kit: Bay Modules, Petal & Standing Stone | Interior: Debate Circle & Arches |
| :---: | :---: |
| ![Blender Kit](renders/render-01-blender-kit-closeup.png) | ![Interior](renders/render-04-desktop-interior.png) |

| Desktop Full View — Puram (Day) | Desktop Full View — Agam (Night) |
| :---: | :---: |
| ![Desktop Puram](renders/render-02-desktop-puram.png) | ![Desktop Agam](renders/render-03-desktop-agam.png) |

---

## Reference photography vs generated renders

This packet holds **two different kinds of image**, and they must not be read as
the same thing.

**`refs/` — 14 external reference images and 1 capture of our own page.** These
are mostly not photographs taken for this project, and they do not all show one
building. What the files themselves show, measured rather than assumed:

- `REF-01` is a **generated plate, not a photograph**: an engraved-style sheet of
  the Vastu Purusha mandala, Kalasha finial, Stambha and Padma proportions and a
  Kirtimukha motif, with garbled Devanagari labels and a `2-6-6-6-2` run labelled
  `20`. `REF-02` is the same Kirtimukha motif at its own size.
- `REF-03` is a screenshot of **this project's own** `/avai/mandapam` page, used
  as a *before* frame. It is not third-party material at all.
- `REF-04`, `REF-05`, `REF-06` and `REF-07` are **screenshots of a web image
  viewer**, not supplied originals. `REF-04` (`1,448 × 1,086`), `REF-06`
  (`622 × 415`) and `REF-07` (`735 × 352`) carry an on-frame size badge; a Lens
  icon is visible in `REF-04` and `REF-06` only (none in frame on `REF-05` or
  `REF-07`; `REF-05` shares the same dark viewer framing with no badge).
- `REF-08` is a **photograph of the monument under restoration**, with
  scaffolding in frame.
- `REF-09`…`REF-11` are **photographs of standing stones**; `REF-12` a carved
  colonnade; `REF-13` stepped terraces over a sunken courtyard; `REF-14` the
  octagonal hollow seen from above. All photographs, not renders.
- `REF-15` is a **photo/scan of a printed book page** — a figure headed *Karṇāṭa
  Drāviḍa* / *Nāgara* with *Progressive Multiplication* and *Expanding
  Repetition*. Being a scan of a publication, it is third-party material even
  though the file itself says nothing about it.

None of the 15 carries a source, author, licence, or date in its bytes. Their
provenance status is recorded, row by row, in [`PROVENANCE.md`](PROVENANCE.md):
the **14 third-party files are `UNVERIFIED`**, and `REF-03` is `PROJECT-OWNED`.

**`renders/` — 6 project-generated plates.** These are **generated by this
repository**: one Blender Cycles kit render and five captures of our own build at
stated viewports (1366×840 desktop, 390×844 mobile). All six were regenerated in
`88e59a7e`. They are evidence of *what our build produces*, never evidence of
where a reference image came from, and they are not photographs of a real
building.

Two consequences for review:

1. A render compared against a reference image is a **design judgement**, not a
   provenance claim. Approving a visual match does not establish that the
   reference image is legitimate to hold.
2. `REF-03` and the six renders are this project's own output and carry no
   third-party rights; the other fourteen reference images are the open question
   recorded in [`PROVENANCE.md`](PROVENANCE.md).
