"""Clothing: classical Greek chiton, apoptygma overfold, gold belt and cape.

Garments are lofted shells whose radius is derived from the body cross-sections
plus a fabric offset, then modulated with fold functions. Solidify gives real
cloth thickness and Subdivision smooths the folds.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from . import anatomy_body as ab
from . import geo

N = 96  # angular resolution for cloth (folds need density)


def _body_section(z: float) -> tuple[float, float, float]:
    """Interpolate (half_width, half_depth, y_centre) from the body sections."""
    secs = ab.TORSO_SECTIONS
    if z <= secs[0][0]:
        s = secs[0]
        return s[1], s[2], s[3]
    if z >= secs[-1][0]:
        s = secs[-1]
        return s[1], s[2], s[3]
    for i in range(len(secs) - 1):
        z0, hw0, hd0, yc0, _ = secs[i]
        z1, hw1, hd1, yc1, _ = secs[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return (geo.lerp(hw0, hw1, t), geo.lerp(hd0, hd1, t), geo.lerp(yc0, yc1, t))
    return secs[-1][1], secs[-1][2], secs[-1][3]


def _leg_radius(z: float) -> float:
    """Rough radius of the leg mass at a given height (for the skirt interior)."""
    if z > 0.90:
        return 0.10
    t = (0.90 - z) / 0.85
    return geo.lerp(0.13, 0.055, geo.smoothstep(min(1.0, t)))


def _dress_section(z: float) -> tuple[float, float, float]:
    """Radius of the *dress* surface at height z, so every layer worn over the
    gown can be offset from the actual cloth instead of from the body."""
    hw, hd, yc = _body_section(min(z, 1.02))
    flare = geo.smoothstep(max(0.0, (0.96 - z) / 0.92)) ** 1.15
    rx = geo.lerp(hw + 0.032, 0.268, flare)
    ry = geo.lerp(hd + 0.040, 0.232, flare)
    leg_t = min(1.0, max(0.0, (0.98 - z) / 0.62))
    rx = max(rx, geo.lerp(0.196, 0.248, leg_t ** 0.8))
    ry = max(ry, geo.lerp(0.152, 0.206, leg_t ** 0.8))
    return rx, ry, yc


def build_chiton(coll, fabric) -> bpy.types.Object:
    """One-piece peplos from a scooped neckline to a pleated floor-length hem."""
    rings: list[list[Vector]] = []

    # ---- hem -> waist (skirt) -------------------------------------------
    skirt_zs = [0.108, 0.128, 0.175, 0.255, 0.365, 0.48, 0.60, 0.72, 0.84, 0.94, 1.02]
    for z in skirt_zs:
        rx, ry, yc = _dress_section(z)
        flare = geo.smoothstep(max(0.0, (0.96 - z) / 0.92)) ** 1.15
        pts = []
        for k in range(N):
            th = geo.TAU * k / N
            # pleats: deeper toward the hem, drifting vertically
            pleat = 1.0 + (0.028 + 0.030 * flare) * math.sin(15.0 * th + z * 5.0)
            pleat += 0.012 * math.sin(5.0 * th + 2.0)
            x, y = geo.superellipse(th, rx, ry, 2.05)
            zz = z
            if z < 0.16:  # hem waves
                zz += 0.010 * math.sin(7.0 * th + 0.6)
            pts.append(Vector((x * pleat, yc + y * pleat, zz)))
        rings.append(pts)

    # ---- waist -> bust (bodice) -----------------------------------------
    # offsets grow through the bust so the cloth sits *outside* the breast
    # volume - otherwise the skin pokes through and reads as torn fabric
    bodice = [(1.06, 0.010), (1.11, 0.016), (1.16, 0.024), (1.21, 0.032),
              (1.245, 0.034), (1.275, 0.030), (1.305, 0.024), (1.335, 0.020)]
    for (z, off) in bodice:
        hw, hd, yc = _body_section(z)
        pts = []
        for k in range(N):
            th = geo.TAU * k / N
            pleat = 1.0 + (0.009 if z < 1.20 else 0.005) * math.sin(9.0 * th + z * 20.0)
            x, y = geo.superellipse(th, hw + off, hd + off, 2.3)
            pts.append(Vector((x * pleat, yc + y * pleat, z)))
        rings.append(pts)

    # ---- neckline: top rim with a scooped front and higher shoulders -----
    top = []
    for k in range(N):
        th = geo.TAU * k / N
        # th = -pi/2 is the front (-Y)
        front = max(0.0, -math.sin(th))      # 1 at the front, 0 at the back
        shoulder = abs(math.cos(th))
        z = 1.360 - 0.030 * front ** 1.7 + 0.008 * shoulder ** 2
        hw, hd, yc = _body_section(1.27)
        x, y = geo.superellipse(th, hw + 0.016, hd + 0.016, 2.3)
        top.append(Vector((x, yc + y, z)))
    rings.append(top)

    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    obj = geo.new_object("Dress_Chiton", verts, faces, coll, material=fabric)
    geo.add_solidify(obj, 0.0042, offset=0.0)
    geo.add_subsurf(obj, 1, render_levels=2)
    geo.recalc_normals(obj)
    return obj


def build_apoptygma(coll, fabric) -> bpy.types.Object:
    """Overfold draped from the bust to the hips, a classical layered look."""
    rings: list[list[Vector]] = []
    zs = [1.268, 1.246, 1.220, 1.192, 1.162, 1.132, 1.104]
    for i, z in enumerate(zs):
        hw, hd, yc = _body_section(min(z, 1.27))
        t = i / (len(zs) - 1)
        rx = hw + 0.026 + 0.020 * t ** 1.5
        ry = hd + 0.026 + 0.018 * t ** 1.5
        pts = []
        for k in range(N):
            th = geo.TAU * k / N
            fold = 1.0 + (0.010 + 0.018 * t) * math.sin(11.0 * th + 1.2)
            zz = z
            if i == len(zs) - 1:      # wavy free hem
                zz += 0.006 * math.sin(6.0 * th + 0.4)
            # front opening: the overfold parts slightly at the centre front
            gap = 1.0
            if -math.sin(th) > 0.86:
                gap = 1.0 + 0.02
            x, y = geo.superellipse(th, rx * gap, ry * gap, 2.15)
            pts.append(Vector((x * fold, yc + y * fold, zz)))
        rings.append(pts)
    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    obj = geo.new_object("Dress_Apoptygma", verts, faces, coll, material=fabric)
    geo.add_solidify(obj, 0.0036, offset=0.0)
    geo.add_subsurf(obj, 1, render_levels=2)
    geo.recalc_normals(obj)
    return obj


def build_straps(coll, fabric) -> bpy.types.Object:
    """Shoulder straps that hold the chiton over the deltoids."""
    verts_all: list[list[float]] = []
    faces_all: list[list[int]] = []
    for s in (-1.0, 1.0):
        path = geo.catmull_rom(
            [
                Vector((s * 0.052, -0.100, 1.272)),
                Vector((s * 0.086, -0.070, 1.340)),
                Vector((s * 0.104, -0.010, 1.386)),
                Vector((s * 0.092, 0.055, 1.350)),
                Vector((s * 0.062, 0.096, 1.292)),
            ],
            samples_per_span=6,
        )
        radii = [0.0145] * len(path)
        v, f = geo.tube(path, radii, n=14, squash=0.30)
        off = len(verts_all)
        verts_all.extend(v)
        faces_all.extend([[i + off for i in face] for face in f])
    obj = geo.new_object("Dress_Straps", verts_all, faces_all, coll, material=fabric)
    geo.add_subsurf(obj, 1, render_levels=2)
    geo.recalc_normals(obj)
    return obj


def build_belt(coll, gold) -> bpy.types.Object:
    """Gold waist belt following the chiton's gathered waist."""
    rings = []
    for (z, off) in ((1.030, 0.062), (1.038, 0.066), (1.050, 0.067), (1.062, 0.065), (1.070, 0.060)):
        hw, hd, yc = _body_section(z)
        rings.append(geo.ring(Vector((0, yc, z)), hw + off, hd + off, 72, exponent=2.3))
    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    obj = geo.new_object("Belt_Gold", verts, faces, coll, material=gold)
    geo.add_solidify(obj, 0.006, offset=0.0)
    geo.add_bevel(obj, 0.0015, segments=2)
    geo.recalc_normals(obj)
    return obj


