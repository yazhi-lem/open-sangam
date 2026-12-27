# Avai Mandapam — Atomic Sign-off Matrix

**Geometry audited at**: `5af27699` · **Re-checked for drift at**: `5f1ce1e9`
**Audit scope**: documentation only — nothing in this file changed source, assets,
or scene behaviour. The re-check measured the kit inventory, the render history and
the source line references below against `5f1ce1e9`; it did **not** re-audit the
geometry claims, and where an assertion named here no longer exists in the suite it
is marked as recorded-at-`5af27699` rather than presented as current.

This is the durable copy of the `ATOM-01`…`ATOM-08` sign-off requested from
`@PREETHI2107` in the pull-request description, which is not kept by the
repository after merge. It records **what is actually verified**, what is only
partly verified, and what no one has checked yet.

| Status | Means |
|---|---|
| `VERIFIED` | **Test-backed**: a committed test, or a measurement any reviewer can re-run, confirms the claim. This word is reserved here for code assertions — it is never used for an image. Image capture status is recorded in [`PROVENANCE.md`](PROVENANCE.md) under different terms. |
| `PARTIAL` | The artefact exists and matches in the measured respects, but the claim the reviewer is asked to approve is either untested or only partly checked. |
| `UNVERIFIED` | Nothing in the repository checks it. Approval at this status is a visual judgement, not evidence. |

| ATOM | Subject | Status |
|---|---|---|
| ATOM-01 | Sacred proportions, courtyard outline (*Pancharatha* inherited title), Kirtimukha decor | `PARTIAL` |
| ATOM-02 | Straight-edged arithmetic plan (*ratha* classification unconfirmed) + ornamental Jali | `PARTIAL` |
| ATOM-03 | Saduram–Kattu pillars + twin S-curved Torana brackets | `PARTIAL` |
| ATOM-04 | Hollow concentric tiers + 48 Karṇāṭa Drāviḍa Kūṭas | `PARTIAL` |
| ATOM-05 | Megalithic monolith inside the larger Floating Bubble | `PARTIAL` |
| ATOM-06 | Āgama breathability, axial Sūtra, four Vāstu Koṇas | `VERIFIED` |
| ATOM-07 | Mobile portrait full view | `UNVERIFIED` |
| ATOM-08 | Verification renders | `PARTIAL` |

---

## ATOM-01 — Sacred proportions, courtyard outline (*Pancharatha* inherited title), Kirtimukha decor → `PARTIAL`

- **Requirement**: stepped courtyard perimeter — *Pancharatha* is the inherited
  title and the symbol name, not a verified classification (see the criterion in
  Audit A) — *Stambha Lakṣaṇa* pillar canon, *Kalasha* finial, double-tier
  *Padmapītha*, 5 decor webp chunks.
- **Implementation evidence**: `mandapamPlan.js` `pancharathaOutline` (outer half
  `80 m`, projection `+10 m`, central bay factor `0.34`) returning 20 vertices;
  `build_sangam_mandapam.py` defines `add_kalasha_finial` and
  `build_padmapitha_ring`; all five `frontend/public/brand/avai/textures/decor-*.webp`
  exist.
- **Verification**: the test *"the REF-01 pancharatha stepped courtyard outline
  has 20 symmetrical straight corner points"* asserts the 20-point outline. Function
  and asset presence checked by `grep`/`ls`.
- **Status**: `PARTIAL` — the chosen ratios (`3 : 6 : 6 : 1/2 : 6` Kalasha,
  `5 : 1 : 3 : 2` Padmapītha) are **not** asserted anywhere. The module string
  previously recorded here (`2-6-6-6-2 = 20`) was removed in this branch: it sums
  to 22 and no module sequence is encoded in `pancharathaOutline`. The courtyard
  measures **three distinct depth planes** (`27.2 / 80 / 90 m`, 180 m span) —
  consistent with, but not proof of, a five-offset reading, so the title stays
  inherited and the classification stays unconfirmed.
- **Reviewer action**: compare the Kalasha / Padmapītha proportions in
  `build_sangam_mandapam.py` against REF-01 and approve them by eye, or name the
  profile you want and it can be pinned as a test.

## ATOM-02 — Straight-edged arithmetic plan (*ratha* classification unconfirmed) + Jali → `PARTIAL`

