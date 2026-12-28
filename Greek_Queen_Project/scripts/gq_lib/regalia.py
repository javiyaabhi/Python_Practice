"""Regalia: gold diadem with sapphire + emeralds, belt gem and sceptre."""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from . import anatomy_head as ah
from . import geo

# diadem geometry, derived from the head ellipsoid so it actually fits
BAND_Z = 1.696
BAND_HEIGHT = 0.021
BAND_OFFSET = 0.0125     # clears the scalp cap and the hair strands


def _head_radii_at(z_world: float, offset: float) -> tuple[float, float]:
    z_local = (z_world - ah.HEAD_CENTER.z) / ah.HEAD_RADII.z
    z_local = max(-0.999, min(0.999, z_local))
    s = math.sqrt(max(0.0, 1.0 - z_local * z_local))
    return ah.HEAD_RADII.x * s + offset, ah.HEAD_RADII.y * s + offset


def _gem(name, coll, mat, radius: float, location: Vector, facing: Vector,
         table_ratio: float = 0.56) -> bpy.types.Object:
    """A faceted gemstone oriented so its table faces `facing`."""
    verts, faces = geo.gem_cut(radius=radius, table_ratio=table_ratio)
    obj = geo.new_object(name, verts, faces, coll, smooth=False, material=mat)
    quat = Vector((0, 0, 1)).rotation_difference(facing.normalized())
    M = Matrix.Translation(location) @ quat.to_matrix().to_4x4()
    obj.matrix_world = M @ obj.matrix_world
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.select_set(False)
    geo.shade_auto_smooth(obj, math.radians(20))
    return obj


