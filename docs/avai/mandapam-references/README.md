# Avai Mandapam — Architectural & Megalithic Reference Packet (Atomic Review)

- **Reviewer**: `@PREETHI2107` (Preethi)
- **Status**: `draft` — ready for atomic architectural & visual sign-off
- **Branch**: `feat/avai-stellate-mandapam-refs`
- **Scope**: Reference photography, architectural grammar plates, 3D Blender kit (`sangam-mandapam-kit.glb`), the straight-edged arithmetic plan for the three-tier hollow Mandapam geometry (*ratha* classification unconfirmed — see `ATOM-02`; `mandapamPlan.js`, `MandapamScene.jsx`), and mobile full-view framing (`MandapamView.jsx`, `avai.css`).
- **Geometry audited at**: `5af27699`

> **How to review atomically**: Each section below (`ATOM-01` to `ATOM-08`) maps one group of reference images directly to its 3D implementation and verification render. Reply per `ATOM-ID` using `APPROVE`, `SUGGESTION`, or `BLOCK` so individual elements can be tuned without holding up approved pieces.

---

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
image files keep their original `-stellate-` names because they are preserved
unmodified; the captions in this file are the authoritative labels, not the
filenames.

---

## ATOM-01 — Sacred Proportions, Courtyard Layout (*Pancharatha* is the inherited title — classification unconfirmed) & Carved Kirtimukha Decor

- **What was extracted**: Stepped courtyard perimeter (`pancharathaOutline` — *Pancharatha* is the inherited title and the symbol name, **not a verified classification**; the outline measures 20 vertices, outer half `80 m`, arms projecting `+10 m` to a `180 m` span, central bay half-width `0.34 × outer = 27.2 m`, and three distinct depth planes, which is *consistent with* a five-offset reading but does not establish it — see the criterion in [`SIGNOFF.md`](SIGNOFF.md), Audit A), *Stambha Lakṣaṇa* pillar canon, `3 : 6 : 6 : 1/2 : 6` *Kalasha* finial, `5 : 1 : 3 : 2` double-tier *Padmapītha* lotus pedestal, and 5 WebP decor chunks (`decor-frieze.webp`, `decor-medallion.webp`, `decor-scroll-l.webp`, `decor-scroll-r.webp`, `decor-lotus-drop.webp`).
- **Correction (audit)**: this section previously stated the module string `2-6-6-6-2 = 20`. That string sums to `22`, and `pancharathaOutline` encodes no module sequence to check it against — it is built from `OUTER_HALF = 80`, `PROJECTION = 10` and a `0.34` central-bay factor. The sequence is recorded as **UNVERIFIED** rather than restated.
- **Explicitly excluded**: The reclining Purusha/Buddha figure inside the mandala diagram is **not** modeled.
- **Files**: `mandapamPlan.js` (`pancharathaOutline`), `build_sangam_mandapam.py` (`add_kalasha_finial`, `build_padmapitha_ring`), `frontend/public/brand/avai/textures/decor-*.webp`.

| REF-01: Vastu Layout, Stambha, Kalasha & Padmapitha | REF-02: Kirtimukha Decor Source |
| :---: | :---: |
| ![REF-01](refs/ref-01-vastu-stambha-kalasha-padma.jpg) | ![REF-02](refs/ref-02-kirtimukha-decor-source.jpg) |

---

## ATOM-02 — Straight-Edged Arithmetic Plan (nine divisions, five depth planes, `= 20` modules; *ratha* classification unconfirmed) & Ornamental Jali Mesh

- **What was extracted**: Strictly straight 90° orthogonal stepped perimeter — **nine divisions** of `0.4 : 0.4 : 2.0 : 3.2 : 8.0 : 3.2 : 2.0 : 0.4 : 0.4` module widths (sum `= 20`, one module `= 2 × halfSize / 20`) across **five depth planes** (measured `31.40 / 56.52 / 72.22 / 75.36 / 78.50 m` at `halfSize = PODIUM[0].radius = 78.5`; module widths are scale-invariant — do not mix the two scales, see [`SIGNOFF.md`](SIGNOFF.md), Audit A) — over all 5 interlocking *Adhiṣṭhāna* masonry courses (`157 m` across, `PODIUM_TOP = 3.0 m`), 3 straight flat open-ring roofs with orthogonal coffered granite ribs, straight rectilinear colonnade rows (`140 + 100 + 60 = 300`), and perforated carved stone ornamental *Jali* diamond-rosette lattice mesh screens wrapping every straight outer parapet, inner gallery rail, and clerestory frieze.
- **Correction (audit)**: this section previously stated the module string `2 : 4 : 8 : 4 : 2 = 20` — a five-bay profile that sums correctly but does not describe `arithmeticOutline`, which steps through **five depth planes and nine horizontal divisions per face**. The sequence above was measured by sampling the polygon's outward extent in `arithmeticOutline(halfSize)`, not read off a comment; the 8-module central bay and the two 0.4-module corner notches are the parts no *ratha* string above accounted for. The *Saptaratha* label is therefore **unconfirmed** by the geometry, and no other *ratha* classification is asserted in its place: five distinct depth planes are not five *rathas*, and the measured profile is monotone (no projection/recess alternation to count). Which canon was intended needs the author's confirmation. Sixteen vertices of that outline per tier (16 × 3 = 48) are the *Hāra Kūṭa* seat positions (`haraKutaPlacements`).
- **Files**: `mandapamPlan.js` (`arithmeticOutline`, `squareOutline`, `PODIUM`, `PILLAR_LAYERS`), `mandapamMaterials.js` (`buildOrnamentalJaliMesh`), `MandapamScene.jsx` (`arithmeticShape`, `buildPerimeterMeshRibbon`).