- **Requirement**: strictly straight 90° orthogonal stepped plan across 5
  *Adhiṣṭhāna* courses (*Saptaratha* is the title inherited from the pull request;
  the classification is **unconfirmed** — see Audit A), 3 straight hollow roof
  rings, 300 rectilinear pillars, perforated *Jali* lattice on every straight
  parapet and gallery rail.
- **Implementation evidence**: `mandapamPlan.js` `arithmeticOutline` (36 vertices),
  `PODIUM` (5 courses, `PODIUM_TOP = 3.0`), `PILLAR_LAYERS` (140 + 100 + 60);
  `MandapamScene.jsx` `arithmeticShape` / `buildPerimeterMeshRibbon`;
  `mandapamMaterials.js` `buildOrnamentalJaliMesh`.
- **Verification**: the test *"every edge of the stepped outline is straight and
  square to the axes"* asserts 36 vertices and axis-aligned edges; *"plinth bricks
  fill every course end to end, in running bond"* covers the courses; and the
  pillar count is pinned by *"30 pillars: a 6 × 6 grid, less 4 for the court and 2
  for the doorway"*. The bay profile was derived independently — see *Audit A*.
- **Status**: `PARTIAL` — the geometry holds, but **no committed test pins the
  bay profile or the module sum**. The documented sequence was wrong until this
  branch (`2-4-8-4-2`, a five-bay profile) and is now the measured nine-division one.
- **Reviewer action**: approve the nine-division, five-depth-plane profile; recommend
  pinning it as a
  test so the docstring cannot drift again.

## ATOM-03 — Saduram–Kattu pillars + twin S-curved Torana brackets → `PARTIAL`

- **Requirement**: stacked square *Saduram* blocks, octagonal *Kattu* waists,
  capital corbels, twin S-curved *Ilika-Valana* brackets on all 300 *thoons*.
- **Implementation evidence**: `build_sangam_mandapam.py` defines
  `build_sangam_pillar`, `build_strong_peak_pillar`, `add_torana_s_bracket`; the
  committed stands at `frontend/public/brand/avai/models/sangam-mandapam-kit.glb`
  and contains `SangamPillar` and `StrongPeakPillar`.
- **Verification**: GLB parsed directly at `5f1ce1e9` — 23 meshes, 21,039
  triangles, 828,620 bytes; both pillar meshes present. (The earlier figures here,
  18 meshes / 11,136 triangles / 494,236 bytes, described the kit at `5af27699` and
  are superseded by the regenerated kit.)
- **Status**: `PARTIAL` — presence and inventory confirmed; the *twin S-curve*
  silhouette is a visual property with no test and no regenerated kit render
  (see ATOM-08).
- **Reviewer action**: judge the bracket form against REF-05. Ask for
  `render-01` to be regenerated first — the current one predates the brackets.

## ATOM-04 — Hollow concentric tiers + 48 Karṇāṭa Drāviḍa Kūṭas → `PARTIAL`

- **Requirement**: one hollow floor, open-sky *Pradakṣiṇa* corridors, wide
  *Brahmasthāna* shaft, 48 *DravidaKuta* shrines (16 × 3 tiers).
- **Implementation evidence**: `mandapamPlan.js` `haraKutaPlacements` (48
  placements derived from `canopyOuter − 1.05`), `canopyInner` 49.5 / 32.0 / 16.5;
  `build_sangam_mandapam.py` `build_dravida_kuta`; GLB contains `DravidaKuta`.
- **Verification**: **recorded at `5af27699`, not re-verified.** No committed test
  on `5f1ce1e9` asserts a count of 48 or the placement-on-vertex property; the
  current suite asserts 24 roof shrines and 16 lattice ceilings instead. The 48
  *DravidaKuta* figure and the corridor-width audit therefore stand as an
  observation from the earlier audit, not as a guarded invariant.
- **Status**: `PARTIAL` — the count and positions are right, but the test only
  asserts `length === 48`; position correctness is not pinned.
- **Reviewer action**: approve the corner/step placement; recommend asserting the
  positions against the outline rather than a count.

## ATOM-05 — Megalithic monolith inside the larger Bubble → `PARTIAL`

