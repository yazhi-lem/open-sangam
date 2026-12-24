"""build_sangam_mandapam.py — Sangam-era Avai Mandapam & ஔவை உலகம் 3D Asset Kit.

Builds the modular, architecturally precise Sangam-era asset kit in Blender
(aligned to `frontend/src/components/avai/app/mandapam/mandapamPlan.js`) and
exports a single lean, instancing-ready glTF Binary (`.glb`) for Three.js.

Can be executed in two ways:
  1. Via `blender-mcp` (`execute_code` against a running BlenderMCP server):
       exec(open("scripts/blender/build_sangam_mandapam.py").read(), {"__name__": "__main__"})
  2. Headless CLI:
       blender --background --python scripts/blender/build_sangam_mandapam.py -- \
         --export frontend/public/brand/avai/models/sangam-mandapam-kit.glb

Coordinate contract:
  - Units are metres (1 Blender unit = 1 m).
  - Every exported asset sits centered on X=0, Y=0 with its base at Z=0
    (becomes Y=0 in Three.js with `export_yup=True`).
  - Triangle counts are budgeted for 60 FPS instancing on mobile GPUs while
    preserving authentic Sangam/Dravidian stone craft and crisp silhouettes.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---- Architectural constants synced with mandapamPlan.js -------------------
PILLAR_HEIGHT = 7.2
PILLAR_RADIUS = 0.42
STRONG_PILLAR_HEIGHT = 6.4
GOPURAM_HEIGHT = 14.0
PODIUM_TOP = 2.4


# ---- Scene & Mesh Utilities (Blender 5.x native) ---------------------------


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def ensure_collection(name: str) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def make_material(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.85,
    metallic: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emission_strength > 0.0:
        em_col = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if em_col is not None:
            em_col.default_value = (*emission, 1.0)
        em_str = bsdf.inputs.get("Emission Strength")
        if em_str is not None:
            em_str.default_value = emission_strength
    return mat


def finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    collection: bpy.types.Collection,
    material: bpy.types.Material | None = None,
    smooth_angle_deg: float = 38.0,
    ground_z: bool = True,
    box_uv_scale: float = 0.5,
) -> bpy.types.Object:
    """Convert bmesh to a clean, UV-mapped, edge-split shaded Blender object."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Box-project UVs deterministically so procedural PBR textures tile cleanly.
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * box_uv_scale, co.y * box_uv_scale
            elif ax >= ay:
                u, v = co.y * box_uv_scale, co.z * box_uv_scale
            else:
                u, v = co.x * box_uv_scale, co.z * box_uv_scale
            loop[uv_layer].uv = (u, v)

    # Shift to Z=0 if requested.
    if ground_z and bm.verts:
        min_z = min(v.co.z for v in bm.verts)
        if abs(min_z) > 1e-6:
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -min_z))

    # Mark crisp architectural creases via edge angle split (works identically in
    # Blender 5.x and Three.js without relying on deprecated auto_smooth flags).
    if smooth_angle_deg > 0.0:
        threshold = math.radians(smooth_angle_deg)
        sharp_edges = []
        for edge in bm.edges:
            if len(edge.link_faces) == 2:
                angle = edge.calc_face_angle(0.0)
                if angle > threshold:
                    sharp_edges.append(edge)
        if sharp_edges:
            bmesh.ops.split_edges(bm, edges=sharp_edges)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    # Smooth-shade all polygons (crisp edges are already cleanly split above).
    if smooth_angle_deg > 0.0 and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def add_lathe(
    bm: bmesh.types.BMesh,
    profile: list[tuple[float, float]],
    segments: int = 18,
    z_offset: float = 0.0,
    scallop_lobes: int = 0,
    scallop_amp: float = 0.0,
    scallop_z_range: tuple[float, float] | None = None,
    cap_bottom: bool = True,
    cap_top: bool = True,
    angle_offset: float = 0.0,
) -> None:
    """Revolve a [(radius, z), ...] profile around Z into `bm`."""
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile:
        z_world = z + z_offset
        if r <= 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z_world))])
            continue
        ring = []
        for i in range(segments):
            theta = angle_offset + (i / segments) * math.tau
            rad = r
            if (
                scallop_lobes > 0
                and scallop_amp > 0.0
                and (scallop_z_range is None or scallop_z_range[0] <= z <= scallop_z_range[1])
            ):
                rad *= 1.0 + scallop_amp * math.cos(scallop_lobes * theta)
            ring.append(bm.verts.new((math.cos(theta) * rad, math.sin(theta) * rad, z_world)))
        rings.append(ring)

    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) > 1:
            center = a[0]
            for i in range(len(b)):
                bm.faces.new((center, b[(i + 1) % len(b)], b[i]))
        elif len(a) > 1 and len(b) == 1:
            center = b[0]
            for i in range(len(a)):
                bm.faces.new((a[i], a[(i + 1) % len(a)], center))
        elif len(a) > 1 and len(b) > 1:
            n = len(a)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))

    if cap_bottom and len(rings[0]) > 2:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and len(rings[-1]) > 2:
        bm.faces.new(rings[-1])