| REF-06: Kakatiya Front Elevation | REF-07: Kakatiya Stellate Aerial (historical precedent — *not* the shipped outline) | REF-08: Stellate Construction Reference (masonry precedent only) |
| :---: | :---: | :---: |
| ![REF-06](refs/ref-06-kakatiya-mandapam-front.jpg) | ![REF-07](refs/ref-07-kakatiya-stellate-aerial.jpg) | ![REF-08](refs/ref-08-kakatiya-stellate-construction.jpg) |

---

## ATOM-03 — Carved Saduram-Kattu Pillars & Twin S-Curved Torana Bracket Arches

- **What was extracted**: Stacked square carved *Saduram* blocks alternating with octagonal *Kattu* waists, heavy capital corbels, and twin undulating S-curved *Ilika-Valana* / *Torana* bracket arches springing tangentially between adjacent columns across all 300 full-height *thoons*.
- **Files**: `scripts/blender/build_sangam_mandapam.py` (`add_torana_s_bracket`, `build_sangam_pillar`, `build_strong_peak_pillar`).

| REF-04: Open Airy Torana Colonnade | REF-05: Twin S-Curved Torana Brackets | REF-12: Carved Saduram-Kattu Pillars |
| :---: | :---: | :---: |
| ![REF-04](refs/ref-04-colonnade-torana-arches-interior.jpg) | ![REF-05](refs/ref-05-torana-s-bracket-closeup.jpg) | ![REF-12](refs/ref-12-pillars-saduram-kattu.jpg) |

---

## ATOM-04 — Hollow Concentric Open-Sky Tiers & Karṇāṭa Drāviḍa Progressive Multiplication

- **What was extracted**: One continuous hollow *Adhiṣṭhāna* floor (`y = 3.0 m`) with zero intermediate blocking slabs, open-to-sky *Pradakṣiṇa* breathing corridors between concentric *Prākāras* (`5.0 m` between tier 1 and tier 2, `4.5 m` between tier 2 and tier 3 — `prev.canopyInner − canopyOuter`), a `33 m` open *Brahmasthāna* skylight shaft (`2 × canopyInner = 2 × 16.5 m`) looking down to the central floor, and `48` sculpted miniature *DravidaKuta* shrines (`16 × 3` tiers) crowning the straight parapet corners and *Bhadra* step vertices per *Karṇāṭa Drāviḍa* progressive *Hāra* multiplication.
- **Correction (audit)**: this section previously stated a `35 m` shaft and "two `5.0 m` corridors", and described the Kūṭas as crowning "every **star** peak". The shipped plan has no star peaks (see *Geometry history* above); the shaft is `33 m` and the corridors are `5.0 m` / `4.5 m`.
- **Files**: `scripts/blender/build_sangam_mandapam.py` (`build_dravida_kuta`), `mandapamPlan.js` (`haraKutaPlacements`), `MandapamScene.jsx`.

| REF-13: Stepped Colonnade Terraces | REF-14: Concentric Hollow Shaft & Corner Finials | REF-15: Karṇāṭa Drāviḍa Progressive Multiplication |
| :---: | :---: | :---: |
| ![REF-13](refs/ref-13-stepped-colonnade-terraces.jpg) | ![REF-14](refs/ref-14-octagonal-hollow-tiers.jpg) | ![REF-15](refs/ref-15-karnata-dravida-progressive-multiplication.jpg) |

---

## ATOM-05 — Ancient Tamil Megalithic Anthropomorphic AVAI Monolith (Refined Small Emblem Inside Bigger Floating Bubble)