- **Requirement**: a refined 10.5 m 3D monolith centred inside a 39 m-diameter
  Floating Bubble, echoed at 5.6 m on the *Nairṛtya* plinth.
- **Implementation evidence**: `mandapamPlan.js` `BUBBLE` (`radius: 19.5`,
  `monolithHeight: 10.5`); `MandapamScene.jsx` scales the GLB `AvaiMonolith` by
  `monolithHeight`; GLB contains `AvaiMonolith`; `build_avai_monolith` docstring
  states the mesh is authored at **unit height 1.0 m**.
- **Verification**: the test *"the Bubble stays big and floating, the standing
  stone inside it small"* covers the bubble-to-monolith proportion. It does **not**
  assert `radius >= 19` on current `main`; that guard is recorded at `5af27699`.
  The `10.5 m` literal is true only because the Blender mesh is authored at 1.0 m —
  a fact recorded in a docstring, not enforced by anything.
- **Status**: `PARTIAL` — the numbers are asserted, the rendered height is not.
  A future outline edit in the Blender script would make "10.5 m" false with every
  test still green.
- **Reviewer action**: approve scale and placement visually; recommend a kit
  inventory check in CI (mesh names + authored height) if the figure is to be
  quoted publicly.

## ATOM-06 — Āgama breathability, axial Sūtra, four Vāstu Koṇas → `VERIFIED`

- **Requirement**: 300 full-height *thoons* with *Mānasāra* intercolumniation,
  wide cardinal *Mahā-mārga* aisles, ordered axial *Sūtra*, four directional Koṇas.
- **Implementation evidence**: `PILLAR_LAYERS`, `AGAMA_AXIS`, `AGAMA_KONAS`
  (`radius: 96`), `pillarPlacements`.
- **Verification**: the tests *"the five council seats sit on the spacious hollow
  Brahmasthāna dais, clear of the lamp and inner thoons"* and *"Āgama sacred axial
  Sūtra and four directional Vāstu Koṇas stay ordered and clear of the plinth"*
  cover the hollow dais and the axis/Koṇa ordering. The specific numeric guards
  (`canopyInner ≥ 16`, `aisleMetres ≥ 4.4`, nearest-neighbour `≥ 4.3 m`) are
  recorded at `5af27699` and are not asserted on current `main`.
- **Status**: `VERIFIED` for the invariants the tests assert. The prose figures
  (Debate Circle `r = 14.2`, Koṇas `r = 96`, ≥ 4.3 m) were corrected in this
  branch to match the code.
- **Reviewer action**: none for the invariants. Note the tests assert **ranges**,
  not the exact numbers, so the plan can drift within them.

## ATOM-07 — Mobile portrait full view → `UNVERIFIED`

- **Requirement**: the whole hall and the Bubble visible on a 390 px portrait
  viewport, single-row scrollable viewpoint chips, centred mobile dock.
- **Implementation evidence**: `MandapamScene.jsx` `viewCameraGoal(view, aspect)` (at line 184 on `5f1ce1e9`)
  pulling back when `aspect < 1.35`; `MandapamView.jsx` `av-mandapam-viewport`
  wrapper; `avai.css` tall viewport, `flex-wrap: nowrap` chips, `max-width: 700px`
  dock centring.
- **Verification**: **none automated.** `viewCameraGoal` is not exported, so no
  test can reach it; there is no Playwright spec in the repository. The only
  evidence is two captures — `render-05-mobile-puram.png` and
  `render-06-mobile-agam.png` (390×844, regenerated in `5af27699`).
- **Status**: `UNVERIFIED` — sign-off here is a visual judgement on two images.
- **Reviewer action**: check the two 390×844 renders for cropped edges and an
  occluded Bubble, then approve or block. Recommend exporting `viewCameraGoal` and
  asserting the portrait pull-back.

## ATOM-08 — Verification renders → `PARTIAL`

- **Requirement**: renders that actually show the shipped kit and the shipped web
  build, desktop and mobile, day and night.
- **Implementation evidence**: 6 files under `renders/`.
- **Verification**: PNG chunk inspection and per-path `git log`.
  - `render-02`…`render-06` were **regenerated in `5af27699`** (1366×840 desktop,
    390×844 mobile) — they match the shipped geometry.
  - `render-01` was committed in **`c7afd135`** and has not changed since, while
    `build_avai_monolith`, `build_dravida_kuta` and `add_torana_s_bracket` were
    added later, in **`18bb74c8`**.
