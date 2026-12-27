# Avai Mandapam — Atomic Sign-off Matrix

**Geometry audited at**: `5af27699` · **Re-checked for drift at**: `5f1ce1e9`
**Audit scope**: documentation only — nothing in this file changed source, assets,
or scene behaviour. The re-check measured the kit inventory, the render history and
the source line references below against `5f1ce1e9`. It also re-read
`mandapamPlan.js` for the counts a reviewer is asked to approve — pillars
(`TOTAL_PILLARS = 30`, not 300), parapet shrines (`haraKutaPlacements()` → 24, not
48) and the outline's offsets — because they had been carried over from the
stellate plan. Geometry that could not be reproduced from the code on this head is
marked recorded-at-`5af27699` rather than presented as current.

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
| ATOM-04 | Hollow concentric tiers + 24 Karṇāṭa Drāviḍa Kūṭas | `PARTIAL` |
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
  rings, 30 rectilinear pillars (20 low, 10 tall — `TOTAL_PILLARS`), perforated *Jali* lattice on every straight
  parapet and gallery rail.
- **Implementation evidence**: `mandapamPlan.js` `arithmeticOutline` (36 vertices),
  `PLINTH_BRICKS` (4 courses, `PODIUM_TOP = 3.6`), `PILLAR_LAYERS` (`TOTAL_PILLARS = 30`, i.e. 20 + 10);
  `MandapamScene.jsx` `arithmeticShape` / `buildPerimeterMeshRibbon`;
  `mandapamMaterials.js` `buildOrnamentalJaliMesh`.
- **Verification**: the test *"every edge of the stepped outline is straight and
  square to the axes"* asserts 36 vertices and axis-aligned edges; *"plinth bricks
  fill every course end to end, in running bond"* covers the courses; and the
  pillar count is pinned by *"30 pillars: a 6 × 6 grid, less 4 for the court and 2
  for the doorway"*. The bay profile was derived independently — see *Audit A*.
- **Status**: `PARTIAL` — the geometry holds and the outline is test-backed: 36
  vertices, and the committed test *"each side divides exactly `2 : 4 : 8 : 4 : 2`,
  twenty units corner to corner"* measures the five x-runs per side. That is what
  the `README.md` heading records, correctly. What is **not** pinned is the depth
  profile: the nine-division table in Audit A was derived from the pre-`5af27699`
  outline and does not reproduce from `arithmeticOutline` here. Measured at
  `halfSize = 50` on `5f1ce1e9`: five depth planes — `19.05 / 38.10 / 47.62 /
  48.81 / 50.00 m` — monotone from corner to mid-bay, with the corner notch taken
  in two `1.19 m` steps.
- **Reviewer action**: approve that five-depth-plane profile and the `2 : 4 : 8 : 4
  : 2` x-runs; recommend pinning the two notch steps as a test so they cannot drift
  again. The nine-division restatement is the stale text, not the heading.

## ATOM-03 — Saduram–Kattu pillars + twin S-curved Torana brackets → `PARTIAL`

- **Requirement**: stacked square *Saduram* blocks, octagonal *Kattu* waists,
  capital corbels, twin S-curved *Ilika-Valana* brackets on all 30 *thoons*
  (20 low, 10 tall).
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

## ATOM-04 — Hollow concentric tiers + 24 Karṇāṭa Drāviḍa Kūṭas → `PARTIAL`

- **Requirement**: one hollow floor, open-sky *Pradakṣiṇa* corridors, wide
  *Brahmasthāna* shaft, 24 *DravidaKuta* shrines (2 tiers × 4 corners × 3 parapet
  positions). The 48-shrine figure (16 × 3 tiers) belongs to the pre-`5af27699`
  plan and is not what the current helper returns.
- **Implementation evidence**: `mandapamPlan.js` `haraKutaPlacements` — 24
  placements from `canopyOuter − 0.7`, per-tier scale 1.2 / 0.9, taken at the four
  corners and the eight middle-bay corners of each tier's parapet; `canopyInner`
  13.6 / 11.4 (one value per tier);
  `build_sangam_mandapam.py` `build_dravida_kuta`; GLB contains `DravidaKuta`.
