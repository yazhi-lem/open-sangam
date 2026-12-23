# Mandapam Reference Packet — Image Provenance

**Audited at**: `5af27699`
**Scope**: the 15 reference photographs in [`refs/`](refs/) and the 6 verification
renders in [`renders/`](renders/).
**Verdict**: **15 of 15 reference images have no recoverable source or licence.**
They are recorded below as `UNVERIFIED`. Nothing in this file is inferred.

---

## Method

1. **Byte-level metadata audit** of every `.jpg` under `refs/`: walked the JPEG
   marker chain, recorded every `APPn`/`COM` segment and extracted any ASCII
   payload ≥ 6 bytes. Result: **zero `APPn` segments, no `EXIF`, no `XMP`, no
   `ICC`, no `COM`** on all 15 files — not even `APP0`/JFIF. There is no
   `Artist`, `Copyright`, `Credit`, `Software`, or `Source` field to read.
2. **`git log` per path** for retrieval dating: every file in `refs/` was added
   in a single commit and has not changed since.
3. **Visual inspection** of three images only (`REF-06`, `REF-07`, `REF-08`),
   recorded as observations in the notes table — not extrapolated to the rest.

The audit was read-only. No image was re-encoded, cropped, renamed, or moved.

---

## Reference images

Every field below is `UNVERIFIED` except the filename and ID, which are facts
about this repository. Do **not** fill these in by guessing, and do not assume
CC0 or CC BY: the repository's own convention is to encode the licence in the
filename where it is known (see
[`frontend/public/avatars/README.md`](../../../frontend/public/avatars/README.md),
which carries a per-file licence column and Wikimedia Commons links), and none
of these 15 filenames do.

| Ref | Filename | Original source URL | Author / creator | Licence | Retrieval date | Verification status |
|---|---|---|---|---|---|---|
| REF-01 | `ref-01-vastu-stambha-kalasha-padma.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-02 | `ref-02-kirtimukha-decor-source.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-03 | `ref-03-mobile-fullview-before.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-04 | `ref-04-colonnade-torana-arches-interior.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-05 | `ref-05-torana-s-bracket-closeup.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-06 | `ref-06-kakatiya-mandapam-front.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-07 | `ref-07-kakatiya-stellate-aerial.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-08 | `ref-08-kakatiya-stellate-construction.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-09 | `ref-09-avai-monolith-mottur-a.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-10 | `ref-10-avai-monolith-mottur-b.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-11 | `ref-11-avai-monolith-stone-texture.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-12 | `ref-12-pillars-saduram-kattu.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-13 | `ref-13-stepped-colonnade-terraces.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-14 | `ref-14-octagonal-hollow-tiers.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |
| REF-15 | `ref-15-karnata-dravida-progressive-multiplication.jpg` | UNVERIFIED | UNVERIFIED | UNVERIFIED | Not recorded | `UNVERIFIED` |

**Retrieval date** is *not* the date the files were obtained. All 15 entered git
in `c7afd135` (`docs(avai): save Mandapam architectural & megalithic reference
packet for atomic review`), so that commit date is an **upper bound** on when
they were collected — it is not a retrieval record.

### File facts observed by this audit

These are measurements, not claims about origin.

| Ref | Dimensions | Embedded metadata | Note |
|---|---|---|---|
| REF-01 | 1152×864 | none | — |
| REF-02 | 490×301 | none | — |
| REF-03 | 907×1579 | none | Phone-shaped capture (`REF-03` is the *before* screenshot of our own app) |
| REF-04 | 1230×885 | none | — |
| REF-05 | 1230×885 | none | Same dimensions as REF-04/REF-06 |
| REF-06 | 1230×885 | none | Same dimensions as REF-04/REF-05; visible `622 × 415` size badge + Lens icon in frame — consistent with a web image-search capture |
| REF-07 | 1077×474 | none | Visible `735 × 352` size badge in frame — consistent with a web image-search capture |
| REF-08 | 964×622 | none | Photograph of the monument under restoration (scaffolding visible); no badge observed |
| REF-09 | 418×624 | none | — |
| REF-10 | 670×748 | none | — |
| REF-11 | 414×664 | none | — |
| REF-12 | 481×907 | none | — |
| REF-13 | 786×678 | none | — |
| REF-14 | 936×1219 | none | — |
| REF-15 | 525×327 | none | — |

`REF-03` is not third-party material: it is a screenshot of this project's own
`/avai/mandapam` page, used as the *before* frame for `ATOM-07`.

---

## Verification renders

These are generated by this project, so their provenance is known — but only
`render-02`…`render-06` were regenerated against the geometry that shipped.

| Render | File | Origin | Dimensions | Status |
|---|---|---|---|---|
| RENDER-01 | `render-01-blender-kit-closeup.png` | Blender Cycles (`PNG` carries `eXIf`, `iCCP`, `tEXt File=<untitled>`) | 1280×720 | `STALE` — committed in `c7afd135`, **predates** `18bb74c8` which added `build_avai_monolith`, `build_dravida_kuta`, `add_torana_s_bracket`; not regenerated |
| RENDER-02 | `render-02-desktop-puram.png` | Web capture | 1366×840 | `CAPTURED` in `5af27699`, from this build |
| RENDER-03 | `render-03-desktop-agam.png` | Web capture | 1366×840 | `CAPTURED` same |
| RENDER-04 | `render-04-desktop-interior.png` | Web capture | 1366×840 | `CAPTURED` same |
| RENDER-05 | `render-05-mobile-puram.png` | Web capture | 390×844 | `CAPTURED` same — `ATOM-07` evidence |
| RENDER-06 | `render-06-mobile-agam.png` | Web capture | 390×844 | `CAPTURED` same — `ATOM-07` evidence |

**Terminology.** The test-backed word `VERIFIED` belongs to [`SIGNOFF.md`](SIGNOFF.md)
and is not used as a status here — an image cannot be verified that way. Render
statuses in this file are:

- `CAPTURED` — generated from this repository's own build at the stated viewport,
  after the final geometry commit.
- `STALE` — generated from an earlier build or kit than the one that shipped.

Neither status means the render was compared against the reference photographs —
that comparison is the reviewer's task, recorded in [`SIGNOFF.md`](SIGNOFF.md).

`UNVERIFIED` in the reference table above has a third, narrower meaning: *provenance
not recorded* (no source, author or licence), **not** "untested".

---

## What is still needed

For each `REF-01`…`REF-15`, the author (or whoever collected the packet) needs to
supply, per file: **source URL**, **author/creator**, **licence**, and **date
obtained**. Until that exists:

- the packet is usable as **internal review material only** — it is not a
  publishable asset set, and the images must not be redistributed outside the
  repository;
- `ATOM` sign-off can still proceed on the *implementation*, because the
  geometry claims are verifiable against `mandapamPlan.js` without the
  photographs. What cannot be asserted yet is that the photographs themselves
  are legitimate to hold.

If a source turns out to be non-free, the fix is to replace the file with a
free-licensed equivalent and record the swap here — not to delete the row.