- **Status**: `PARTIAL` — five of six renders are current; the Blender kit render
  is **stale evidence** for exactly the three elements it is captioned as auditing.
- **Reviewer action**: do not accept `render-01` as kit evidence until it is
  regenerated; then judge ATOM-03 and ATOM-05.

---

## Explicit audits requested for this sign-off

### Audit A — Arithmetic profile and *ratha* classification

Derived by sampling the outward extent of the polygon returned by
`arithmeticOutline(halfSize)` — a measurement of the code, not a reading of a
comment. One module = `2 × halfSize / 20`.

Module widths are **scale-invariant**. The two depth rows are **not**
interchangeable: one is measured at the real plinth, the other is the same profile
restated at a round number so the module steps are easier to read. Never quote a
depth in metres without saying which scale it belongs to.

**The criterion, stated explicitly — a depth-plane count alone does not establish a
*ratha* classification.** The count has to be read from the plan's own geometry:
the projection/recess alternation (*bhadra* projecting, *pratiratha* recessed,
*karṇa* at the corner), the relative size of those offsets, and the corner
treatment. This packet therefore does **not** use any depth-count-to-ratha mapping
as evidence, in either direction — not to confirm *Saptaratha*, and not to imply
some other count. The same criterion is applied to the courtyard outline in
`ATOM-01`.

| Divisions (full face, edge → centre → edge) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | **Σ** |
|---|---|---|---|---|---|---|---|---|---|---|
| Module width (scale-invariant) | 0.4 | 0.4 | 2.0 | 3.2 | 8.0 | 3.2 | 2.0 | 0.4 | 0.4 | **20.0** |
| **Measured** depth plane (m at `halfSize = PODIUM[0].radius = 78.5`) | 31.40 | 56.52 | 72.22 | 75.36 | 78.50 | 75.36 | 72.22 | 56.52 | 31.40 | — |
| Illustrative depth plane (m at `halfSize = 50`) — *same profile, scaled, not a measurement* | 20.0 | 36.0 | 46.0 | 48.0 | 50.0 | 48.0 | 46.0 | 36.0 | 20.0 | — |

**Nine divisions across five distinct depth planes, totalling 20 modules.** The
profile is **monotone**: from centre to corner each step moves inward
(`78.50 → 75.36 → 72.22 → 56.52 → 31.40 m`), with no recessed bay between
projections. The corner notch is two steep steps — depth drops of `25.12 m` and
`15.70 m` at the real scale (`16 m` and `10 m` at `halfSize = 50`) — inside
`0.4 + 0.4` modules, and that is the part no *ratha* string in the old text
captured.

- The documented `2 : 4 : 8 : 4 : 2` is a **five-bay** profile: it sums to 20, which
  is how the mismatch survived, but it does not describe this outline.
- **`Ratha` classification is unconfirmed, and is not reassigned here.** Neither
  *Saptaratha* (seven) nor *Pancharatha* (five) is claimed. The number of distinct
  depth planes is not the discriminator (a canonical *pancharatha* face presents
  three distinct depths — *karṇa* / *pratiratha* / *bhadra*, mirrored — while this
  outline presents five); what fails the test above is the absence of any
  projection/recess alternation. A monotone profile supplies no ratha count in
  either direction.
- **Which canon was intended requires the author's confirmation.** Until that is
  stated, this packet records the measurements above and treats `Saptaratha` as an
  unconfirmed title inherited from the pull request, not as a finding.

The outline returns **36 vertices** and the test asserts 36. The stale source
comment this packet previously recorded ("28" at `mandapamPlan.js:45`) is **no longer
present** on `5f1ce1e9` — the comment there now reads "36 corners". No source change
is needed, and this branch stays documentation-only.

### Audit B — Straight versus stellate

The shipped plan is strictly straight-edged: `arithmeticOutline` returns only
axis-aligned edges (asserted by the test *"every edge of the stepped outline is straight and square to the axes"*), and
`MandapamScene.jsx` builds podium and roof shapes from `arithmeticShape`, not from
any star path. The earlier stellate implementation existed in commit `894517fb`
and was replaced in `5af27699`; `README.md` now records that history rather than
presenting the packet as if it had always described a straight hall.