def build_diadem(coll, gold, sapphire, emerald) -> dict[str, bpy.types.Object]:
    """Band + central plaque + prong settings, sized to the skull."""
    out: dict[str, bpy.types.Object] = {}
    segs = 128
    rings = []
    for (dz, off, flare) in (
        (-BAND_HEIGHT / 2, 0.0, 1.0),
        (-BAND_HEIGHT / 2 + 0.006, 0.0015, 1.005),
        (BAND_HEIGHT / 2 - 0.006, 0.0035, 1.02),
        (BAND_HEIGHT / 2, 0.0025, 1.03),
    ):
        rx, ry = _head_radii_at(BAND_Z + dz, BAND_OFFSET + off)
        ring = []
        for k in range(segs):
            th = geo.TAU * k / segs
            x, y = geo.superellipse(th, rx * flare, ry * flare, 2.1)
            ring.append(Vector((x, y, BAND_Z + dz)))
        rings.append(ring)
    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    band = geo.new_object("Crown_Band", verts, faces, coll, material=gold)
    geo.add_solidify(band, 0.004, offset=-1.0)
    geo.add_bevel(band, 0.0012, segments=2)
    geo.recalc_normals(band)
    out["band"] = band

    # ---- central plaque: rounded arch standing above the forehead -------
    plaque_z0 = BAND_Z + BAND_HEIGHT / 2 - 0.004
    prings = []
    steps = 10
    for i in range(steps):
        t = i / (steps - 1)
        # arch profile: width narrows toward the top, plate leans back onto the skull
        w = 0.026 * (1.0 - 0.74 * t ** 2.2) + 0.0018
        zz = plaque_z0 + 0.040 * t
        rx, ry = _head_radii_at(min(zz, 1.712), 0.010 + 0.006 * t)
        pr = []
        for k in range(48):
            th = geo.TAU * k / 48
            ang = th
            # a lens section: thin in depth, wide in width
            x = math.cos(ang) * w
            y = -ry * 0.92 + math.sin(ang) * 0.0045
            pr.append(Vector((x, y - 0.002, zz)))
        prings.append(pr)
    pv, pf = geo.loft(prings, cap_start=False, cap_end=True)
    plaque = geo.new_object("Crown_Plaque", pv, pf, coll, material=gold)
    geo.add_bevel(plaque, 0.0010, segments=2)
    out["plaque"] = plaque

    # ---- stones --------------------------------------------------------
    rx_front, ry_front = _head_radii_at(BAND_Z, BAND_OFFSET)
    sapphire_y = -(ry_front * 0.94) - 0.004
    out["sapphire"] = _gem(
        "Crown_Sapphire", coll, sapphire, 0.0155,
        Vector((0.0, sapphire_y - 0.006, plaque_z0 + 0.018)),
        Vector((0.0, -1.0, 0.10)),
    )
    # prong setting ring for the sapphire
    prongs = []
    for k in range(12):
        a = geo.TAU * k / 12
        c = Vector((0.0, sapphire_y - 0.004, plaque_z0 + 0.018))
        local = Vector((math.cos(a) * 0.017, 0.0, math.sin(a) * 0.017))
        v, f = geo.tube(
            [c + local + Vector((0, 0.006, 0)),
             c + local * 0.98 + Vector((0, -0.004, 0)),
             c + local * 0.92 + Vector((0, -0.010, 0))],
            [0.0022, 0.0020, 0.0014], n=8,
        )
        off = len(prongs)
        prongs.extend([[p[0], p[1], p[2]] for p in v])
        if k == 0:
            prong_faces = [[i + off for i in face] for face in f]
        else:
            prong_faces.extend([[i + off for i in face] for face in f])
    prong_obj = geo.new_object("Crown_Prongs", prongs, prong_faces, coll, material=gold)
    out["prongs"] = prong_obj

    # ---- two flanking emeralds ----------------------------------------
    for i, s in enumerate((-1.0, 1.0)):
        ang = math.radians(30.0) * s
        x, y = geo.superellipse(math.pi * 1.5 + ang, rx_front, ry_front, 2.1)
        pos = Vector((x, y, BAND_Z + 0.004))
        facing = Vector((math.copysign(0.45, s), -1.0, 0.0))
        out[f"emerald_{i}"] = _gem(
            f"Crown_Emerald_{'L' if s > 0 else 'R'}", coll, emerald, 0.0092,
            pos + Vector((0, -0.004, 0)) * 0.0, facing,
        )

    # ---- bead row along the band --------------------------------------
    beads: list[list[float]] = []
    bead_faces: list[list[int]] = []
    for k in range(56):
        th = geo.TAU * k / 56
        if abs(math.sin(th) + 1.0) < 0.18:      # leave room for the plaque
            continue
        rx, ry = _head_radii_at(BAND_Z + BAND_HEIGHT / 2 - 0.001, BAND_OFFSET + 0.004)
        x, y = geo.superellipse(th, rx, ry, 2.1)
        v, f = geo.sphere_grid(10, 8, radius=0.0022)
        off = len(beads)
        beads.extend([[p[0] + x, p[1] + y, p[2] + BAND_Z + BAND_HEIGHT / 2 - 0.001] for p in v])
        bead_faces.extend([[i + off for i in face] for face in f])
    bead_obj = geo.new_object("Crown_Beads", beads, bead_faces, coll, material=gold)
    geo.shade_auto_smooth(bead_obj, math.radians(60))
    out["beads"] = bead_obj
    return out


def build_belt_gem(coll, gold, sapphire) -> dict[str, bpy.types.Object]:
    """Blue stone at the centre front of the belt with a gold setting."""
    # seat the stone on the belt's outer surface instead of guessing a depth
    from .garments import _body_section

    hw, hd, yc = _body_section(1.052)
    centre = Vector((0.0, yc - (hd + 0.078), 1.048))
    gem = _gem("Belt_Sapphire", coll, sapphire, 0.0145, centre, Vector((0, -1, 0)))
    ring_pts = []
    for k in range(40):
        a = geo.TAU * k / 40
        ring_pts.append(Vector((math.cos(a) * 0.0175, 0.004, math.sin(a) * 0.0175)))
    ring_path = geo.catmull_rom(ring_pts + [ring_pts[0], ring_pts[1]], samples_per_span=3)
    v, f = geo.tube(ring_path, [0.0032] * len(ring_path), n=10)
    setting = geo.new_object(
        "Belt_Gem_Setting",
        [[p.x, p.y + centre.y + 0.004, p.z + centre.z] for p in [Vector(c) for c in v]],
        f, coll, material=gold,
    )
    geo.add_subsurf(setting, 1)
    return {"belt_gem": gem, "belt_setting": setting}