def build_cape(coll, cape_mat, gold) -> dict[str, bpy.types.Object]:
    """Crimson cape hung from the shoulders with a scalloped, folded hem."""
    rings: list[list[Vector]] = []
    zs = [1.372, 1.34, 1.29, 1.22, 1.13, 1.03, 0.92, 0.80, 0.68, 0.56, 0.44, 0.32, 0.21, 0.10, 0.03]
    span = math.radians(86.0)
    steps = 84
    for i, z in enumerate(zs):
        t = i / (len(zs) - 1)
        # radius grows toward the floor; the cape hangs behind the body
        rx = geo.lerp(0.120, 0.345, t ** 0.78)
        ry = geo.lerp(0.090, 0.215, t ** 0.78)
        pts = []
        for k in range(steps):
            u = -1.0 + 2.0 * k / (steps - 1)
            ang = (math.pi / 2) + u * span      # centred on +Y (back)
            fold = 1.0 + (0.008 + 0.028 * t) * math.sin(11.0 * u + 0.4) + 0.010 * math.sin(4.0 * u)
            zz = z + (0.008 * math.sin(5.0 * u) * t if i == len(zs) - 1 else 0.0)
            x = math.cos(ang) * rx * fold
            y = math.sin(ang) * ry * fold
            pts.append(Vector((x, 0.064 + y, zz)))
        rings.append(pts)

    verts: list[list[float]] = []
    for r in rings:
        verts.extend([[v.x, v.y, v.z] for v in r])
    faces: list[list[int]] = []
    for i in range(len(rings) - 1):
        for k in range(steps - 1):
            a = i * steps + k
            b = (i + 1) * steps + k
            faces.append([a, a + 1, b + 1, b])
    obj = geo.new_object("Cape_Crimson", verts, faces, coll, material=cape_mat)
    geo.add_solidify(obj, 0.005, offset=0.0)
    geo.add_subsurf(obj, 1, render_levels=2)
    geo.recalc_normals(obj)
    out = {"cape": obj}

    # gold shoulder clasps
    clasp_verts: list[list[float]] = []
    clasp_faces: list[list[int]] = []
    for s in (-1.0, 1.0):
        centre = Vector((s * 0.104, 0.052, 1.368))
        v, f = geo.sphere_grid(20, 14, radius=Vector((0.019, 0.019, 0.010)))
        off = len(clasp_verts)
        clasp_verts.extend([[p[0] + centre.x, p[1] + centre.y, p[2] + centre.z] for p in v])
        clasp_faces.extend([[i + off for i in face] for face in f])
    clasp = geo.new_object("Cape_Clasps", clasp_verts, clasp_faces, coll, material=gold)
    geo.add_bevel(clasp, 0.0012, segments=2)
    out["clasps"] = clasp

    # gold border braid: down one front edge, across the hem, up the other edge
    path = [r[0] for r in rings] + list(rings[-1][1:-1]) + [r[-1] for r in reversed(rings)]
    path = geo.resample_radii([(v, 0.0) for v in path], 260) if False else path
    radii = [0.0068] * len(path)
    for i in range(12):
        k = 0.955 + 0.045 * (i / 11.0)
        radii[i] = 0.0068 * k
    tv, tf = geo.tube(path, radii, n=8, squash=0.55)
    trim = geo.new_object("Cape_Trim", tv, tf, coll, material=gold)
    geo.shade_auto_smooth(trim, 40.0)
    out["trim"] = trim
    return out


