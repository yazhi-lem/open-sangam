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

import json
import math
import os
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---- Numbers shared with mandapamPlan.js: (asset, true height, half-width) --
BAY_PILLARS = (
    ("SangamPillar", 10.0, 0.85),
    ("StrongPeakPillar", 18.0, 1.0),
)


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
    uv_of: dict | None = None,
) -> bpy.types.Object:
    """Convert bmesh to a clean, UV-mapped, edge-split shaded Blender object.
    `uv_of` maps verts to authored UVs; without it, UVs are box-projected."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Box-project UVs deterministically so procedural PBR textures tile cleanly.
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        if uv_of is not None:
            for loop in face.loops:
                loop[uv_layer].uv = uv_of[loop.vert]
            continue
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


# ---- 1. Bay modules --------------------------------------------------------
#
# The hall is one 10 m bay repeated, so its stone is authored as bay modules: a
# pillar per tier at its true height, the bud that hangs in the doorway, the arch
# between two pillars, the open lattice ceiling of one grid square, one parapet
# panel, and one eave arch.


def bridge(bm, a, b, closed: bool = False) -> None:
    """Quads between two equal rows of verts."""
    n = len(a)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def add_bar(bm, p, q, width: float, z0: float, z1: float) -> None:
    """Flat stone bar from p to q in plan. Open-ended: the ends are always buried."""
    d = Vector((q[0] - p[0], q[1] - p[1]))
    d.normalize()
    nx, ny = -d.y * width / 2, d.x * width / 2
    ends = [
        [bm.verts.new((e[0] + sx * nx, e[1] + sx * ny, z)) for sx, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))]
        for e in (p, q)
    ]
    bridge(bm, ends[0], ends[1], closed=True)


def add_panel_block(bm, half: float, z0: float, z1: float, motif: str) -> None:
    """A square shaft block, chamfered top and bottom. Each face is a double-stepped
    sunk panel holding a carved motif: an eight-petal `lotus` or a cut `gem`."""
    c = half * 0.14
    rings = []
    for h, z in ((half - c, z0), (half, z0 + c), (half, z1 - c), (half - c, z1)):
        rings.append([bm.verts.new((x * h, y * h, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    bridge(bm, rings[0], rings[1], closed=True)
    bridge(bm, rings[2], rings[3], closed=True)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[3])
    zl, zh, zm = z0 + c, z1 - c, (z0 + z1) / 2
    m, sink = half * 0.15, half * 0.07
    for q in range(4):
        rot = Matrix.Rotation(q * math.pi / 2, 4, "Z")

        def v(x, depth, z, rot=rot):
            return bm.verts.new(rot @ Vector((x, -half + depth, z)))

        def loop(inset, depth):
            return [v(-half + inset, depth, zl + inset), v(half - inset, depth, zl + inset),
                    v(half - inset, depth, zh - inset), v(-half + inset, depth, zh - inset)]

        steps = [loop(0, 0), loop(m, 0), loop(m, sink), loop(m * 1.7, sink), loop(m * 1.7, sink * 2.2)]
        for a, b in zip(steps, steps[1:]):
            bridge(bm, a, b, closed=True)
        bm.faces.new(steps[-1])
        floor = sink * 2.2
        wide, tall = half - m * 1.7, (zh - zl) / 2 - m * 1.7
        r = min(wide, tall) * 0.94
        if motif == "lotus":
            for i in range(8):
                a = i * math.pi / 4
                ca, sa = math.cos(a), math.sin(a)

                def p(along, side, depth, ca=ca, sa=sa):
                    return v(ca * along - sa * side, depth, zm + sa * along + ca * side)

                root, tip = p(r * 0.2, 0, floor), p(r, 0, floor)
                left, right = p(r * 0.62, -r * 0.23, floor), p(r * 0.62, r * 0.23, floor)
                ridge = p(r * 0.6, 0, floor - half * 0.12)
                for x, y in ((root, left), (left, tip), (tip, right), (right, root)):
                    bm.faces.new((x, y, ridge))
            hub = [v(r * 0.26 * math.cos(i * math.pi / 4), floor - half * 0.05, zm + r * 0.26 * math.sin(i * math.pi / 4))
                   for i in range(8)]
            peak = v(0, floor - half * 0.17, zm)
            for i in range(8):
                bm.faces.new((hub[i], hub[(i + 1) % 8], peak))
            # Corner leaves, when the panel is tall enough to leave room
            if tall > wide * 1.12:
                for sz in (-1, 1):
                    y0, y1 = zm + sz * r * 1.02, zm + sz * tall * 0.98
                    e = [v(-wide * 0.8, floor, y1), v(0, floor, y0), v(wide * 0.8, floor, y1)]
                    k = v(0, floor - half * 0.09, (y0 + y1 * 2) / 3)
                    for i in range(3):
                        bm.faces.new((e[i], e[(i + 1) % 3], k))
        else:
            lx, lz = wide * 0.92, tall * 0.92
            prev = [v(-lx, floor, zm), v(0, floor, zm - lz), v(lx, floor, zm), v(0, floor, zm + lz)]
            for k, d in ((0.8, floor - half * 0.08), (0.56, floor - half * 0.08), (0.5, floor - half * 0.03)):
                nxt = [v(-lx * k, d, zm), v(0, d, zm - lz * k), v(lx * k, d, zm), v(0, d, zm + lz * k)]
                bridge(bm, prev, nxt, closed=True)
                prev = nxt
            tip = v(0, floor - half * 0.17, zm)
            for i in range(4):
                bm.faces.new((prev[i], prev[(i + 1) % 4], tip))


def add_petal_band(bm, radius: float, z0: float, z1: float, count: int, flare: float) -> None:
    """A ring of overlapping carved petals round the shaft. `flare` > 0 opens them
    upwards, < 0 turns them down over the base."""
    up = flare > 0
    foot, tip = (z0, z1) if up else (z1, z0)
    spread = abs(flare)
    for i in range(count):
        a = (i + 0.5) / count * math.tau
        w = math.pi / count

        def p(ang, rad, z, a=a):
            return bm.verts.new((math.cos(a + ang) * rad, math.sin(a + ang) * rad, z))

        mid = foot + (tip - foot) * 0.6
        fl, fr = p(-w, radius, foot), p(w, radius, foot)
        ml, mr = p(-w, radius + spread * 0.62, mid), p(w, radius + spread * 0.62, mid)
        fc, mc = p(0, radius + spread * 0.16, foot), p(0, radius + spread * 0.98, mid)
        end = p(0, radius + spread * 1.06, tip)
        for f in ((fl, fc, mc, ml), (fc, fr, mr, mc), (ml, mc, end), (mc, mr, end)):
            bm.faces.new(f if up else tuple(reversed(f)))


def add_capital(bm, half: float, z1: float, height: float) -> None:
    """Pot, ribbed cushion, petals, square plate, and four curled bracket arms
    with a bud under each, carrying the beams on both grid axes."""
    r2 = math.sqrt(2)
    add_lathe(
        bm,
        [
            (half * 0.86, z1), (half * 0.86, z1 + 0.1), (half * 1.04, z1 + 0.16), (half * 1.04, z1 + 0.24),
            (half * 0.8, z1 + 0.32), (half * 1.06, z1 + 0.5), (half * 1.2, z1 + 0.7), (half * 1.1, z1 + 0.9),
            (half * 0.78, z1 + 1.02), (half * 0.78, z1 + 1.12),
        ],
        segments=32, scallop_lobes=16, scallop_amp=0.045, scallop_z_range=(z1 + 0.45, z1 + 0.95),
        cap_bottom=False, cap_top=False,
    )
    add_petal_band(bm, half * 0.8, z1 + 1.06, z1 + 1.5, 16, half * 0.52)
    add_prism_loft(
        bm,
        [(half * 1.16 * r2, half * 1.16 * r2, z1 + 1.36), (half * 1.46 * r2, half * 1.46 * r2, z1 + 1.52),
         (half * 1.46 * r2, half * 1.46 * r2, z1 + 1.66), (half * 1.36 * r2, half * 1.36 * r2, z1 + 1.72)],
        sides=4,
    )
    core = half * 0.92
    top = height
    foot = z1 + 1.7
    add_box(bm, (core * 2, core * 2, top - foot), (0, 0, (top + foot) / 2))
    reach = half + 1.35
    drop = top - foot
    # Underside sweeps out, then rolls into a volute at the tip
    curve = [(core, foot + 0.04), (core + 0.3, foot + 0.1), (core + 0.62, foot + drop * 0.32)]
    hub_x, hub_z, vr = reach - 0.26, top - 0.42, 0.26
    curve += [(hub_x + vr * math.cos(t), hub_z + vr * math.sin(t)) for t in
              (math.radians(d) for d in (215, 255, 300, 345, 30, 75))]
    curve += [(reach - 0.04, top - 0.14), (reach - 0.04, top), (core, top)]
    wide = core * 0.62
    for q in range(4):
        rot = Matrix.Rotation(q * math.pi / 2, 4, "Z")
        front = [bm.verts.new(rot @ Vector((x, -wide, z))) for x, z in curve]
        back = [bm.verts.new(rot @ Vector((x, wide, z))) for x, z in curve]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        bridge(bm, front, back, closed=True)
        # The eye of the volute, proud on both cheeks
        for side in (-1, 1):
            eye = [bm.verts.new(rot @ Vector((hub_x + 0.13 * math.cos(i * math.pi / 3), side * wide, hub_z + 0.13 * math.sin(i * math.pi / 3)))) for i in range(6)]
            peak = bm.verts.new(rot @ Vector((hub_x, side * (wide + 0.1), hub_z)))
            for i in range(6):
                bm.faces.new((eye[i], eye[(i + 1) % 6], peak))
        bud = [(0.05, 0.02), (0.13, -0.06), (0.16, -0.16), (0.09, -0.28), (0.0, -0.38)]
        rows = [[bm.verts.new(rot @ Vector((hub_x + r * math.cos(k * math.pi / 3), r * math.sin(k * math.pi / 3), hub_z - vr + dz)))
                 for k in range(6)] for r, dz in bud[:-1]]
        for a, b in zip(rows, rows[1:]):
            bridge(bm, a, b, closed=True)
        end = bm.verts.new(rot @ Vector((hub_x, 0, hub_z - vr + bud[-1][1])))
        for k in range(6):
            bm.faces.new((rows[-1][k], rows[-1][(k + 1) % 6], end))


def build_bay_pillar(col, mat, name: str, height: float, half: float) -> bpy.types.Object:
    """One carved pillar (REF-01, REF-12): stepped footing, turned-down lotus, then
    square carved blocks with fluted and eight-sided drums between, and a bracketed
    lotus capital. A taller pillar gets more drums, never stretched ones."""
    bm = bmesh.new()
    r2 = math.sqrt(2)
    base = [(1.62, 0.0), (1.62, 0.28), (1.5, 0.34), (1.5, 0.5), (1.3, 0.58), (1.3, 0.66)]
    add_prism_loft(bm, [(k * half * r2, k * half * r2, z) for k, z in base], sides=4)
    add_petal_band(bm, half * 1.06, 0.64, 1.02, 16, -half * 0.42)
    add_lathe(bm, [(half * 1.08, 1.0), (half * 1.14, 1.07), (half * 1.08, 1.14), (half * 0.9, 1.2)],
              segments=16, cap_bottom=False)

    z0, z1 = 1.16, height - 2.75
    cells = max(2, round((z1 - z0) / 2.9))
    cell = (z1 - z0) / cells
    for i in range(cells):
        z = z0 + i * cell
        split = z + cell * 0.58
        add_panel_block(bm, half, z, split, "lotus" if i % 2 == 0 else "gem")
        end = z + cell
        mid = (split + end) / 2
        # Collar, drum, beaded ring, drum, collar
        for lo, hi in ((split, split + 0.14), (end - 0.14, end)):
            add_prism_loft(bm, [(half * 1.0, half * 1.0, lo), (half * 1.03, half * 1.03, (lo + hi) / 2), (half * 1.0, half * 1.0, hi)],
                           sides=8, angle_offset=math.pi / 8)
        if i % 2 == 0:
            add_lathe(bm, [(half * 0.9, split + 0.12), (half * 0.9, end - 0.12)], segments=32,
                      scallop_lobes=16, scallop_amp=0.05, cap_bottom=False, cap_top=False)
        else:
            add_prism_loft(bm, [(half * 0.94, half * 0.94, split + 0.12), (half * 0.94, half * 0.94, end - 0.12)],
                           sides=8, angle_offset=math.pi / 8, cap_bottom=False, cap_top=False)
        add_lathe(bm, [(half * 0.88, mid - 0.13), (half * 1.05, mid - 0.06), (half * 1.05, mid + 0.06), (half * 0.88, mid + 0.13)],
                  segments=32, scallop_lobes=16, scallop_amp=0.04, scallop_z_range=(mid - 0.07, mid + 0.07),
                  cap_bottom=False, cap_top=False)
    add_capital(bm, half, z1, height)
    return finalize_bmesh(bm, name, col, mat, smooth_angle_deg=34.0, box_uv_scale=0.4)


def build_hanging_lotus(col, mat) -> bpy.types.Object:
    """Hangs from the beam where the doorway leaves a pillar out: the pillar's own
    capital, ending in a lotus bud. 4.4 m tall, its top at 4.4."""
    bm = bmesh.new()
    half = 0.92
    add_capital(bm, half, 1.65, 4.4)
    add_petal_band(bm, half * 0.72, 0.95, 1.66, 16, half * 0.26)
    add_lathe(bm, [(0.0, 0.0), (0.07, 0.1), (0.1, 0.22), (0.28, 0.4), (0.46, 0.64), (0.58, 0.9), (0.62, 1.1), (0.6, 1.66)],
              segments=32, scallop_lobes=8, scallop_amp=0.07, scallop_z_range=(0.3, 1.0), cap_top=False)
    return finalize_bmesh(bm, "HangingLotus", col, mat, smooth_angle_deg=34.0, box_uv_scale=0.4)


def build_torana_arch(col, mat) -> bpy.types.Object:
    """The cusped arch between two pillars (REF-04, REF-05): four scallops up each
    side to a pointed crest, a raised rib, a boss on every cusp and a hanging bud.
    Spans one 10 m bay along X; crest at 4.0 m."""
    bm = bmesh.new()
    cusps = [(-4.3, 0.0), (-3.72, 1.24), (-2.72, 2.14), (-1.42, 2.72), (0.0, 3.16)]
    inner, outer = [], []
    sub = 6
    for (x0, z0), (x1, z1) in zip(cusps, cusps[1:]):
        dx, dz = x1 - x0, z1 - z0
        chord = math.hypot(dx, dz)
        nx, nz = -dz / chord, dx / chord
        for i in range(sub):
            t = i / sub
            bow = math.sin(math.pi * t)
            px, pz = x0 + dx * t, z0 + dz * t
            inner.append((px + nx * bow * 0.27 * chord, pz + nz * bow * 0.27 * chord))
            grow = 0.52 + 0.18 * bow
            outer.append((px + nx * (bow * 0.27 * chord + grow), pz + nz * (bow * 0.27 * chord + grow)))
    inner.append(cusps[-1])
    outer.append((0.0, 4.0))
    outer = [(min(x, 0.0), min(z, 4.0)) for x, z in outer]
    inner += [(-x, z) for x, z in reversed(inner[:-1])]
    outer += [(-x, z) for x, z in reversed(outer[:-1])]
    rows = []
    for depth, blend in ((-0.24, 0.0), (-0.24, 0.24), (-0.36, 0.34), (-0.36, 0.66), (-0.24, 0.76), (-0.24, 1.0),
                         (0.24, 1.0), (0.24, 0.76), (0.36, 0.66), (0.36, 0.34), (0.24, 0.24), (0.24, 0.0)):
        rows.append([
            bm.verts.new((ix + (ox - ix) * blend, depth, iz + (oz - iz) * blend))
            for (ix, iz), (ox, oz) in zip(inner, outer)
        ])
    for a, b in zip(rows, rows[1:] + rows[:1]):
        bridge(bm, a, b)
    points = [(x, z) for x, z in cusps[1:-1]] + [(-x, z) for x, z in cusps[1:-1]]
    for x, z in points:
        for side in (-1, 1):
            ring = [bm.verts.new((x + 0.24 * math.cos(i * math.pi / 4), side * 0.25, z + 0.12 + 0.24 * math.sin(i * math.pi / 4)))
                    for i in range(8)]
            peak = bm.verts.new((x, side * 0.46, z + 0.12))
            for i in range(8):
                bm.faces.new((ring[i], ring[(i + 1) % 8], peak))
    add_lathe(bm, [(0.0, 2.4), (0.12, 2.56), (0.26, 2.76), (0.28, 2.92), (0.15, 3.1), (0.15, 3.3)], segments=16,
              scallop_lobes=8, scallop_amp=0.08, cap_top=False)
    return finalize_bmesh(bm, "ToranaArch", col, mat, smooth_angle_deg=40.0, box_uv_scale=0.4)


def build_jali_coffer(col, mat) -> bpy.types.Object:
    """Open stone ceiling for one 10 m grid square: an eight-pointed star of two
    crossed squares, tied to the beams, round a sixteen-spoke lotus wheel."""
    bm = bmesh.new()
    edge, s = 4.5, 2.62
    tip = s * math.sqrt(2)
    square = [(-s, -s), (s, -s), (s, s), (-s, s)]
    diamond = [(0, -tip), (tip, 0), (0, tip), (-tip, 0)]
    for i in range(4):
        add_bar(bm, square[i], square[(i + 1) % 4], 0.36, 0.0, 0.42)
        add_bar(bm, diamond[i], diamond[(i + 1) % 4], 0.36, 0.02, 0.44)
        add_bar(bm, square[i], (square[i][0] / s * edge, square[i][1] / s * edge), 0.3, 0.03, 0.38)
        add_bar(bm, diamond[i], (diamond[i][0] / tip * edge, diamond[i][1] / tip * edge), 0.3, 0.03, 0.38)
    frame = [(-edge, -edge), (edge, -edge), (edge, edge), (-edge, edge)]
    for i in range(4):
        add_bar(bm, frame[i], frame[(i + 1) % 4], 0.5, 0.0, 0.5)

    def circle(r, n, turn=0.0):
        return [(r * math.cos((i + turn) / n * math.tau), r * math.sin((i + turn) / n * math.tau)) for i in range(n)]

    hub, rim = circle(0.62, 8), circle(1.72, 16)
    for i in range(8):
        add_bar(bm, hub[i], hub[(i + 1) % 8], 0.24, 0.05, 0.4)
        # Each petal of the wheel: two bars meeting at a point on the rim
        point = rim[(2 * i + 1) % 16]
        add_bar(bm, hub[i], point, 0.16, 0.06, 0.34)
        add_bar(bm, hub[(i + 1) % 8], point, 0.16, 0.06, 0.34)
        a = (i + 0.5) / 8 * math.tau
        reach = s / math.cos(math.pi / 8)
        add_bar(bm, point, (reach * math.cos(a), reach * math.sin(a)), 0.2, 0.05, 0.36)
    for i in range(16):
        add_bar(bm, rim[i], rim[(i + 1) % 16], 0.22, 0.05, 0.4)
    return finalize_bmesh(bm, "JaliCoffer", col, mat, smooth_angle_deg=20.0, box_uv_scale=0.4)


def build_jali_rail(col, mat) -> bpy.types.Object:
    """One parapet panel, unit wide (X) and unit tall: rail, sill, end post, and a
    lozenge crossed by its diagonals with a boss at the centre."""
    bm = bmesh.new()

    def bar(p, q, width, depth):
        d = Vector((q[0] - p[0], q[1] - p[1]))
        d.normalize()
        nx, nz = -d.y * width / 2, d.x * width / 2
        ends = [
            [bm.verts.new((e[0] + k * nx, y, e[1] + k * nz))
             for k, y in ((-1, -depth / 2), (1, -depth / 2), (1, depth / 2), (-1, depth / 2))]
            for e in (p, q)
        ]
        bridge(bm, ends[0], ends[1], closed=True)

    bar((-0.5, 0.08), (0.5, 0.08), 0.16, 0.42)
    bar((-0.5, 0.9), (0.5, 0.9), 0.2, 0.46)
    bar((-0.5, 0.1), (-0.5, 0.9), 0.11, 0.34)
    mid = 0.48
    gem = [(-0.45, mid), (0.0, 0.14), (0.45, mid), (0.0, 0.82)]
    for i in range(4):
        bar(gem[i], gem[(i + 1) % 4], 0.075, 0.26)
    bar((-0.47, 0.14), (0.47, 0.82), 0.055, 0.18)
    bar((-0.47, 0.82), (0.47, 0.14), 0.055, 0.18)
    for side in (-1, 1):
        ring = [bm.verts.new((0.12 * math.cos(i * math.pi / 4), side * 0.13, mid + 0.17 * math.sin(i * math.pi / 4)))
                for i in range(8)]
        peak = bm.verts.new((0, side * 0.24, mid))
        for i in range(8):
            bm.faces.new((ring[i], ring[(i + 1) % 8], peak))
    return finalize_bmesh(bm, "JaliRail", col, mat, smooth_angle_deg=20.0, box_uv_scale=0.5)


def build_kudu_arch(col, mat) -> bpy.types.Object:
    """The horseshoe arch that repeats along the eave: unit wide, opening towards -Y."""
    bm = bmesh.new()
    n = 12
    rows = [[], [], [], []]
    for i in range(n + 1):
        a = math.radians(-62 + (304 * i) / n)
        point = 1.0 + 0.42 * max(0.0, math.sin(a)) ** 14
        x, z = math.cos(a), math.sin(a)
        for row, radius, y in zip(rows, (0.27, 0.3, 0.46, 0.46), (0.0, -0.2, -0.2, 0.25)):
            k = radius * (point if radius > 0.4 else 1.0)
            rows_z = 0.44 + z * k
            row.append(bm.verts.new((x * k, y, rows_z)))
    for a, b in zip(rows, rows[1:]):
        bridge(bm, a, b)
    bm.faces.new(rows[0])
    return finalize_bmesh(bm, "KuduArch", col, mat, smooth_angle_deg=40.0, box_uv_scale=0.5)


# ---- 1d. AvaiMonolith (3D Megalithic Tamil Anthropomorphic Monolith) -------


def build_avai_monolith(col: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    """Monumental 3D Ancient Tamil Megalithic Anthropomorphic Standing Stone (Mottur /
    Udaiyarnatham ~1000 BCE, unit height 1.0 m) — the historical origin of the AVAI emblem:
    rounded weathered stone head, broad sweeping wing-like outstretched arms with arched
    concave undersides, slender waist, wide flared monolithic base, hand-hewn granite thickness."""
    bm = bmesh.new()

    # Half-silhouette measured off the REF-10 photograph (height = 1.0): deep square
    # wings that lift slightly at the tips, a slender waist, and a wide flared foot.
    right = [
        (0.0, 0.0), (0.29, 0.0), (0.262, 0.09), (0.205, 0.22), (0.152, 0.34), (0.138, 0.43),
        (0.19, 0.475), (0.29, 0.478), (0.365, 0.495), (0.39, 0.6), (0.385, 0.73), (0.368, 0.825),
        (0.27, 0.8), (0.16, 0.772), (0.09, 0.79), (0.1, 0.85), (0.122, 0.905), (0.1, 0.965), (0.045, 0.995),
        (0.0, 1.0),
    ]
    half = []
    for i in range(len(right) - 1):
        p0, p1, p2, p3 = right[max(i - 1, 0)], right[i], right[i + 1], right[min(i + 2, len(right) - 1)]
        half.append(p1)
        if i > 1:  # soften everything above the foot; stone this old has no corners
            half.append(tuple((9 * (p1[k] + p2[k]) - p0[k] - p3[k]) / 16 for k in (0, 1)))
    half = [pt for pt in half if pt[0] > 0.0]
    outline = half + [(0.0, 1.0)] + [(-x * 1.02, z - 0.012 * x) for x, z in reversed(half)]
    outline = [(x, max(0.0, z)) for x, z in outline]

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
    """One lotus petal, unit wide (X) and unit tall (Z): narrow at the foot, full
    past the middle, drawn to a fine point that curls inwards. Nine ribs run foot
    to tip and the margin ripples. UVs run straight up the petal (u across,
    v foot to tip), so the scene's painted veins converge on the point."""
    bm = bmesh.new()
    rows, cols = 15, 12
    along = [(r / rows) ** 0.92 for r in range(rows + 1)]
    grids, params = [], {}
    for skin in (0.0, 1.0):  # hollow side, then back
        grid = []
        for v in along:
            # Width: foot 0.54, widest at 0.56, then an ogee into the point
            if v < 0.56:
                half = 0.27 + 0.23 * math.sin(v / 0.56 * math.pi / 2)
            else:
                t = (v - 0.56) / 0.44
                half = 0.5 * (1.0 - t ** 2.1) ** 0.92 * (1.0 - 0.18 * math.sin(math.pi * t))
            row = []
            for c in range(cols + 1):
                u = 2.0 * c / cols - 1.0
                spread = half / 0.5
                cup = 0.23 * u * u * spread
                bend = 0.2 * v * v - 0.13 * math.sin(math.pi * v)
                curl = -0.1 * max(0.0, (v - 0.8) / 0.2) ** 2
                rib = 0.008 * (1 if c % 2 == 0 else -1) * spread * (1.0 - v * 0.5)
                keel = -0.022 * max(0.0, 1.0 - abs(u) * 3.2) * math.sin(math.pi * min(1.0, v * 1.05))
                ripple = 0.018 * abs(u) ** 3 * math.sin(v * 15.0 + (1.3 if u > 0 else 0.0)) * spread
                thick = 0.034 * (1.0 - 0.7 * v) * (1.0 - 0.75 * u * u) + 0.004
                y = -(cup - bend - curl) + rib + keel + ripple - skin * thick
                vert = bm.verts.new((u * max(half, 0.004), y, v))
                params[vert] = (c / cols, v)
                row.append(vert)
            grid.append(row)
        grids.append(grid)
    front, back = grids
    for r in range(rows):
        for c in range(cols):
            bm.faces.new((front[r][c], front[r][c + 1], front[r + 1][c + 1], front[r + 1][c]))
            bm.faces.new((back[r][c + 1], back[r][c], back[r + 1][c], back[r + 1][c + 1]))
        bm.faces.new((front[r][0], front[r + 1][0], back[r + 1][0], back[r][0]))
        bm.faces.new((back[r][cols], back[r + 1][cols], front[r + 1][cols], front[r][cols]))
    return finalize_bmesh(bm, "LotusCrownPetal", col, mat, smooth_angle_deg=60.0, ground_z=True, uv_of=params)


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
    top_z = 2.4  # authored rise; the scene scales it to the plinth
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
        **{name: build_bay_pillar(col, mat_granite, name, h, w) for name, h, w in BAY_PILLARS},
        "HangingLotus": build_hanging_lotus(col, mat_granite),
        "ToranaArch": build_torana_arch(col, mat_granite),
        "JaliCoffer": build_jali_coffer(col, mat_granite),
        "JaliRail": build_jali_rail(col, mat_granite),
        "KuduArch": build_kudu_arch(col, mat_plaster),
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