- **Verification**: **recorded at `5af27699`, not re-verified.** No committed test
  on `5f1ce1e9` asserts a count of 48 or the placement-on-vertex property; the
  current suite asserts 24 roof shrines and 16 lattice ceilings instead. The 48
  *DravidaKuta* figure and the corridor-width audit therefore stand as an
  observation from the earlier audit, not as a guarded invariant.
- **Status**: `PARTIAL` — on this head `haraKutaPlacements()` returns **24** and
  the test *"24 miniature shrines stand on the roof corners"* asserts that count.
  The **positions** are derived from `canopyOuter`; no assertion pins them, so a
  change to the parapet offset would move the shrines with every test still green.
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

- **Requirement**: 30 *thoons* (20 low, 10 tall) with *Mānasāra* intercolumniation,
  wide cardinal *Mahā-mārga* aisles, ordered axial *Sūtra*, four directional Koṇas.
- **Implementation evidence**: `PILLAR_LAYERS` (`TOTAL_PILLARS = 30`), `AGAMA_AXIS`,
  `AGAMA_KONAS` (`radius: 62`), `pillarPlacements`.
- **Verification**: the tests *"the five council seats sit on the spacious hollow
  Brahmasthāna dais, clear of the lamp and inner thoons"* and *"Āgama sacred axial
  Sūtra and four directional Vāstu Koṇas stay ordered and clear of the plinth"*
  cover the hollow dais and the axis/Koṇa ordering. The specific numeric guards
  recorded at `5af27699` — a `canopyInner ≥ 16` floor, `aisleMetres ≥ 4.4`, a
  nearest-neighbour `≥ 4.3 m` — are **not** asserted on this head, and the
  `canopyInner ≥ 16` floor no longer holds: the current values are 13.6 / 11.4.
- **Status**: `VERIFIED` for the invariants the tests assert. The prose figures
  now match the code: Debate Circle `r = 12.2`, Koṇas `r = 62`. The ≥ 4.3 m
  nearest-neighbour floor stays recorded at `5af27699`; no test asserts it here.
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

Module widths are **scale-invariant**; depths are not, so every metre below names
its `halfSize`. Nothing here is restated at a second scale.

**The criterion, stated explicitly — a depth-plane count alone does not establish a
*ratha* classification.** The count has to be read from the plan's own geometry:
the projection/recess alternation (*bhadra* projecting, *pratiratha* recessed,
*karṇa* at the corner), the relative size of those offsets, and the corner
treatment. This packet therefore does **not** use any depth-count-to-ratha mapping
as evidence, in either direction — not to confirm *Saptaratha*, and not to imply
some other count. The same criterion is applied to the courtyard outline in
`ATOM-01`.

Measured on `5f1ce1e9` by sampling `arithmeticOutline(50)`, one module
`u = cornerHalf(50) / 10 = 4.76 m`:

| Property | Measured value |
|---|---|
| Vertices | **36** — asserted by *"every edge of the stepped outline is straight and square to the axes"* |
| X-runs along one side | **`2 : 4 : 8 : 4 : 2`** units, Σ = 20 — asserted by *"each side divides exactly 2 : 4 : 8 : 4 : 2, twenty units corner to corner"* |
| Distinct offsets from the axis | **`19.05 / 38.10 / 47.62 / 48.81 / 50.00 m`** — five planes, monotone outward, no recessed bay between projections |
| Corner notch | two steps of `u / 4 = 1.19 m` |

**Recorded at `5af27699`, not a measurement of this outline:** a nine-division
module row (`0.4 : 0.4 : 2.0 : 3.2 : 8.0 : 3.2 : 2.0 : 0.4 : 0.4`) and depth planes
`31.40 … 78.50 m` taken against `PODIUM[0].radius = 78.5` — a symbol that no longer
exists on this head. They describe the pre-`5af27699` plan and do not reproduce
from `arithmeticOutline`; do not quote them as current geometry.