def build_sash(coll, sash_mat, gold) -> dict[str, bpy.types.Object]:
    """Deep-blue sash wrapped diagonally around the waist, with a falling tail."""
    n = 96
    rings = []
    layers = 5
    for i in range(layers):
        f = i / (layers - 1)
        pts = []
        for k in range(n):
            th = geo.TAU * k / n
            # diagonal: rides high on the left hip and dips on the right
            zc = 1.052 + 0.030 * math.sin(th + 0.35)
            z = zc + (f - 0.5) * 0.086
            drx, dry, dyk = _dress_section(z)
            off = 0.014 + 0.004 * math.sin(3.0 * th + f * 4.0) + 0.002 * f
            # the band now sits high enough that it no longer needs clamping;
            # clamping pushed it *inside* the gown and caused real intersections
            sx = drx + off
            sy = dry + off
            x = sx * math.cos(th)
            y = dyk + sy * math.sin(th)
            pts.append(Vector((x, y, z)))
        rings.append(pts)
    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    wrap = geo.new_object("Sash_Blue", verts, faces, coll, material=sash_mat)
    geo.add_solidify(wrap, 0.006, offset=0.0)
    geo.add_subsurf(wrap, 1, render_levels=2)
    geo.recalc_normals(wrap)

    # hanging tail: a wide panel draped over the front-left of the skirt so it
    # is seen face-on rather than edge-on
    tail_rings = []
    steps = 26
    for i in range(steps):
        t = i / (steps - 1)
        z = geo.lerp(1.012, 0.545, t)
        rx, ry, yc = _dress_section(z)
        rx += 0.016
        ry += 0.016
        w = geo.lerp(0.30, 0.19, t)                      # angular half-width (rad)
        centre_ang = math.radians(-96.0) + 0.30 * t       # drifts toward the hip
        pts = []
        for k in range(13):
            u = -1.0 + 2.0 * k / 12.0
            ang = centre_ang + u * w
            swell = 0.006 * (1.0 - abs(u)) * math.sin(t * 3.0)
            x = math.cos(ang) * (rx + swell)
            y = yc + math.sin(ang) * (ry + swell)
            zz = z
            pts.append(Vector((x, y, zz)))
        tail_rings.append(pts)
    tv: list[list[float]] = []
    for r in tail_rings:
        tv.extend([[v.x, v.y, v.z] for v in r])
    tf: list[list[int]] = []
    for i in range(len(tail_rings) - 1):
        for k in range(12):
            a = i * 13 + k
            b = (i + 1) * 13 + k
            tf.append([a, a + 1, b + 1, b])
    tail = geo.new_object("Sash_Tail", tv, tf, coll, material=sash_mat)
    geo.add_solidify(tail, 0.005, offset=0.0)
    geo.add_subsurf(tail, 1, render_levels=2)
    geo.recalc_normals(tail)

    # gold clasp where the tail leaves the sash
    cv, cf = geo.sphere_grid(24, 16, radius=Vector((0.020, 0.012, 0.020)))
    clasp = geo.new_object("Sash_Clasp", cv, cf, coll, material=gold)
    clasp.location = Vector((0.070, -0.130, 1.010))
    geo.add_bevel(clasp, 0.0015, segments=2)
    return {"sash": wrap, "tail": tail, "clasp": clasp}