def build_sceptre(coll, metal, gem, axis_x: float = -0.213, axis_y: float = 0.030) -> dict[str, bpy.types.Object]:
    """Long golden sceptre: tapered shaft, collars, cup and sapphire orb.

    The axis is passed in by the character builder so the shaft lands exactly
    inside the curled right hand rather than at a guessed coordinate.
    """
    out: dict[str, bpy.types.Object] = {}

    shaft_zs = [0.045, 0.12, 0.28, 0.46, 0.64, 0.82, 1.00, 1.14, 1.22, 1.255]
    radii = [0.0105, 0.0118, 0.0122, 0.0124, 0.0126, 0.0128, 0.0130, 0.0126, 0.0118, 0.0112]
    pts = [Vector((axis_x, axis_y, z)) for z in shaft_zs]
    verts, faces = geo.tube(pts, radii, n=24, cap_start=True, cap_end=True)
    shaft = geo.new_object("Sceptre_Shaft", verts, faces, coll, material=metal)
    geo.add_subsurf(shaft, 1, render_levels=2)
    out["shaft"] = shaft

    # collars
    collar_verts: list[list[float]] = []
    collar_faces: list[list[int]] = []
    for z in (0.30, 0.62, 0.92, 1.16, 1.245):
        ring_pts = []
        for k in range(40):
            a = geo.TAU * k / 40
            ring_pts.append(Vector((math.cos(a) * 0.0175, math.sin(a) * 0.0175, 0)))
        path = geo.catmull_rom(ring_pts + [ring_pts[0], ring_pts[1]], samples_per_span=3)
        v, f = geo.tube(path, [0.0034] * len(path), n=10)
        off = len(collar_verts)
        collar_verts.extend([[p.x + axis_x, p.y + axis_y, p.z + z] for p in [Vector(c) for c in v]])
        collar_faces.extend([[i + off for i in face] for face in f])
    collars = geo.new_object("Sceptre_Collars", collar_verts, collar_faces, coll, material=metal)
    geo.add_subsurf(collars, 1)
    out["collars"] = collars

    # cup that holds the orb
    cup_rings = []
    for (z, r) in ((1.252, 0.0125), (1.268, 0.019), (1.286, 0.026), (1.300, 0.030), (1.308, 0.026)):
        cup_rings.append(
            geo.ring(Vector((axis_x, axis_y, z)), r, r, 40, exponent=2.0)
        )
    cv, cf = geo.loft(cup_rings, cap_start=True, cap_end=False)
    cup = geo.new_object("Sceptre_Cup", cv, cf, coll, material=metal)
    geo.add_subsurf(cup, 1, render_levels=2)
    out["cup"] = cup

    # sapphire orb + gold finial spike
    orb_c = Vector((axis_x, axis_y, 1.345))
    ov, of = geo.sphere_grid(32, 24, radius=0.030)
    orb = geo.new_object(
        "Sceptre_Gem", [[p[0] + orb_c.x, p[1] + orb_c.y, p[2] + orb_c.z] for p in ov],
        of, coll, material=gem,
    )
    geo.shade_auto_smooth(orb, math.radians(70))
    out["gem"] = orb

    spike_pts = [orb_c + Vector((0, 0, 0.022)), orb_c + Vector((0, 0, 0.040)),
                 orb_c + Vector((0, 0, 0.058))]
    sv, sf = geo.tube(spike_pts, [0.010, 0.006, 0.0012], n=16)
    spike = geo.new_object("Sceptre_Finial", sv, sf, coll, material=metal)
    geo.add_subsurf(spike, 1)
    out["finial"] = spike
    return out