def pack_normals(path: Path) -> None:
    """Rewrite the GLB with normals as signed bytes (KHR_mesh_quantization, which
    three.js reads natively). A quarter lighter, with no visible change."""
    raw = path.read_bytes()
    json_len = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + json_len])
    blob = raw[20 + json_len + 8 :]
    normals = {
        doc["accessors"][prim["attributes"]["NORMAL"]]["bufferView"]: prim["attributes"]["NORMAL"]
        for mesh in doc["meshes"]
        for prim in mesh["primitives"]
    }
    out = bytearray()
    for i, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        data = blob[start : start + view["byteLength"]]
        if i in normals:
            values = struct.unpack(f"<{len(data) // 4}f", data)
            packed = [max(-127, min(127, round(v * 127))) for v in values]
            data = b"".join(struct.pack("<3bx", *packed[k : k + 3]) for k in range(0, len(packed), 3))
            view["byteStride"] = 4
            doc["accessors"][normals[i]].update(componentType=5120, normalized=True)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(data)
        out += data + b"\0" * (-len(data) % 4)
    doc["buffers"][0]["byteLength"] = len(out)
    for key in ("extensionsUsed", "extensionsRequired"):
        doc[key] = sorted({*doc.get(key, []), "KHR_mesh_quantization"})
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out))
        + struct.pack("<I4s", len(text), b"JSON") + text
        + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)
    )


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

    pack_normals(out_path)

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
        "SangamPillar": (-6.0, 0.0, 0.0, 0.7),
        "HangingLotus": (-7.8, 2.0, 0.0, 0.6),
        "StrongPeakPillar": (-9.9, 4.0, 0.0, 0.4),
        "ToranaArch": (8.6, -4.0, 0.0, 0.5),
        "JaliRail": (0.9, -4.5, 0.0, 1.2),
        "KuduArch": (2.6, -4.5, 0.0, 1.0),
        "JaliCoffer": (-3.6, -4.4, 0.0, 0.4),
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
    # Shot 1: the bay modules together, one real 10 m bay with its arch, and the pieces beside it
    parked = {name: obj.location.copy() for name, obj in assets.items()}
    for obj in assets.values():
        obj.location = (0.0, 500.0, 0.0)
    scales = {name: obj.scale.copy() for name, obj in assets.items()}
    twin = assets["SangamPillar"].copy()
    scene.collection.objects.link(twin)
    stage = {
        "SangamPillar": ((-10.5, 0, 0), 1.0), "ToranaArch": ((-5.5, 0, 6.0), 1.0),
        "HangingLotus": ((4.6, 0, 4.6), 1.0), "StrongPeakPillar": ((9.6, 4, 0), 1.0),
        "JaliRail": ((-7.4, -3.5, 0), 2.2), "KuduArch": ((-4.4, -3.5, 0), 1.8), "JaliCoffer": ((-1.6, 2, 2.9), 0.58),
        "LotusCrownPetal": ((4.6, -5.5, 0), 5.0), "AvaiMonolith": ((14.6, -1.0, 0), 6.4),
    }
    for name, (loc, sc) in stage.items():
        assets[name].location = loc
        assets[name].scale = (sc, sc, sc)
    assets["JaliCoffer"].rotation_euler = (math.radians(78), 0, 0)
    twin.location, twin.scale = (-0.5, 0, 0), (1, 1, 1)
    aim((1.6, -34.0, 9.0), (1.6, 0.0, 7.6), lens=36.0)
    p1 = str(out / "kit_hero_craft.png")
    scene.render.filepath = p1
    bpy.ops.render.render(write_still=True)
    renders.append(p1)
    bpy.data.objects.remove(twin, do_unlink=True)
    assets["JaliCoffer"].rotation_euler = (0, 0, 0)
    for name, obj in assets.items():
        obj.location, obj.scale = parked[name], scales[name]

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