- **What was extracted**: Solid 3D hand-hewn granite silhouette of the Mottur / Udaiyarnatham megalithic anthropomorphic monolith — rounded stone head, sweeping winged outstretched arms with concave arched undersides, slender waist, wide flared base, and beveled granite thickness.
- **Placement**: Mounted as a **refined small centered centerpiece** (`10.5 m` tall) floating serenely inside a **larger `39 m`-diameter (`radius = 19.5 m`) luminous Floating AVAI Bubble** (`floatGap = 3.2 m` above the *Padmapītha* lotus crown), and echoed at grounded scale (`5.6 m`) on the *Nairṛtya* heritage plinth.
- **Files**: `scripts/blender/build_sangam_mandapam.py` (`build_avai_monolith`), `mandapamPlan.js` (`BUBBLE`), `MandapamScene.jsx`.

| REF-09: Mottur Megalithic Monolith A | REF-10: Front Winged Silhouette B | REF-11: Weathered Stone Relief & Thickness |
| :---: | :---: | :---: |
| ![REF-09](refs/ref-09-avai-monolith-mottur-a.jpg) | ![REF-10](refs/ref-10-avai-monolith-mottur-b.jpg) | ![REF-11](refs/ref-11-avai-monolith-stone-texture.jpg) |

---

## ATOM-06 — Āgama Breathability, Axial Sūtra & Four Vāstu Koṇas

- **Invariants enforced by `mandapamPlan.test.js`**:
  - `300` full-height heavy *thoons* (`140 + 100 + 60`) with `≥ 4.3 m` nearest-neighbour *Mānasāra* intercolumniation (the assertion is `dist >= 4.3`) and straight rectilinear colonnade rows.
  - Wide `8.8–10.0 m` unobstructed cardinal *Mahā-mārga* avenues (`aisleMetres` `4.4–5.0` half-width).
  - Axial *Sūtra*: *Makara-Torana* (`104 m`) → bronze *Dhvajastambha* (`93 m`) → lotus *Balipīṭha* (`86.5 m`) → grand `12.2 m` *Sopāna* stairs → *Brahmasthāna* Debate Circle (`r = 14.2 m`).
  - Four diagonal *Vāstu Koṇas* (`r = 96 m`): *Īśānya* stepped granite *Teppakulam* + *Neerazhi* pavilion, *Āgneya* oil-lamp fire shrine, *Nairṛtya* grounded `AvaiMonolith` stone plinth, *Vāyavya* open 4-pillar breeze pavilion.

---

## ATOM-07 — Mobile Portrait Full View & Compact Single-Row HUD

- **Problem shown in REF-03**: On narrow mobile viewports, fixed vertical FOV cropped the left/right edges of the Mandapam and pushed the Floating Bubble behind the 2-row viewpoint chip bar.
- **Fix**: Aspect-aware camera distance/target compensation in `viewCameraGoal(view, aspect)`, tall `.av-mandapam-viewport` (`min(70svh, 38rem)`), single-row horizontal scrollable `.av-space-views`, and centered mobile `.av-space-dock`.
- **Files**: `MandapamView.jsx`, `MandapamScene.jsx`, `avai.css`.

| Before (REF-03) | After — Mobile Puram (Day) | After — Mobile Agam (Night) |
| :---: | :---: | :---: |
| ![REF-03](refs/ref-03-mobile-fullview-before.jpg) | ![Mobile Puram](renders/render-05-mobile-puram.png) | ![Mobile Agam](renders/render-06-mobile-agam.png) |

---

## ATOM-08 — Live 3D Verification Renders (Blender Kit + Desktop WebGL)

> **Evidence caveat (audit)**: `render-01` (the Blender kit close-up) was committed in
> `c7afd135`, **before** `18bb74c8` added `build_avai_monolith`, `build_dravida_kuta` and
> `add_torana_s_bracket` — the three elements that render is captioned as auditing. It has
> not been regenerated since. `render-02`–`render-06` *were* regenerated in `5af27699` and do
> match the shipped geometry.

| Blender Cycles Kit Audit (`AvaiMonolith`, `DravidaKuta`, S-Bracket Pillars) | Interior Brahmasthāna & S-Curved Torana Colonnade |
| :---: | :---: |
| ![Blender Kit](renders/render-01-blender-kit-closeup.png) | ![Interior](renders/render-04-desktop-interior.png) |

| Desktop Full View — Puram (Day) | Desktop Full View — Agam (Night) |
| :---: | :---: |
| ![Desktop Puram](renders/render-02-desktop-puram.png) | ![Desktop Agam](renders/render-03-desktop-agam.png) |

---

**Packet contents** — this file indexes the packet. [`PROVENANCE.md`](PROVENANCE.md)
records the source and licence status of every image linked above: all 15
reference photographs are currently `UNVERIFIED`, so the packet is internal
review material only.

[`SIGNOFF.md`](SIGNOFF.md) is the durable sign-off matrix: it records, per `ATOM`,
what a committed test actually verifies, what is only partly verified, and what
nobody has checked — so the sign-off does not disappear with this pull request.