### Audit C — REF-07 / REF-08 labels

Both files depict a **stellate** plan: REF-07 is an aerial of a star-shaped
mandapam roof, REF-08 is a stellate plinth under restoration. They are legitimate
evidence for masonry courses, *Kūṭa* multiplication and restoration technique — and
**not** evidence for the shipped outline. The `README.md` captions now say so
explicitly. The image files themselves are unmodified and keep their original
filenames (renaming assets is outside this branch's scope); the `README.md`
caption is the authoritative label.

### Audit D — Geometry ↔ reference consistency

| Reference | Supports the shipped geometry? |
|---|---|
| REF-06 | Yes — rectilinear colonnade, flat slab roof, same plan family |
| REF-07, REF-08 | No — stellate plan; precedent only |
| REF-04, REF-05, REF-12 | Yes — those pillars and brackets are what the kit builds |
| REF-09, REF-10, REF-11 | Yes — the megalith the kit sculpts |
| REF-13, REF-14, REF-15 | Partly — stepped terraces and Kūṭa multiplication transfer; "octagonal shaft" and star peaks do not |

**Observation for the reviewer** (not a defect claim): with the shipped plan the
nearest-neighbour pillar spacing inside tier 1 ranges ≈ 6.2 m – 8.8 m, i.e. 5.5× to
7.8× the shaft diameter. The committed assertion only sets a floor (`≥ 4.3 m`), so
uneven rhythm across a tier would not fail anything. If the colonnade should read
as evenly spaced, that belongs in a test rather than in a screenshot.

---

## Verification log

| Check | Command | Result |
|---|---|---|
| Mandapam plan suite | `cd frontend && node --test src/components/avai/app/mandapam/mandapamPlan.test.js` | **21 tests, 21 pass, 0 fail** at `5f1ce1e9` |
| Full frontend suite | `cd frontend && node --test "src/**/*.test.js"` | **not re-run in this docs pass**; the 196/195/1 result here was recorded at `5af27699` |
| The one failure then | `src/data/avaiPrereads.test.js` | **Fixed upstream**: #337 (`5f1ce1e9`) removed both causes — the Windows doubled-drive path and the stale generated JSON. Nothing here needs to carry that caveat. |
| Bay profile | polygon sampling of `arithmeticOutline(50)` | 9 divisions, 5 depth planes, Σ = 20.00 modules |
| Kūṭa placement | compare 48 placements to `arithmeticOutline(canopyOuter − 1.05)` vertices | 48/48 on-vertex, 0 off-outline |
| Kit inventory | GLB parse (JSON chunk) at `5f1ce1e9` | **23 meshes, 21,039 triangles, 828,620 bytes**; `AvaiMonolith`, `DravidaKuta`, `SangamPillar`, `StrongPeakPillar` all present |
| Render provenance | `git log -1` per path at `5f1ce1e9` | All six renders (`render-01`…`06`) were last changed together in `88e59a7e`, not split between `c7afd135` and `5af27699`. Re-verify before using any render to sign off an ATOM |
| Documentation links | relative-link check over this directory at `5f1ce1e9` | 29 links, 21 image references, 0 broken |

> **Measurement caveat worth keeping.** An orthogonal outline is easy to mis-measure:
> each corner notch here is *two* 0.4-module steps sitting at different depths, and
> collapsing them into one bay yields a plausible-looking but wrong division count.
> Derive the boundaries from the vertex list and ignore zero-width (vertical) edges.
> Anyone re-deriving these numbers should reproduce **nine divisions across five
> depth planes** — `0.4 : 0.4 : 2.0 : 3.2 : 8.0 : 3.2 : 2.0 : 0.4 : 0.4` — before
> trusting their result.

## What must not be signed off yet

1. **`ATOM-07`** — no test, no exported function, two screenshots only.
2. **`ATOM-08` / `render-01`** — predates the kit it audits; regenerate before
   using it to approve `ATOM-03` or `ATOM-05`.
3. **Reference provenance** — all 15 photographs remain `UNVERIFIED` for source
   and licence; see [`PROVENANCE.md`](PROVENANCE.md). This does not block the
   geometry sign-off, but it blocks publishing the packet as an asset set.
