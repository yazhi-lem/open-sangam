# Avai Mandapam — Architectural & Megalithic Reference Packet (Atomic Review)

- **Reviewer**: `@PREETHI2107` (Preethi)
- **Status**: `draft` — ready for atomic architectural & visual sign-off
- **Branch**: `feat/avai-stellate-mandapam-refs`
- **Scope**: Reference photography, architectural grammar plates, 3D Blender kit (`sangam-mandapam-kit.glb`), Kakatiya stellate 3-tier hollow Mandapam geometry (`mandapamPlan.js`, `MandapamScene.jsx`), and mobile full-view framing (`MandapamView.jsx`, `avai.css`).

> **How to review atomically**: Each section below (`ATOM-01` to `ATOM-08`) maps one group of reference images directly to its 3D implementation and verification render. Reply per `ATOM-ID` using `APPROVE`, `SUGGESTION`, or `BLOCK` so individual elements can be tuned without holding up approved pieces.

---

## ATOM-01 — Sacred Proportions, Pancharatha Layout & Carved Kirtimukha Decor

- **What was extracted**: Stepped *Pancharatha* (`2-6-6-6-2 = 20`) courtyard perimeter, *Stambha Lakṣaṇa* pillar canon, `3 : 6 : 6 : 1/2 : 6` *Kalasha* finial, `5 : 1 : 3 : 2` double-tier *Padmapītha* lotus pedestal, and 5 WebP decor chunks (`decor-frieze.webp`, `decor-medallion.webp`, `decor-scroll-l.webp`, `decor-scroll-r.webp`, `decor-lotus-drop.webp`).
- **Explicitly excluded**: The reclining Purusha/Buddha figure inside the mandala diagram is **not** modeled.
- **Files**: `mandapamPlan.js` (`pancharathaOutline`), `build_sangam_mandapam.py` (`add_kalasha_finial`, `build_padmapitha_ring`), `frontend/public/brand/avai/textures/decor-*.webp`.

| REF-01: Vastu Layout, Stambha, Kalasha & Padmapitha | REF-02: Kirtimukha Decor Source |
| :---: | :---: |
| ![REF-01](refs/ref-01-vastu-stambha-kalasha-padma.jpg) | ![REF-02](refs/ref-02-kirtimukha-decor-source.jpg) |

---

## ATOM-02 — Straight-Edged Arithmetic Saptaratha Plan (`2-4-8-4-2 = 20`) & Ornamental Jali Mesh

- **What was extracted**: Strictly straight 90° orthogonal stepped *Saptaratha* (`2 : 4 : 8 : 4 : 2 = 20`) perimeter across all 5 interlocking *Adhiṣṭhāna* masonry courses (`157 m` across, `PODIUM_TOP = 3.0 m`), 3 straight flat open-ring roofs with orthogonal coffered granite ribs, straight rectilinear colonnade rows (`140 + 100 + 60 = 300`), and perforated carved stone ornamental *Jali* diamond-rosette lattice mesh screens wrapping every straight outer parapet, inner gallery rail, and clerestory frieze.
- **Files**: `mandapamPlan.js` (`arithmeticOutline`, `squareOutline`, `PODIUM`, `PILLAR_LAYERS`), `mandapamMaterials.js` (`buildOrnamentalJaliMesh`), `MandapamScene.jsx` (`arithmeticShape`, `buildPerimeterMeshRibbon`).

| REF-06: Kakatiya Front Elevation | REF-07: Kakatiya Stellate Aerial | REF-08: Stellate Construction Reference |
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

- **What was extracted**: One continuous hollow *Adhiṣṭhāna* floor (`y = 3.0 m`) with zero intermediate blocking slabs, two `5.0 m` open-to-sky *Pradakṣiṇa* breathing corridors between concentric *Prākāras*, a `35 m` open *Brahmasthāna* skylight shaft looking down to the central floor, and `48` sculpted miniature *DravidaKuta* shrines (`16 × 3` tiers) crowning every star peak per *Karṇāṭa Drāviḍa* progressive *Hāra* multiplication.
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
  - `300` full-height heavy *thoons* (`140 + 100 + 60`) with `≥ 4.2 m` *Mānasāra* intercolumniation and 4-quadrant *Pāda-Vinyāsa* symmetry.
  - Wide `8.8–10.0 m` unobstructed cardinal *Mahā-mārga* avenues.
  - Axial *Sūtra*: *Makara-Torana* (`104 m`) → bronze *Dhvajastambha* (`93 m`) → lotus *Balipīṭha* (`86.5 m`) → grand `12.2 m` *Sopāna* stairs → *Brahmasthāna* Debate Circle (`r = 15 m`).
  - Four diagonal *Vāstu Koṇas* (`r = 90 m`): *Īśānya* stepped granite *Teppakulam* + *Neerazhi* pavilion, *Āgneya* oil-lamp fire shrine, *Nairṛtya* grounded `AvaiMonolith` stone plinth, *Vāyavya* open 4-pillar breeze pavilion.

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

| Blender Cycles Kit Audit (`AvaiMonolith`, `DravidaKuta`, S-Bracket Pillars) | Interior Brahmasthāna & S-Curved Torana Colonnade |
| :---: | :---: |
| ![Blender Kit](renders/render-01-blender-kit-closeup.png) | ![Interior](renders/render-04-desktop-interior.png) |

| Desktop Full View — Puram (Day) | Desktop Full View — Agam (Night) |
| :---: | :---: |
| ![Desktop Puram](renders/render-02-desktop-puram.png) | ![Desktop Agam](renders/render-03-desktop-agam.png) |