def add_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float],
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
) -> list[bmesh.types.BMVert]:
    """Create an oriented box (optionally beveled) inside `bm`."""
    mat = (
        Matrix.Translation(center)
        @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    return verts


def add_prism_loft(
    bm: bmesh.types.BMesh,
    sections: list[tuple[float, float, float]],
    sides: int = 4,
    angle_offset: float = math.pi / 4,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> None:
    """Loft a regular polygon prism through [(rx, ry, z), ...] sections."""
    rings = []
    for rx, ry, z in sections:
        ring = []
        for i in range(sides):
            a = angle_offset + (i / sides) * math.tau
            ring.append(bm.verts.new((math.cos(a) * rx, math.sin(a) * ry, z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top:
        bm.faces.new(rings[-1])


def paint_verts(bm: bmesh.types.BMesh, verts: list[bmesh.types.BMVert], rgb: tuple[float, float, float]) -> None:
    """Assign linear RGB vertex colors to all loops of `verts`."""
    layer = bm.loops.layers.color.verify()
    rgba = (rgb[0], rgb[1], rgb[2], 1.0)
    vert_set = set(verts)
    for face in bm.faces:
        if all(v in vert_set for v in face.verts):
            for loop in face.loops:
                loop[layer] = rgba


def add_kalasha_finial(bm: bmesh.types.BMesh, cx: float, cy: float, z0: float, height: float, segments: int = 14) -> None:
    """REF-03 Kalasha Finial in exact 3 : 6 : 6 : 0.5 : 6 proportion (padma : kumbha : griva : candrika : kalasha)."""
    # Total units = 21.5; normalize to `height`
    u = height / 21.5
    prof = [
        (4.2 * u, 0.0),
        (4.6 * u, 1.4 * u),
        (3.4 * u, 3.0 * u),           # padma (3)
        (4.8 * u, 5.2 * u),
        (5.2 * u, 6.8 * u),
        (4.2 * u, 9.0 * u),           # kumbha (6)
        (2.4 * u, 10.6 * u),
        (2.8 * u, 12.6 * u),
        (2.1 * u, 15.0 * u),          # griva (6)
        (3.4 * u, 15.25 * u),
        (2.6 * u, 15.5 * u),          # candrika (1/2)
        (2.9 * u, 17.6 * u),
        (2.1 * u, 19.6 * u),
        (0.7 * u, 21.0 * u),
        (0.0, 21.5 * u),              # kalasha bud (6)
    ]
    bm_tmp = bmesh.new()
    add_lathe(bm_tmp, prof, segments=segments, scallop_lobes=12, scallop_amp=0.05, scallop_z_range=(0.0, 3.2 * u))
    bmesh.ops.translate(bm_tmp, verts=bm_tmp.verts, vec=(cx, cy, z0))
    tmp_mesh = bpy.data.meshes.new("_tmp_kalasha")
    bm_tmp.to_mesh(tmp_mesh)
    bm_tmp.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def add_torana_s_bracket(
    bm: bmesh.types.BMesh,
    y_sign: float,
    y_start: float,
    y_end: float,
    z_base: float,
    z_top: float,
    thickness_x: float = 0.24,
) -> None:
    """Sculpt an undulating S-curved Ilika-Valana / Makara-Torana stone arch bracket along +/-Y
    (ring tangent in Three.js) matching reference colonnade arches with scalloped drop buds."""
    steps = 12
    band_h = 0.24
    top_f, top_b, bot_f, bot_b = [], [], [], []
    hx = thickness_x * 0.5
    for i in range(steps + 1):
        t = i / steps
        y = y_sign * (y_start + (y_end - y_start) * t)
        # Double-undulating serpentine S-arch rising cleanly toward the neighboring column arch
        wave = 0.26 * math.sin(t * math.pi * 2.15 - 0.35) + 0.12 * math.sin(t * math.pi * 4.0)
        z_mid = z_base + (z_top - z_base) * (t ** 0.72) + wave
        # Scalloped lotus drop lobe along the underside of each curve valley
        drop = 0.14 * max(0.0, math.sin(t * math.pi * 3.0))
        zt = min(z_top + 0.08, z_mid + band_h * 0.52)
        zb = z_mid - band_h * 0.52 - drop
        top_f.append(bm.verts.new((-hx, y, zt)))
        top_b.append(bm.verts.new((hx, y, zt)))
        bot_f.append(bm.verts.new((-hx, y, zb)))
        bot_b.append(bm.verts.new((hx, y, zb)))

    for i in range(steps):
        bm.faces.new((bot_f[i], bot_f[i + 1], top_f[i + 1], top_f[i]))
        bm.faces.new((bot_b[i + 1], bot_b[i], top_b[i], top_b[i + 1]))
        bm.faces.new((top_f[i], top_f[i + 1], top_b[i + 1], top_b[i]))
        bm.faces.new((bot_b[i], bot_b[i + 1], bot_f[i + 1], bot_f[i]))
    bm.faces.new((bot_f[0], top_f[0], top_b[0], bot_b[0]))
    bm.faces.new((bot_b[-1], top_b[-1], top_f[-1], bot_f[-1]))


# ---- 1. SangamPillar (Carved Saduram-Kattu thoon + S-curved Torana arches) -


def build_sangam_pillar(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Heavy carved Sangam/Kakatiya stone thoon (height 7.20 m):
    stacked Saduram (square carved blocks) + Kattu (octagonal waists) + Kalasa/Kumbha/Mandi
    capital + cruciform Potika corbels + twin tangential S-curved Torana arch brackets."""
    bm = bmesh.new()
    H = PILLAR_HEIGHT

    # 1a. Heavy double-stepped Upapitha + Adhishthana base (0.00 -> 0.58 m)
    add_prism_loft(
        bm,
        [
            (1.12, 1.12, 0.00),
            (1.12, 1.12, 0.22),
            (1.00, 1.00, 0.30),
            (0.96, 0.96, 0.46),
            (0.88, 0.88, 0.58),
        ],
        sides=4,
    )

    # 1b. Lower Saduram carved square block (0.58 -> 1.72 m)
    add_prism_loft(
        bm,
        [
            (0.88, 0.88, 0.58),
            (0.88, 0.88, 0.74),
            (0.80, 0.80, 0.80),
            (0.80, 0.80, 1.48),
            (0.88, 0.88, 1.54),
            (0.88, 0.88, 1.66),
            (0.72, 0.72, 1.74),
        ],
        sides=4,
    )

    # 1c. Lower Kattu (octagonal waist) -> Mid Saduram square carved block -> Upper Kattu (1.72 -> 4.35 m)
    add_prism_loft(
        bm,
        [
            (0.58, 0.58, 1.72),
            (0.54, 0.54, 2.52),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )
    add_prism_loft(
        bm,
        [
            (0.76, 0.76, 2.50),
            (0.82, 0.82, 2.62),
            (0.82, 0.82, 3.22),
            (0.76, 0.76, 3.34),
        ],
        sides=4,
    )
    add_prism_loft(
        bm,
        [
            (0.56, 0.56, 3.32),
            (0.52, 0.52, 4.35),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )

    # 1d. Upper Saduram collar -> Kalasa -> Kumbha -> scalloped Idazh -> Mandi abacus (4.32 -> 6.34 m)
    add_prism_loft(
        bm,
        [
            (0.70, 0.70, 4.32),
            (0.74, 0.74, 4.42),
            (0.74, 0.74, 4.78),
            (0.64, 0.64, 4.90),
        ],
        sides=4,
    )
    profile = [
        (0.46, 4.86),
        (0.56, 5.10),
        (0.60, 5.34),
        (0.46, 5.58),
        (0.58, 5.80),
        (0.62, 5.96),
        (0.64, 6.12),
        (0.60, 6.24),
        (0.46, 6.34),
    ]
    add_lathe(
        bm,
        profile,
        segments=16,
        scallop_lobes=8,
        scallop_amp=0.06,
        scallop_z_range=(5.68, 6.06),
    )

    # 1e. Heavy Virakantha capital neck (6.32 -> 6.64 m)
    add_prism_loft(
        bm,
        [
            (0.68, 0.68, 6.32),
            (0.82, 0.82, 6.46),
            (0.82, 0.82, 6.64),
        ],
        sides=4,
    )

    # 1f. Deep cruciform curved Potika corbel brackets (6.62 -> 7.12 m)
    add_box(bm, (0.74, 0.74, 0.50), (0.0, 0.0, 6.87))
    arm_w = 0.54
    for angle in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
        pts_2d = [
            (0.37, 6.62),
            (0.72, 6.68),
            (0.96, 6.80),
            (1.16, 6.96),
            (1.18, 7.12),
            (0.37, 7.12),
        ]
        rot = Matrix.Rotation(angle, 4, "Z")
        front, back = [], []
        for x, z in pts_2d:
            front.append(bm.verts.new(rot @ Vector((x, -arm_w / 2, z))))
            back.append(bm.verts.new(rot @ Vector((x, arm_w / 2, z))))
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(pts_2d)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], back[i], back[j], front[j]))

    # 1g. Twin tangential S-curved Ilika-Valana Torana arch brackets (+/-Y -> ring tangent!)
    for y_sign in (-1.0, 1.0):
        add_torana_s_bracket(bm, y_sign, 0.44, 1.98, 5.28, 6.72, thickness_x=0.22)

    # Flush top bearing slab at exact PILLAR_HEIGHT = 7.20 m
    add_box(bm, (1.28, 1.28, 0.08), (0.0, 0.0, H - 0.04))
    return finalize_bmesh(bm, "SangamPillar", col, mat, smooth_angle_deg=36.0, box_uv_scale=0.45)


# ---- 1b. StrongPeakPillar (Monumental heavy sanctuary thoon + Yali brackets)


def build_strong_peak_pillar(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Monumental heavy granite sanctuary thoon (height 6.40 m, scaled to 18.6 m full height
    for the 60 inner Avai pillars) with heavy Stambha-Pada, triple-banded octagonal shaft,
    sculpted twin rearing Yali-scroll capital buttresses (REF-02), and deep Potika brackets."""
    bm = bmesh.new()
    H = STRONG_PILLAR_HEIGHT

    # Massive double-stepped Upapitha + Adhishthana base (0.00 -> 1.24 m)
    add_prism_loft(
        bm,
        [
            (1.30, 1.30, 0.00),
            (1.30, 1.30, 0.26),
            (1.16, 1.16, 0.40),
            (1.08, 1.08, 1.02),
            (1.14, 1.14, 1.14),
            (0.94, 0.94, 1.28),
        ],
        sides=4,
    )
    # Stout monumental Astasra octagonal shaft with bold carved mid-shaft bands (1.24 -> 3.92 m)
    add_prism_loft(
        bm,
        [
            (0.72, 0.72, 1.24),
            (0.68, 0.68, 2.25),
            (0.78, 0.78, 2.42),
            (0.78, 0.78, 2.66),
            (0.66, 0.66, 2.84),
            (0.64, 0.64, 3.88),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )
    # Heavy Kalasa + bulbous Kumbha + scalloped Idazh + broad Mandi disc (3.84 -> 5.04 m)
    profile = [
        (0.58, 3.84),
        (0.68, 4.08),
        (0.72, 4.30),
        (0.56, 4.50),
        (0.74, 4.70),
        (0.80, 4.86),
        (0.76, 4.98),
        (0.60, 5.08),
    ]
    add_lathe(
        bm,
        profile,
        segments=16,
        scallop_lobes=8,
        scallop_amp=0.065,
        scallop_z_range=(4.58, 4.94),
    )

    # Tall carved capital pier flanked by 4 sculpted rearing Yali-scroll bracket buttresses (5.06 -> 5.82 m, REF-02!)
    add_box(bm, (0.86, 0.86, 0.78), (0.0, 0.0, 5.45))
    yali_w = 0.34
    for angle in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
        # Stylized rearing Yali / Vyala S-scroll bracket silhouette projecting from capital sides
        y_pts = [
            (0.43, 5.08),
            (0.78, 5.12),
            (0.94, 5.26),
            (0.86, 5.44),
            (1.02, 5.62),
            (0.90, 5.80),
            (0.43, 5.82),
        ]
        rot = Matrix.Rotation(angle, 4, "Z")
        front, back = [], []
        for x, z in y_pts:
            front.append(bm.verts.new(rot @ Vector((x, -yali_w / 2, z))))
            back.append(bm.verts.new(rot @ Vector((x, yali_w / 2, z))))
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(y_pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], back[i], back[j], front[j]))

    # Deep massive cruciform Potika corbel brackets carrying the overhead stone roof (5.80 -> 6.30 m)
    add_box(bm, (0.94, 0.94, 0.50), (0.0, 0.0, 6.05))
    arm_w = 0.68
    for angle in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
        pts_2d = [
            (0.47, 5.80),
            (0.86, 5.86),
            (1.16, 5.98),
            (1.38, 6.14),
            (1.40, 6.30),
            (0.47, 6.30),
        ]
        rot = Matrix.Rotation(angle, 4, "Z")
        front, back = [], []
        for x, z in pts_2d:
            front.append(bm.verts.new(rot @ Vector((x, -arm_w / 2, z))))
            back.append(bm.verts.new(rot @ Vector((x, arm_w / 2, z))))
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(pts_2d)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], back[i], back[j], front[j]))

    # Twin tangential S-curved Ilika-Valana Torana arch brackets springing from the Yali capital (+/-Y -> ring tangent!)
    for y_sign in (-1.0, 1.0):
        add_torana_s_bracket(bm, y_sign, 0.52, 2.02, 4.78, 5.92, thickness_x=0.28)

    add_box(bm, (1.54, 1.54, 0.10), (0.0, 0.0, H - 0.05))
    return finalize_bmesh(bm, "StrongPeakPillar", col, mat, smooth_angle_deg=36.0, box_uv_scale=0.4)


# ---- 1d. AvaiMonolith (3D Megalithic Tamil Anthropomorphic Monolith) -------


def build_avai_monolith(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Monumental 3D Ancient Tamil Megalithic Anthropomorphic Standing Stone (Mottur /
    Udaiyarnatham ~1000 BCE, unit height 1.0 m) — the historical origin of the AVAI emblem:
    rounded weathered stone head, broad sweeping wing-like outstretched arms with arched
    concave undersides, slender waist, wide flared monolithic base, hand-hewn granite thickness."""
    bm = bmesh.new()

    # Exact organic silhouette contour in (x, z) matching the Mottur / Udaiyarnatham monoliths
    # Ordered counter-clockwise around the perimeter in the X-Z plane (front faces +/-Y).
    outline = [
        # Grounded flared monolithic base (left to right)
        (-0.34, 0.00),
        (0.34, 0.00),
        # Right sweeping hip & tapered waist
        (0.27, 0.12),
        (0.20, 0.24),
        (0.15, 0.36),
        (0.145, 0.46),
        # Right concave arched under-arm sweeping out to bold squared wingtip
        (0.24, 0.50),
        (0.36, 0.49),
        (0.45, 0.46),
        (0.48, 0.52),
        (0.47, 0.65),
        (0.44, 0.77),
        # Right upper shoulder slope into neck
        (0.34, 0.76),
        (0.22, 0.74),
        (0.12, 0.76),
        (0.095, 0.81),
        # Rounded megalithic head
        (0.125, 0.88),
        (0.115, 0.95),
        (0.055, 0.995),
        (0.00, 1.00),
        (-0.055, 0.995),
        (-0.115, 0.95),
        (-0.125, 0.88),
        # Left neck & upper sweeping shoulder (subtle natural megalithic lift)
        (-0.095, 0.81),
        (-0.12, 0.76),
        (-0.23, 0.75),
        (-0.36, 0.79),
        (-0.46, 0.82),
        # Left bold winged arm outer edge & concave arched underside
        (-0.49, 0.70),
        (-0.48, 0.54),
        (-0.44, 0.47),
        (-0.34, 0.50),
        (-0.23, 0.50),
        (-0.145, 0.46),
        # Left tapered waist back down to flared base
        (-0.15, 0.36),
        (-0.21, 0.24),
        (-0.28, 0.12),
    ]

    # Build a solid 3D hand-hewn granite monolith with beveled front/back faces & tapered thickness
    n = len(outline)
    cx, cz = 0.0, 0.48
    rings = []
    # 4 depth layers from back face (-Y) -> back bevel -> front bevel -> front face (+Y)
    depth_layers = [
        (-0.095, 0.87),
        (-0.068, 1.00),
        (0.068, 1.00),
        (0.095, 0.87),
    ]
    for y_base, inset in depth_layers:
        ring = []
        for idx, (x, z) in enumerate(outline):
            # Thicker at the base (grounded monolith), slightly leaner at wings & head
            thick_scale = 1.28 - 0.42 * z
            # Subtle organic hand-chiseled undulation so it looks carved from real megalithic stone
            chisel = 0.006 * math.sin(idx * 1.9 + z * 9.0)
            vx = cx + (x - cx) * inset + chisel * 0.4
            vz = max(0.0, cz + (z - cz) * inset) if z > 0.01 else 0.0
            vy = y_base * thick_scale + chisel
            ring.append(bm.verts.new((vx, vy, vz)))
        rings.append(ring)

    # Connect side walls & chamfers cleanly
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    # Cap front & back faces via central spine vertex fan (clean convex/star-shaped triangulation via earcut)
    front_face = bm.faces.new(rings[-1])
    back_face = bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.triangulate(bm, faces=[front_face, back_face], quad_method="BEAUTY", ngon_method="BEAUTY")

    return finalize_bmesh(bm, "AvaiMonolith", col, mat, smooth_angle_deg=34.0, ground_z=True, box_uv_scale=2.2)


# ---- 1e. DravidaKuta (Karnata Dravida Hara Parapet Corner Shrine Finial) ---


def build_dravida_kuta(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Karnata Dravida miniature Kuta / Sala parapet shrine (height ~2.4 m) crowning the
    star corners of every horizontal roof Hara (Adam Hardy Progressive Multiplication +
    octagonal well corner shrines): square plinth + carved gala + curved bell sikhara + Kalasha."""
    bm = bmesh.new()
    # Miniature square shrine body & cornice (0.00 -> 1.10 m)
    add_prism_loft(
        bm,
        [
            (0.92, 0.92, 0.00),
            (0.92, 0.92, 0.24),
            (0.76, 0.76, 0.34),
            (0.76, 0.76, 0.84),
            (0.94, 0.94, 0.96),
            (0.94, 0.94, 1.10),
            (0.68, 0.68, 1.18),
        ],
        sides=4,
    )
    # Recessed griva neck + curved octagonal Dravida bell sikhara dome (1.16 -> 1.98 m)
    add_prism_loft(
        bm,
        [
            (0.60, 0.60, 1.16),
            (0.60, 0.60, 1.34),
            (0.84, 0.84, 1.44),
            (0.76, 0.76, 1.66),
            (0.50, 0.50, 1.86),
            (0.24, 0.24, 1.98),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )
    # Exact 3:6:6:1/2:6 Kalasha bud finial crowning the Kuta (1.96 -> 2.48 m)
    add_kalasha_finial(bm, 0.0, 0.0, 1.96, height=0.52, segments=10)
    return finalize_bmesh(bm, "DravidaKuta", col, mat, smooth_angle_deg=36.0, box_uv_scale=0.8)


# ---- 1c. PadmapithaRing (Double opposing lotus pedestal ring, REF-04) ------


def build_padmapitha_ring(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """REF-04 Double-Tier Padmapitha (5 : 1 : 3 : 2) open lotus ring (unit radius ~1.0, height 1.0):
    downward-curving maha-padma lower petals on upapitha + recessed waist + upward-blooming adhishthana petals."""
    bm = bmesh.new()
    # Open hollow ring (inner wall at r=0.72, sculpted opposing lotus outer profile r=0.80..1.04)
    # 64 segments = 4 segments per lotus petal lobe (smooth crest + crisp valley, no Nyquist zigzag)
    segs = 64
    # Cross-section loop around the annular ring (outer wall bottom->top, inner wall top->bottom)
    loop_pts = [
        # Outer upapitha plinth + downward maha-padma petals (5 parts)
        (1.04, 0.00, 0.0),
        (1.04, 0.14, 0.0),
        (1.00, 0.24, 0.045),
        (0.93, 0.40, 0.055),
        # Narrow recessed kantha waist (1 part)
        (0.84, 0.48, 0.0),
        (0.84, 0.56, 0.0),
        # Upward-blooming adhishthana lotus petals (3 parts)
        (0.95, 0.72, 0.055),
        (0.99, 0.84, 0.045),
        # Top patti coping lip (2 parts)
        (1.01, 0.92, 0.0),
        (1.01, 1.00, 0.0),
        # Inner skylight oculus vertical wall
        (0.74, 1.00, 0.0),
        (0.74, 0.00, 0.0),
    ]
    rings = []
    for i in range(segs):
        theta = (i / segs) * math.tau
        ca, sa = math.cos(theta), math.sin(theta)
        sec = []
        for r_base, z, amp in loop_pts:
            rad = r_base * (1.0 + amp * math.cos(16 * theta)) if amp > 0 else r_base
            sec.append(bm.verts.new((ca * rad, sa * rad, z)))
        rings.append(sec)

    m = len(loop_pts)
    for i in range(segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % segs]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((r0[j], r1[j], r1[k], r0[k]))

    return finalize_bmesh(bm, "PadmapithaRing", col, mat, smooth_angle_deg=38.0, box_uv_scale=1.5)


# ---- 2. LotusCrownPetal (Double-curved cupped lotus petal, unit scale) -----


def build_lotus_crown_petal(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Unit lotus petal: width 1.0 (X), length 1.0 (Y in Three.js -> Z in Blender),
    cupped thickness along Y so rotating/tilting matches MandapamScene's CROWN."""
    bm = bmesh.new()
    # Parametric grid: u in [-1, 1] across width, v in [0, 1] from base to pointed tip.
    rows = 10
    cols = 6  # across width
    front_grid = []
    back_grid = []

    for r in range(rows + 1):
        v = r / rows
        # Classic pointed lotus silhouette width envelope
        half_w = 0.50 * math.sin(math.pi * (v ** 0.72)) * (1.0 - 0.12 * v)
        if v == 0.0:
            half_w = 0.16
        elif v == 1.0:
            half_w = 0.004

        # Graceful S-curve: cups inward around the Bubble, tip gently flares outward (-Y -> +Z in glTF)
        curve_y = -0.14 * math.sin(math.pi * v) + 0.08 * (v ** 2.6)
        thickness = 0.085 * (1.0 - 0.72 * v)

        f_row = []
        b_row = []
        for c in range(cols + 1):
            u = -1.0 + 2.0 * (c / cols)  # -1..+1
            x = u * half_w
            # Cupping across width + subtle central spine rib on outer back
            cup = 0.095 * (1.0 - u * u) * math.sin(math.pi * v)
            rib = 0.032 * math.exp(-((u * 3.8) ** 2)) * math.sin(math.pi * v)
            edge_taper = thickness * (0.28 + 0.72 * math.sqrt(max(0.0, 1.0 - u * u)))

            y_front = curve_y + cup + edge_taper * 0.5
            y_back = curve_y + cup - edge_taper * 0.5 - rib
            f_row.append(bm.verts.new((x, y_front, v)))
            b_row.append(bm.verts.new((x, y_back, v)))
        front_grid.append(f_row)
        back_grid.append(b_row)

    for r in range(rows):
        for c in range(cols):
            # Inner/front face
            bm.faces.new(
                (front_grid[r][c], front_grid[r][c + 1], front_grid[r + 1][c + 1], front_grid[r + 1][c])
            )
            # Outer/back face
            bm.faces.new(
                (back_grid[r][c + 1], back_grid[r][c], back_grid[r + 1][c], back_grid[r + 1][c + 1])
            )

    # Stitch outer rim (left, right, base, tip)
    for r in range(rows):
        bm.faces.new((front_grid[r][0], front_grid[r + 1][0], back_grid[r + 1][0], back_grid[r][0]))
        bm.faces.new(
            (back_grid[r][cols], back_grid[r + 1][cols], front_grid[r + 1][cols], front_grid[r][cols])
        )
    for c in range(cols):
        bm.faces.new((back_grid[0][c], back_grid[0][c + 1], front_grid[0][c + 1], front_grid[0][c]))
        bm.faces.new(
            (front_grid[rows][c], front_grid[rows][c + 1], back_grid[rows][c + 1], back_grid[rows][c])
        )

    return finalize_bmesh(bm, "LotusCrownPetal", col, mat, smooth_angle_deg=55.0, ground_z=True, box_uv_scale=1.2)


# ---- 3. KutthuVilakku (Central Sangam Standing Bronze Oil Lamp, 3.35 m) ----


def build_kutthu_vilakku(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    # Authentic tiered South Indian Kutthu Vilakku profile:
    # Wide lotus base -> ringed baluster stem -> wide 5-spout oil basin -> kalasa/annam finial
    profile = [
        (0.78, 0.00),
        (0.78, 0.12),
        (0.68, 0.22),
        (0.62, 0.30),
        (0.46, 0.42),
        (0.32, 0.56),
        (0.22, 0.68),
        # Lower decorative knot
        (0.28, 0.86),
        (0.20, 1.00),
        (0.17, 1.38),
        # Central baluster knot
        (0.26, 1.56),
        (0.24, 1.66),
        (0.16, 1.80),
        (0.15, 2.12),
        # Upper collar below oil bowl
        (0.26, 2.28),
        (0.19, 2.38),
        # Wide scalloped 5-wick oil bowl (Agal)
        (0.48, 2.48),
        (0.74, 2.60),
        (0.78, 2.68),
        (0.68, 2.71),
        (0.42, 2.58),
        # Central stem rising to finial
        (0.16, 2.64),
        (0.14, 2.86),
        # Kalasa / Annam crest finial
        (0.22, 2.98),
        (0.19, 3.10),
        (0.09, 3.22),
        (0.03, 3.34),
        (0.00, 3.40),
    ]
    add_lathe(
        bm,
        profile,
        segments=20,
        scallop_lobes=5,
        scallop_amp=0.14,
        scallop_z_range=(2.54, 2.72),
    )

    # Subtle prabhavali halo ring framing the finial crest
    ring_r = 0.24
    ring_tube = 0.025
    ring_z = 3.06
    segs = 14
    tube_segs = 6
    rings = []
    for i in range(segs):
        a = (i / segs) * math.tau
        cx = math.cos(a) * ring_r
        cz = ring_z + math.sin(a) * ring_r * 1.15
        nx, nz = math.cos(a), math.sin(a)
        tr = []
        for j in range(tube_segs):
            b = (j / tube_segs) * math.tau
            vx = cx + nx * math.cos(b) * ring_tube
            vy = math.sin(b) * ring_tube
            vz = cz + nz * math.cos(b) * ring_tube
            tr.append(bm.verts.new((vx, vy, vz)))
        rings.append(tr)
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(tube_segs):
            k = (j + 1) % tube_segs
            bm.faces.new((r0[j], r0[k], r1[k], r1[j]))

    return finalize_bmesh(bm, "KutthuVilakku", col, mat, smooth_angle_deg=42.0, box_uv_scale=0.8)


# ---- 4. DeepaSthambam (Approach Carved Granite Lamp Pillar, 3.20 m) --------


def build_deepa_sthambam(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    # Stepped square stone plinth
    add_prism_loft(
        bm,
        [
            (0.86, 0.86, 0.00),
            (0.86, 0.86, 0.22),
            (0.74, 0.74, 0.34),
            (0.68, 0.68, 0.66),
            (0.56, 0.56, 0.78),
        ],
        sides=4,
    )
    # Octagonal tapered stone shaft
    add_prism_loft(
        bm,
        [
            (0.42, 0.42, 0.76),
            (0.36, 0.36, 1.56),
            (0.43, 0.43, 1.66),
            (0.35, 0.35, 1.76),
            (0.31, 0.31, 2.52),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )
    # Carved scalloped lotus oil bowl on top
    bowl = [
        (0.29, 2.50),
        (0.44, 2.66),
        (0.70, 2.86),
        (0.76, 3.04),
        (0.68, 3.12),
        (0.54, 2.94),
        (0.00, 2.88),
    ]
    add_lathe(bm, bowl, segments=16, scallop_lobes=8, scallop_amp=0.07, scallop_z_range=(2.75, 3.14))
    return finalize_bmesh(bm, "DeepaSthambam", col, mat, smooth_angle_deg=38.0, box_uv_scale=0.6)


# ---- 5. PulavarSeat (Sangam Council Scholar Seat + Olai-Suvadi Lectern) ----


def build_pulavar_seat(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Curved carved stone dais bench facing +Y (rotated to face center in Three.js),
    with a low palm-leaf manuscript (Olai-Suvadi) lectern in front."""
    bm = bmesh.new()
    # Curved low granite bench along an arc (width ~2.1 m, depth ~0.95 m, seat height 0.52 m)
    arc_segs = 8
    r_inner = 4.15
    r_outer = 5.05
    arc_half = 0.21  # radians (~2.0 m arc length)
    y_shift = (r_inner + r_outer) * 0.5  # center bench at origin

    def add_arc_tier(r0: float, r1: float, z0: float, z1: float, half_a: float) -> None:
        inner_b, outer_b, inner_t, outer_t = [], [], [], []
        for i in range(arc_segs + 1):
            a = -half_a + (2.0 * half_a * i) / arc_segs
            ca, sa = math.sin(a), math.cos(a)
            inner_b.append(bm.verts.new((r0 * ca, y_shift - r0 * sa, z0)))
            outer_b.append(bm.verts.new((r1 * ca, y_shift - r1 * sa, z0)))
            inner_t.append(bm.verts.new((r0 * ca, y_shift - r0 * sa, z1)))
            outer_t.append(bm.verts.new((r1 * ca, y_shift - r1 * sa, z1)))
        for i in range(arc_segs):
            bm.faces.new((inner_t[i], inner_t[i + 1], outer_t[i + 1], outer_t[i]))
            bm.faces.new((outer_b[i], outer_b[i + 1], inner_b[i + 1], inner_b[i]))
            bm.faces.new((inner_b[i], inner_b[i + 1], inner_t[i + 1], inner_t[i]))
            bm.faces.new((outer_t[i], outer_t[i + 1], outer_b[i + 1], outer_b[i]))
        bm.faces.new((inner_b[0], inner_t[0], outer_t[0], outer_b[0]))
        bm.faces.new((outer_b[-1], outer_t[-1], inner_t[-1], inner_b[-1]))

    # Molded seat plinth, recessed waist, wide seat slab, and low carved back-rest coping
    add_arc_tier(r_inner - 0.08, r_outer + 0.08, 0.00, 0.14, arc_half + 0.015)
    add_arc_tier(r_inner + 0.04, r_outer - 0.04, 0.14, 0.36, arc_half)
    add_arc_tier(r_inner - 0.04, r_outer + 0.04, 0.36, 0.50, arc_half + 0.01)
    # Low carved back rail along the outer rim
    add_arc_tier(r_outer - 0.14, r_outer + 0.02, 0.50, 0.78, arc_half - 0.01)

    # Olai-Suvadi lectern (low angled stone reading stand + palm-leaf bundle in front of bench)
    lectern_y = 0.92
    add_box(bm, (0.48, 0.36, 0.10), (0.0, lectern_y, 0.05), bevel=0.02)
    add_box(bm, (0.28, 0.22, 0.34), (0.0, lectern_y, 0.26), bevel=0.02)
    # Tilted reading desk top
    add_box(bm, (0.64, 0.42, 0.06), (0.0, lectern_y, 0.46), rot_euler=(-0.28, 0.0, 0.0), bevel=0.015)
    # Palm-leaf bundle (ஓலைச்சுவடி) resting on lectern
    add_box(bm, (0.44, 0.14, 0.055), (0.0, lectern_y, 0.51), rot_euler=(-0.28, 0.0, 0.0), bevel=0.012)

    return finalize_bmesh(bm, "PulavarSeat", col, mat, smooth_angle_deg=35.0, box_uv_scale=0.7)


# ---- 6. SangamTorana (Ceremonial Stone Gateway Arch, span 9.4 m) -----------


def build_sangam_torana(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    half_span = 5.4  # clear opening ~9.4 m wide for the 9 m Welcome avenue
    pilaster_h = 6.2

    # Twin carved gateway pilasters
    for side in (-1.0, 1.0):
        px = side * half_span
        add_box(bm, (1.75, 1.75, 0.55), (px, 0.0, 0.275), bevel=0.05)
        add_box(bm, (1.35, 1.35, 1.15), (px, 0.0, 1.12), bevel=0.04)
        # Octagonal upper shaft
        oct_pts = [
            (0.56, 0.56, 1.68),
            (0.50, 0.50, 5.15),
            (0.64, 0.64, 5.45),
        ]
        rings = []
        for rx, ry, z in oct_pts:
            ring = []
            for i in range(8):
                a = math.pi / 8 + (i / 8) * math.tau
                ring.append(bm.verts.new((px + math.cos(a) * rx, math.sin(a) * ry, z)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for i in range(8):
                j = (i + 1) % 8
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rings[-1])
        # Corbel capital
        add_box(bm, (1.65, 1.35, 0.45), (px, 0.0, 5.68), bevel=0.05)
        add_box(bm, (2.25, 1.10, 0.34), (px, 0.0, 6.04), bevel=0.04)

    # Double stepped stone lintel beam (Utthiram) + carved overhanging Kodungai cornice
    add_box(bm, (half_span * 2 + 2.4, 1.15, 0.52), (0.0, 0.0, pilaster_h + 0.26), bevel=0.05)
    add_box(bm, (half_span * 2 + 3.1, 1.65, 0.34), (0.0, 0.0, pilaster_h + 0.70), bevel=0.06)

    # Sculpted curved Makara-Torana crest arch rising in the center
    arch_segs = 12
    arch_span = 4.2
    arch_rise = 1.65
    base_z = pilaster_h + 0.85
    for i in range(arch_segs):
        t0 = -1.0 + 2.0 * (i / arch_segs)
        t1 = -1.0 + 2.0 * ((i + 1) / arch_segs)
        tm = 0.5 * (t0 + t1)
        x0, z0 = t0 * arch_span, base_z + arch_rise * (1.0 - t0 * t0)
        x1, z1 = t1 * arch_span, base_z + arch_rise * (1.0 - t1 * t1)
        seg_len = math.hypot(x1 - x0, z1 - z0) + 0.06
        slope = math.atan2(z1 - z0, x1 - x0)
        add_box(
            bm,
            (seg_len, 0.72, 0.42),
            (0.5 * (x0 + x1), 0.0, 0.5 * (z0 + z1)),
            rot_euler=(0.0, -slope, 0.0),
            bevel=0.04,
        )

    # Three REF-03 Kalasha finials (exact 3:6:6:1/2:6 ratio) crowning the Torana arch & pilasters
    for fx, fz, h_k in (
        (0.0, base_z + arch_rise + 0.18, 1.55),
        (-half_span, pilaster_h + 0.86, 1.15),
        (half_span, pilaster_h + 0.86, 1.15),
    ):
        add_kalasha_finial(bm, fx, 0.0, fz, h_k, segments=14)

    return finalize_bmesh(bm, "SangamTorana", col, mat, smooth_angle_deg=36.0, box_uv_scale=0.35)


# ---- 7. BalustradeRail (Carved scrolled stone stair parapet) ---------------


def build_balustrade_rail(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Sloped stone stair balustrade running from X=0 (top, Z=2.25) down to X=10.5 (foot, Z=0),
    with a scrolled stone end-volute at the foot of the stairs."""
    bm = bmesh.new()
    run = 10.5
    top_z = PODIUM_TOP
    rail_h = 0.82
    w = 0.56

    # Profile of the stepped/sloped balustrade wall + rounded stone handrail coping
    pts = [
        (0.0, 0.0),
        (run, 0.0),
        (run + 0.55, 0.22),
        (run + 0.70, 0.65),
        (run + 0.35, 0.96),
        (run - 0.15, 0.84),
        (0.40, top_z + rail_h),
        (0.0, top_z + rail_h),
    ]
    front, back = [], []
    for x, z in pts:
        front.append(bm.verts.new((x, -w / 2, z)))
        back.append(bm.verts.new((x, w / 2, z)))
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))

    # Beveled stone coping cap along the top slope
    slope = math.atan2(top_z, run)
    add_box(
        bm,
        (math.hypot(run, top_z) - 0.4, w + 0.14, 0.16),
        (run * 0.48, 0.0, top_z * 0.52 + rail_h + 0.02),
        rot_euler=(0.0, slope, 0.0),
        bevel=0.03,
    )
    # Carved scroll finial drum at the bottom end of the rail
    drum_prof = [(0.36, -0.34), (0.40, -0.28), (0.40, 0.28), (0.36, 0.34)]
    bm_d = bmesh.new()
    add_lathe(bm_d, drum_prof, segments=12)
    bmesh.ops.rotate(bm_d, verts=bm_d.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm_d, verts=bm_d.verts, vec=(run + 0.26, 0.0, 0.56))
    tmp = bpy.data.meshes.new("_tmp_d")
    bm_d.to_mesh(tmp)
    bm_d.free()
    bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)

    return finalize_bmesh(bm, "BalustradeRail", col, mat, smooth_angle_deg=38.0, box_uv_scale=0.5)


# ---- 8. KurinjiPeak (Sculpted ridged granite mountain crag, unit scale) ----


def build_kurinji_peak(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Multi-peaked Western Ghats granite massif (main crag + shoulder ridge + rocky buttress)."""
    bm = bmesh.new()

    def add_crag(cx: float, cy: float, rx: float, ry: float, h: float, phase: float) -> None:
        rings_n = 9
        segs = 18
        rings = []
        for r_i in range(rings_n):
            t = r_i / (rings_n - 1)
            # Steep granite cliff mid-slope, softened dome/ridge crest
            z = h * (math.sin(t * math.pi * 0.5) ** 1.15)
            base = (1.0 - t) ** 0.72
            if r_i == rings_n - 1:
                rings.append([bm.verts.new((cx + 0.06 * rx, cy - 0.04 * ry, h))])
                continue
            ring = []
            for s in range(segs):
                a = (s / segs) * math.tau
                ridge = (
                    1.0
                    + 0.22 * math.cos(3 * a + phase)
                    + 0.14 * math.sin(5 * a - phase * 1.4 + t * 2.1)
                    + 0.09 * math.cos(2 * a + t * 3.0)
                )
                rad_x = max(0.06, base * ridge) * rx
                rad_y = max(0.06, base * ridge) * ry
                # Natural granite terrace step halfway up
                terrace = 0.03 * h * math.sin(t * math.pi * 4.0) * (1.0 - t)
                ring.append(
                    bm.verts.new((cx + 0.08 * t * rx + math.cos(a) * rad_x, cy - 0.05 * t * ry + math.sin(a) * rad_y, max(0.0, z + terrace)))
                )
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            if len(b) == 1:
                tip = b[0]
                for i in range(len(a)):
                    bm.faces.new((a[i], a[(i + 1) % len(a)], tip))
            else:
                for i in range(len(a)):
                    j = (i + 1) % len(a)
                    bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(list(reversed(rings[0])))

    # Main Kurinji summit + secondary rocky shoulder + low foothill spur
    add_crag(0.0, 0.0, 0.92, 0.80, 1.0, 0.4)
    add_crag(0.58, 0.26, 0.62, 0.56, 0.68, 1.9)
    add_crag(-0.52, -0.30, 0.56, 0.50, 0.52, 3.4)

    return finalize_bmesh(bm, "KurinjiPeak", col, mat, smooth_angle_deg=42.0, box_uv_scale=2.0)


# ---- 9. BanyanTree (Organic multi-cluster Tamil woodland tree) -------------


def build_banyan_tree(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    bark_col = (0.86, 0.74, 0.60)
    leaf_col = (1.0, 1.0, 1.0)  # Neutral white so Three.js instanceColor tints lush hues

    # Buttressed, gently tapering trunk + classic Banyan aerial prop roots
    trunk_prof = [(0.64, 0.0), (0.44, 0.9), (0.35, 2.2), (0.40, 3.6), (0.30, 4.5)]
    v_before = set(bm.verts)
    add_lathe(bm, trunk_prof, segments=8, scallop_lobes=4, scallop_amp=0.14, scallop_z_range=(0.0, 1.2))
    for angle, lean_r in ((0.2, 1.6), (2.3, 1.5), (4.4, 1.4)):
        bx, by = math.cos(angle) * lean_r, math.sin(angle) * lean_r
        add_box(
            bm,
            (0.28, 0.28, 2.3),
            (bx * 0.55, by * 0.55, 4.35),
            rot_euler=(math.sin(angle) * 0.55, -math.cos(angle) * 0.55, 0.0),
        )
        # Slender Banyan aerial prop root descending to the ground
        add_box(bm, (0.11, 0.11, 4.4), (bx * 0.95, by * 0.95, 2.2))
    bark_verts = [v for v in bm.verts if v not in v_before]
    paint_verts(bm, bark_verts, bark_col)

    # 6 overlapping rounded organic foliage lobes (subdivisions=2 for lush rounded silhouette)
    clusters = [
        ((0.0, 0.0, 6.4), (2.8, 2.6, 1.85)),
        ((1.85, 0.65, 5.55), (2.1, 1.95, 1.4)),
        ((-1.65, 1.1, 5.5), (2.05, 2.0, 1.38)),
        ((-0.55, -1.75, 5.65), (2.2, 1.85, 1.42)),
        ((1.2, -1.35, 5.45), (1.7, 1.65, 1.25)),
        ((0.35, 0.25, 7.65), (1.85, 1.75, 1.25)),
    ]
    for idx, (pos, scale) in enumerate(clusters):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        c_verts = ret["verts"]
        for v in c_verts:
            ang = math.atan2(v.co.y, v.co.x)
            wob = 1.0 + 0.10 * math.sin(3 * ang + idx * 1.7) * math.cos(2 * v.co.z)
            v.co = Vector(
                (pos[0] + v.co.x * scale[0] * wob, pos[1] + v.co.y * scale[1] * wob, pos[2] + v.co.z * scale[2] * wob)
            )
        shade = 0.86 + 0.14 * (pos[2] - 5.4) / 2.25
        paint_verts(bm, c_verts, (leaf_col[0] * shade, leaf_col[1] * shade, leaf_col[2] * shade))

    return finalize_bmesh(bm, "BanyanTree", col, mat, smooth_angle_deg=70.0, box_uv_scale=0.5)


# ---- 10. CoconutPalm (Gracefully curved coastal palm — தென்னை மரம்) -------


def build_coconut_palm(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    bark_col = (0.88, 0.76, 0.62)
    leaf_col = (1.0, 1.0, 1.0)

    # Gracefully arched ringed trunk (height ~9.4 m, gentle coastal wind lean)
    segs = 10
    sides = 6
    trunk_rings = []
    for i in range(segs + 1):
        t = i / segs
        z = t * 9.3
        lean_x = 1.45 * (t ** 1.7)
        rad = 0.34 * (1.0 - 0.52 * t)
        ring = []
        for s in range(sides):
            a = (s / sides) * math.tau
            ring.append(bm.verts.new((lean_x + math.cos(a) * rad, math.sin(a) * rad, z)))
        trunk_rings.append(ring)
    for a, b in zip(trunk_rings, trunk_rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(trunk_rings[0])))
    bm.faces.new(trunk_rings[-1])
    paint_verts(bm, list(bm.verts), bark_col)

    # 9 arching sculpted palm fronds radiating from crown top (1.45, 0, 9.25)
    crown = Vector((1.45, 0.0, 9.25))
    frond_count = 9
    for f in range(frond_count):
        v_pre = set(bm.verts)
        az = (f / frond_count) * math.tau + 0.15 * (f % 2)
        droop = 0.38 if f % 2 == 0 else 0.62
        length = 3.55 if f % 2 == 0 else 3.10
        f_segs = 5
        left_v, mid_v, right_v = [], [], []
        ca, sa = math.cos(az), math.sin(az)
        tx, ty = -sa, ca  # tangent
        for s in range(f_segs + 1):
            u = s / f_segs
            r_out = u * length
            z_arc = 0.85 * math.sin(math.pi * u * 0.72) - droop * (u ** 2.1) * 2.4
            w_half = 0.52 * math.sin(math.pi * (u ** 0.7))
            c_pt = crown + Vector((ca * r_out, sa * r_out, z_arc))
            mid_v.append(bm.verts.new(c_pt + Vector((0.0, 0.0, 0.08 * math.sin(math.pi * u)))))
            left_v.append(bm.verts.new(c_pt + Vector((tx * w_half, ty * w_half, -0.14 * w_half))))
            right_v.append(bm.verts.new(c_pt - Vector((tx * w_half, ty * w_half, 0.14 * w_half))))
        for s in range(f_segs):
            # Single-sided folded V-blade fronds (rendered double-sided in Three.js & Cycles)
            bm.faces.new((mid_v[s], mid_v[s + 1], left_v[s + 1], left_v[s]))
            bm.faces.new((right_v[s], right_v[s + 1], mid_v[s + 1], mid_v[s]))
        paint_verts(bm, [v for v in bm.verts if v not in v_pre], leaf_col)

    return finalize_bmesh(bm, "CoconutPalm", col, mat, smooth_angle_deg=55.0, box_uv_scale=0.5)


# ---- 11. PalmyraTree (Tall Tamil Palmyra Fan Palm — பனை மரம் — for Palai) --


def build_palmyra_tree(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    bark_col = (0.78, 0.66, 0.54)
    leaf_col = (1.0, 1.0, 1.0)

    # Tall straight dark-ringed Palmyra trunk (height ~10.2 m)
    prof = [(0.48, 0.0), (0.36, 1.2), (0.30, 5.5), (0.24, 9.6), (0.32, 10.2)]
    add_lathe(bm, prof, segments=6)
    paint_verts(bm, list(bm.verts), bark_col)

    # Compact starburst fan-palm crown
    crown = Vector((0.0, 0.0, 10.1))
    v_pre = set(bm.verts)
    for f in range(8):
        az = (f / 8) * math.tau
        pitch = 0.25 if f % 2 == 0 else -0.35
        ca, sa = math.cos(az), math.sin(az)
        tx, ty = -sa, ca
        p0 = crown
        p1 = crown + Vector((ca * 1.15, sa * 1.15, 0.55 + pitch * 0.6))
        p2 = crown + Vector((ca * 2.15, sa * 2.15, 0.15 + pitch * 1.2))
        v0 = bm.verts.new(p0)
        vl = bm.verts.new(p1 + Vector((tx * 0.68, ty * 0.68, -0.08)))
        vr = bm.verts.new(p1 - Vector((tx * 0.68, ty * 0.68, 0.08)))
        vt = bm.verts.new(p2)
        bm.faces.new((v0, vl, vt, vr))
    paint_verts(bm, [v for v in bm.verts if v not in v_pre], leaf_col)

    return finalize_bmesh(bm, "PalmyraTree", col, mat, smooth_angle_deg=50.0, box_uv_scale=0.5)


# ---- 12. SangamThoni (Traditional curved Tamil wooden boat for Neithal) ----


def build_sangam_thoni(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    # Watertight curved-prow Tamil coastal boat (length 7.6 m, beam 1.8 m)
    stations = 11
    hull_rings = []
    for i in range(stations):
        t = -1.0 + 2.0 * (i / (stations - 1))
        x = t * 3.8
        w = 0.90 * max(0.05, (1.0 - t * t) ** 0.68)
        keel_z = 0.68 * (t ** 4)
        gunwale_z = 0.72 + 0.64 * (t ** 2)
        in_z = keel_z + 0.16
        # Clean non-self-intersecting U-shell cross section
        ring = [
            bm.verts.new((x, 0.0, keel_z)),
            bm.verts.new((x, w * 0.68, keel_z + 0.18)),
            bm.verts.new((x, w, gunwale_z)),
            bm.verts.new((x, w * 0.86, gunwale_z)),
            bm.verts.new((x, w * 0.56, in_z + 0.12)),
            bm.verts.new((x, 0.0, in_z)),
            bm.verts.new((x, -w * 0.56, in_z + 0.12)),
            bm.verts.new((x, -w * 0.86, gunwale_z)),
            bm.verts.new((x, -w, gunwale_z)),
            bm.verts.new((x, -w * 0.68, keel_z + 0.18)),
        ]
        hull_rings.append(ring)
    n_pts = len(hull_rings[0])
    for a, b in zip(hull_rings, hull_rings[1:]):
        for j in range(n_pts):
            k = (j + 1) % n_pts
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bm.faces.new(list(reversed(hull_rings[0])))
    bm.faces.new(hull_rings[-1])

    # Three clean wooden bench thwarts spanning cleanly inside the gunwales
    for tx, tw in ((-1.35, 1.38), (0.0, 1.56), (1.35, 1.38)):
        add_box(bm, (0.30, tw, 0.09), (tx, 0.0, 0.66))

    return finalize_bmesh(bm, "SangamThoni", col, mat, smooth_angle_deg=45.0, box_uv_scale=0.8)


# ---- 13. KalangaraiVilakkam (Sangam Coastal Lighthouse, 16 m) & Nadukal ----


def build_kalangarai_vilakkam(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    bm = bmesh.new()
    # Stepped circular granite bastion base (0 -> 2.4 m)
    add_lathe(
        bm,
        [(4.2, 0.0), (4.2, 0.8), (3.6, 1.2), (3.4, 2.4)],
        segments=12,
    )
    # Tapered octagonal stone lighthouse tower (2.4 -> 13.4 m)
    add_prism_loft(
        bm,
        [
            (3.0, 3.0, 2.3),
            (2.45, 2.45, 7.6),
            (2.65, 2.65, 7.95),
            (2.35, 2.35, 8.2),
            (1.95, 1.95, 13.0),
            (2.55, 2.55, 13.5),
            (2.55, 2.55, 14.0),
        ],
        sides=8,
        angle_offset=math.pi / 8,
    )
    # Crown parapet & fire-beacon brazier dish (14.0 -> 15.8 m)
    brazier = [
        (1.4, 14.0),
        (1.6, 14.6),
        (1.9, 15.2),
        (1.65, 15.5),
        (1.1, 14.9),
        (0.0, 14.85),
    ]
    add_lathe(bm, brazier, segments=12, scallop_lobes=6, scallop_amp=0.06, scallop_z_range=(14.9, 15.6))

    return finalize_bmesh(bm, "KalangaraiVilakkam", col, mat, smooth_angle_deg=38.0, box_uv_scale=0.35)


def build_nadukal(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Sangam Hero Stone (நடுகல்) — stepped granite base + upright arched memorial stele (3.6 m)."""
    bm = bmesh.new()
    # Stepped base
    add_box(bm, (2.3, 1.5, 0.42), (0.0, 0.0, 0.21), bevel=0.05)
    add_box(bm, (1.85, 1.15, 0.36), (0.0, 0.0, 0.58), bevel=0.04)

    # Upright granite stele with arched apex
    arch_pts = [
        (-0.72, 0.72),
        (0.72, 0.72),
        (0.68, 2.75),
        (0.54, 3.22),
        (0.28, 3.50),
        (0.00, 3.62),
        (-0.28, 3.50),
        (-0.54, 3.22),
        (-0.68, 2.75),
    ]
    d = 0.42
    front, back = [], []
    for x, z in arch_pts:
        front.append(bm.verts.new((x, -d / 2, z)))
        back.append(bm.verts.new((x, d / 2, z)))
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(arch_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))

    # Subtle carved relief tablet inset on front face
    add_box(bm, (0.94, 0.08, 1.55), (0.0, -d / 2 - 0.03, 1.95), bevel=0.02)

    return finalize_bmesh(bm, "Nadukal", col, mat, smooth_angle_deg=36.0, box_uv_scale=0.6)


# ---- Main Kit Builder, Cycles Showcase Render, and GLB Export --------------


def build_kit() -> dict[str, bpy.types.Object]:
    clear_scene()
    col = ensure_collection("SangamKit")

    mat_granite = make_material("SangamGranite", (0.62, 0.51, 0.37), roughness=0.86)
    mat_granite_dark = make_material("SangamGraniteDark", (0.42, 0.33, 0.23), roughness=0.88)
    mat_plaster = make_material("SangamPlaster", (0.82, 0.74, 0.58), roughness=0.78)
    mat_bronze = make_material("SangamBronze", (0.48, 0.34, 0.16), roughness=0.36, metallic=0.72)
    mat_wood = make_material("SangamWood", (0.36, 0.24, 0.15), roughness=0.82)
    mat_foliage = make_material("SangamFoliage", (0.36, 0.48, 0.24), roughness=0.88)

    assets = {
        "SangamPillar": build_sangam_pillar(col, mat_granite),
        "StrongPeakPillar": build_strong_peak_pillar(col, mat_granite),
        "AvaiMonolith": build_avai_monolith(col, mat_granite),
        "DravidaKuta": build_dravida_kuta(col, mat_granite),
        "PadmapithaRing": build_padmapitha_ring(col, mat_plaster),
        "LotusCrownPetal": build_lotus_crown_petal(col, mat_plaster),
        "KutthuVilakku": build_kutthu_vilakku(col, mat_bronze),
        "DeepaSthambam": build_deepa_sthambam(col, mat_granite_dark),
        "PulavarSeat": build_pulavar_seat(col, mat_granite),
        "SangamTorana": build_sangam_torana(col, mat_granite),
        "BalustradeRail": build_balustrade_rail(col, mat_granite),
        "KurinjiPeak": build_kurinji_peak(col, mat_granite_dark),
        "BanyanTree": build_banyan_tree(col, mat_foliage),
        "CoconutPalm": build_coconut_palm(col, mat_foliage),
        "PalmyraTree": build_palmyra_tree(col, mat_foliage),
        "SangamThoni": build_sangam_thoni(col, mat_wood),
        "KalangaraiVilakkam": build_kalangarai_vilakkam(col, mat_granite),
        "Nadukal": build_nadukal(col, mat_granite_dark),
    }

    # Ensure every asset sits cleanly at origin (0,0,0) for export
    for obj in assets.values():
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)

    return assets


def export_glb(filepath: str, assets: dict[str, bpy.types.Object]) -> dict:
    out_path = Path(filepath).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in assets.values():
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_vertex_color="MATERIAL",
        export_materials="PLACEHOLDER",
        export_draco_mesh_compression_enable=False,
    )

    stats = {}
    total_tris = 0
    for name, obj in assets.items():
        tris = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
        total_tris += tris
        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        dims = (
            round(max(v.x for v in bb) - min(v.x for v in bb), 3),
            round(max(v.y for v in bb) - min(v.y for v in bb), 3),
            round(max(v.z for v in bb) - min(v.z for v in bb), 3),
        )
        min_z = round(min(v.z for v in bb), 4)
        stats[name] = {"tris": tris, "dims_xyz": dims, "min_z": min_z}

    return {
        "glb_path": str(out_path),
        "glb_bytes": out_path.stat().st_size,
        "total_tris": total_tris,
        "assets": stats,
    }


def render_showcase(out_dir: str, assets: dict[str, bpy.types.Object]) -> list[str]:
    """Arrange a temporary showcase turntable of hero assets and render inspection PNGs via Cycles."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Save original positions and lay out hero pieces side-by-side for visual audit
    saved_locs = {name: obj.location.copy() for name, obj in assets.items()}
    saved_scales = {name: obj.scale.copy() for name, obj in assets.items()}

    # Hero lineup row 1 (Mandapam craft) & row 2 (World landmarks & flora)
    layout = {
        "SangamPillar": (-6.0, 0.0, 0.0, 1.0),
        "StrongPeakPillar": (-9.5, 0.0, 0.0, 1.0),
        "PadmapithaRing": (0.0, 18.0, 0.0, 4.5),
        "KutthuVilakku": (-2.5, 0.0, 0.0, 1.0),
        "PulavarSeat": (0.8, 0.0, 0.0, 1.0),
        "DeepaSthambam": (4.0, 0.0, 0.0, 1.0),
        "LotusCrownPetal": (6.6, 0.0, 0.0, 3.6),
        "SangamTorana": (0.0, 9.5, 0.0, 1.0),
        "BalustradeRail": (-13.5, 3.0, 0.0, 0.7),
        "KalangaraiVilakkam": (12.5, 9.5, 0.0, 0.7),
        "Nadukal": (-10.5, 8.5, 0.0, 1.0),
        "SangamThoni": (-8.5, -5.0, 0.0, 0.9),
        "BanyanTree": (10.5, -3.5, 0.0, 0.7),
        "CoconutPalm": (15.5, -2.0, 0.0, 0.7),
        "PalmyraTree": (19.0, 1.0, 0.0, 0.65),
        "KurinjiPeak": (-16.0, 12.0, 0.0, 6.0),
    }
    for name, (x, y, z, sc) in layout.items():
        if name in assets:
            assets[name].location = (x, y, z)
            assets[name].scale = (sc, sc, sc)

    # Ground plane, warm South Indian sun, soft sky world
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.01))
    ground = bpy.context.active_object
    ground.data.materials.append(make_material("ShowcaseFloor", (0.76, 0.70, 0.58), roughness=0.92))

    scene = bpy.context.scene
    world = bpy.data.worlds.new("ShowcaseWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.88, 0.84, 0.76, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 45
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    def aim(loc: tuple[float, float, float], target: tuple[float, float, float], lens: float = 45.0) -> None:
        cam.location = Vector(loc)
        cam_data.lens = lens
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    renders = []
    # Shot 1: Hero architectural detail lineup (Pillar, Kutthu Vilakku, Pulavar Seat, Deepa Sthambam, Lotus Petal)
    aim((0.5, -13.5, 4.6), (0.5, 0.0, 2.8), lens=48.0)
    p1 = str(out / "kit_hero_craft.png")
    scene.render.filepath = p1
    bpy.ops.render.render(write_still=True)
    renders.append(p1)

    # Shot 2: Full kit overview (Torana, Lighthouse, Nadukal, Boats, Palms, Banyan, Kurinji Peak)
    aim((2.5, -34.0, 16.5), (1.5, 4.0, 3.2), lens=30.0)
    p2 = str(out / "kit_world_overview.png")
    scene.render.filepath = p2
    bpy.ops.render.render(write_still=True)
    renders.append(p2)

    # Clean up temporary showcase objects and restore asset origins
    for obj in (ground, sun, cam):
        bpy.data.objects.remove(obj, do_unlink=True)
    for name, obj in assets.items():
        obj.location = saved_locs[name]
        obj.scale = saved_scales[name]

    return renders


def main(argv: list[str] | None = None) -> dict:
    args = argv if argv is not None else (sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    export_path = None
    render_dir = None
    blend_path = None
    i = 0
    while i < len(args):
        if args[i] == "--export" and i + 1 < len(args):
            export_path = args[i + 1]
            i += 2
        elif args[i] == "--render-dir" and i + 1 < len(args):
            render_dir = args[i + 1]
            i += 2
        elif args[i] == "--save-blend" and i + 1 < len(args):
            blend_path = args[i + 1]
            i += 2
        else:
            i += 1

    assets = build_kit()
    result: dict = {"count": len(assets)}
    if export_path:
        result["export"] = export_glb(export_path, assets)
    if render_dir:
        result["renders"] = render_showcase(render_dir, assets)
    if blend_path:
        Path(blend_path).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(blend_path).resolve()))
        result["blend_path"] = str(Path(blend_path).resolve())
    return result


if __name__ == "__main__":
    summary = main()
    print("SANGAM_KIT_SUMMARY:", summary)