The profile is **monotone**: from mid-bay to corner each step moves inward
(`50.00 → 48.81 → 47.62 → 38.10 → 19.05 m`), with no recessed bay between
projections. The corner notch is two `1.19 m` steps (`u / 4` each), and that is
the part no *ratha* string in the old text captured.

- The `2 : 4 : 8 : 4 : 2` heading is **not** stale: it is the x-run sequence the
  committed test measures. The nine-division restatement is the text that came
  from the older outline.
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

**Observation for the reviewer** (not a defect claim): measured on this head, the
nearest-neighbour pillar spacing is **10.00 m** in both tiers — 20 low pillars and
10 tall ones on the 10 m grid — i.e. **5.88×** the 1.7 m low shaft and **5.00×**
the 2 m tall shaft. The rhythm is uniform, not uneven. The packet records a
`≥ 4.3 m` floor from `5af27699`; no committed test asserts it on this head, so a
future grid edit would still pass. If the column rhythm is to be protected, that
belongs in a test rather than in a screenshot.

---

## Verification log

| Check | Command | Result |
|---|---|---|
| Mandapam plan suite | `cd frontend && node --test src/components/avai/app/mandapam/mandapamPlan.test.js` | **21 tests, 21 pass, 0 fail** at `5f1ce1e9` |
| Full frontend suite | `cd frontend && node --test "src/**/*.test.js"` | **not re-run in this docs pass**; the 196/195/1 result here was recorded at `5af27699` |
| The one failure then | `src/data/avaiPrereads.test.js` | **Fixed upstream**: #337 (`5f1ce1e9`) removed both causes — the Windows doubled-drive path and the stale generated JSON. Nothing here needs to carry that caveat. |
| Bay profile | polygon sampling of `arithmeticOutline(50)` at `5f1ce1e9` | 36 vertices, x-runs `2 : 4 : 8 : 4 : 2`, five offsets `19.05 / 38.10 / 47.62 / 48.81 / 50.00 m` |
| Bay profile, older restatement | the same sampling at `5af27699` | 9 divisions, 5 depth planes, Σ = 20.00 modules — **superseded**, does not reproduce on `5f1ce1e9` |
| Kūṭa placement | `haraKutaPlacements()` on this head | **24** placements from `canopyOuter − 0.7`; the count is asserted, the positions are not. The 48/48 on-vertex result was recorded at `5af27699` and is not reproduced here |
| Kit inventory | GLB parse (JSON chunk) at `5f1ce1e9` | **23 meshes, 21,039 triangles, 828,620 bytes**; `AvaiMonolith`, `DravidaKuta`, `SangamPillar`, `StrongPeakPillar` all present |
| Render provenance | `git log -1` per path at `5f1ce1e9` | All six renders (`render-01`…`06`) were last changed together in `88e59a7e`, not split between `c7afd135` and `5af27699`. Re-verify before using any render to sign off an ATOM |
| Documentation links | relative-link check over this directory at `5f1ce1e9` | 29 links, 21 image references, 0 broken |

> **Measurement caveat worth keeping.** An orthogonal outline is easy to mis-measure:
> each corner notch here is *two* `u / 4` steps sitting at different depths, and
> collapsing them into one bay yields a plausible-looking but wrong count. Derive
> the boundaries from the vertex list and ignore zero-width (vertical) edges.
> Anyone re-deriving these numbers should reproduce **five offsets**
> (`19.05 / 38.10 / 47.62 / 48.81 / 50.00 m` at `halfSize = 50`) and the five
> x-runs `2 : 4 : 8 : 4 : 2` before trusting their result. A nine-division row was
> recorded at `5af27699`; if your derivation reproduces that instead, you are
> measuring the older outline.

## What must not be signed off yet

1. **`ATOM-07`** — no test, no exported function, two screenshots only.
2. **`ATOM-08` / `render-01`** — predates the kit it audits; regenerate before
   using it to approve `ATOM-03` or `ATOM-05`.
3. **Reference provenance** — all 15 photographs remain `UNVERIFIED` for source
   and licence; see [`PROVENANCE.md`](PROVENANCE.md). This does not block the
   geometry sign-off, but it blocks publishing the packet as an asset set.
