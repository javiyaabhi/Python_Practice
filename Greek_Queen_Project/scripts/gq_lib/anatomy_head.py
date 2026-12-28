"""Head, face, eyes, eyelids, lips and ears for the Greek Queen.

Modelling strategy
------------------
* The skull starts as a dense ellipsoidal UV sphere (110 x 72) shaped by an
  anatomy-driven displacement field: brow ridge, orbital sockets, zygomatic
  arches, nasal dorsum/tip/alae, lip volumes, chin, mandible angle, temples.
* Eyeballs are real spheres seated in recessed sockets. Eyelids are built as
  spherical annulus shells around each aperture: they hug the eyeball at the
  lid margin and flare back into the socket rim, so the lid/skin junction is
  hidden inside the head instead of showing as a cut seam.
* Lip colour is *not* a per-face material patch (which reads as a rectangle).
  A smooth `lip_mask` vertex attribute drives a shader blend between the skin
  and lip shaders, giving a soft vermillion border.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from . import geo

HEAD_CENTER = Vector((0.0, 0.004, 1.612))
HEAD_RADII = Vector((0.0735, 0.0930, 0.1090))

HEAD_SEGMENTS = 168
HEAD_RINGS = 110

EYE_LOCAL = {
    "R": Vector((-0.0300, -0.0640, 0.0072)),
    "L": Vector((0.0300, -0.0640, 0.0072)),
}
EYE_RADIUS = 0.0125
EYE_CONVERGENCE = 3.0  # degrees

LIP_Z = -0.0565           # mouth line height in head-local metres
LIP_HALF_WIDTH = 0.0205


def eye_frame(side: str) -> tuple[Vector, Vector, Vector]:
    """(forward, right, up) unit axes for one eye."""
    conv = math.radians(EYE_CONVERGENCE) * (1 if side == "L" else -1)
    fwd = (Matrix.Rotation(conv, 3, "Z") @ Vector((0.0, -1.0, 0.0))).normalized()
    up = Vector((0.0, 0.0, 1.0))
    right = fwd.cross(up).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


def eye_centre(side: str) -> Vector:
    return EYE_LOCAL[side] + HEAD_CENTER


# ---------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------


def build_head(coll, face_material) -> bpy.types.Object:
    verts, faces = geo.sphere_grid(HEAD_SEGMENTS, HEAD_RINGS, radius=HEAD_RADII)
    obj = geo.new_object("Body_Head", verts, faces, coll, material=face_material)
    me = obj.data

    # ---- global skull shaping -------------------------------------------
    for v in me.vertices:
        co = v.co
        z = co.z
        if z > 0.006:                      # cranium volume
            t = geo.smoothstep((z - 0.006) / 0.100)
            co.x *= 1.0 + 0.022 * t
            co.y *= 1.0 + 0.018 * t
        if z < -0.008:                     # mandible taper toward the chin
            t = geo.smoothstep((-0.008 - z) / 0.100)
            co.x *= 1.0 - 0.205 * t
            co.y *= 1.0 - 0.085 * t
            if co.y < 0:
                co.y -= 0.004 * t
        if co.y > 0.040:                   # occiput flattening
            co.y = 0.040 + (co.y - 0.040) * 0.90
        if z < -0.074:                     # tuck under the jaw
            t = geo.smoothstep((-0.074 - z) / 0.035)
            co.x *= 1.0 - 0.14 * t
            co.y = co.y * (1.0 - 0.04 * t) + 0.010 * t
    me.update()

    # ---- facial anatomy ------------------------------------------------
    def L(x, y, z):
        return Vector((x, y, z))

    blobs = [
        # brow ridge: two arches, softer than a shelf
        geo.Falloff(L(0.026, -0.076, 0.031), (0.024, 0.026, 0.010), 0.0050),
        geo.Falloff(L(-0.026, -0.076, 0.031), (0.024, 0.026, 0.010), 0.0050),
        # glabella (flat plane between the brows)
        geo.Falloff(L(0.0, -0.078, 0.030), (0.011, 0.022, 0.010), 0.0018),
        # orbital sockets - the key volume for believable eyes
        geo.Falloff(L(0.030, -0.079, 0.009), (0.024, 0.025, 0.0155), -0.0135),
        geo.Falloff(L(-0.030, -0.079, 0.009), (0.024, 0.025, 0.0155), -0.0135),
        # eyelids: skin roll above and below the aperture
        geo.Falloff(L(0.030, -0.081, 0.020), (0.017, 0.018, 0.0060), 0.0020),
        geo.Falloff(L(-0.030, -0.081, 0.020), (0.017, 0.018, 0.0060), 0.0020),
        geo.Falloff(L(0.030, -0.081, -0.004), (0.015, 0.018, 0.0055), 0.0014),
        geo.Falloff(L(-0.030, -0.081, -0.004), (0.015, 0.018, 0.0055), 0.0014),
        # zygomatic arches and cheek hollow
        geo.Falloff(L(0.044, -0.062, -0.010), (0.022, 0.030, 0.016), 0.0062),
        geo.Falloff(L(-0.044, -0.062, -0.010), (0.022, 0.030, 0.016), 0.0062),
        geo.Falloff(L(0.041, -0.060, -0.036), (0.019, 0.028, 0.017), -0.0038),
        geo.Falloff(L(-0.041, -0.060, -0.036), (0.019, 0.028, 0.017), -0.0038),
        # nose: nasion → dorsum → tip (sharper than a soft ridge)
        geo.Falloff(L(0.0, -0.079, 0.016), (0.0055, 0.016, 0.009), 0.0026, (0, -1, 0.15)),
        geo.Falloff(L(0.0, -0.084, 0.006), (0.0048, 0.016, 0.009), 0.0068, (0, -1, 0.10)),
        geo.Falloff(L(0.0, -0.088, -0.004), (0.0052, 0.015, 0.009), 0.0092, (0, -1, 0.05)),
        geo.Falloff(L(0.0, -0.090, -0.014), (0.0060, 0.014, 0.009), 0.0115, (0, -1, -0.05)),
        # tip ball + columella
        geo.Falloff(L(0.0, -0.092, -0.0215), (0.0062, 0.011, 0.0062), 0.0090, (0, -1, -0.25)),
        geo.Falloff(L(0.0, -0.090, -0.0285), (0.0038, 0.009, 0.0048), 0.0055, (0, -1, -0.55)),
        # alae (nostril wings) and their crease
        geo.Falloff(L(0.0112, -0.085, -0.0275), (0.0048, 0.0095, 0.0064), 0.0085, (0.35, -1, -0.1)),
        geo.Falloff(L(-0.0112, -0.085, -0.0275), (0.0048, 0.0095, 0.0064), 0.0085, (-0.35, -1, -0.1)),
        geo.Falloff(L(0.0172, -0.080, -0.0245), (0.0034, 0.008, 0.0072), -0.0034, (0.3, -1, 0)),
        geo.Falloff(L(-0.0172, -0.080, -0.0245), (0.0034, 0.008, 0.0072), -0.0034, (-0.3, -1, 0)),
        # nostril openings
        geo.Falloff(L(0.0072, -0.088, -0.0335), (0.0030, 0.008, 0.0036), -0.0050, (0, -1, -0.6)),
        geo.Falloff(L(-0.0072, -0.088, -0.0335), (0.0030, 0.008, 0.0036), -0.0050, (0, -1, -0.6)),
        # philtrum and lip volumes
        geo.Falloff(L(0.0, -0.086, -0.0405), (0.0036, 0.009, 0.0050), -0.0022),
        geo.Falloff(L(0.0, -0.086, -0.0475), (0.0195, 0.012, 0.0052), 0.0068),
        geo.Falloff(L(0.0, -0.086, -0.0485), (0.0105, 0.012, 0.0036), 0.0024),   # cupid's bow
        geo.Falloff(L(0.0, -0.086, -0.0625), (0.0175, 0.012, 0.0058), 0.0074),
        # mouth line (firm crease)
        geo.Falloff(L(0.0, -0.089, -0.0560), (0.0215, 0.010, 0.0013), -0.0058),
        geo.Falloff(L(0.0198, -0.075, -0.0560), (0.0046, 0.010, 0.0038), -0.0038),
        geo.Falloff(L(-0.0198, -0.075, -0.0560), (0.0046, 0.010, 0.0038), -0.0038),
        # chin and mandible
        geo.Falloff(L(0.0, -0.073, -0.0795), (0.0175, 0.018, 0.0125), 0.0072),
        geo.Falloff(L(0.0, -0.068, -0.0905), (0.0135, 0.015, 0.0075), 0.0036),
        geo.Falloff(L(0.030, -0.053, -0.0725), (0.018, 0.023, 0.0135), 0.0055),
        geo.Falloff(L(-0.030, -0.053, -0.0725), (0.018, 0.023, 0.0135), 0.0055),
        # angle of the mandible (defines the jawline in profile)
        geo.Falloff(L(0.0445, -0.018, -0.0665), (0.0135, 0.021, 0.0165), 0.0050),
        geo.Falloff(L(-0.0445, -0.018, -0.0665), (0.0135, 0.021, 0.0165), 0.0050),
        # temples, forehead, mid-face plane
        geo.Falloff(L(0.058, -0.018, 0.028), (0.015, 0.028, 0.020), -0.0038),
        geo.Falloff(L(-0.058, -0.018, 0.028), (0.015, 0.028, 0.020), -0.0038),
        geo.Falloff(L(0.0, -0.062, 0.058), (0.028, 0.030, 0.020), 0.0032),
        geo.Falloff(L(0.0, -0.084, -0.006), (0.012, 0.014, 0.016), -0.0022),
    ]
    geo.displace_mesh(obj, blobs)

    for v in obj.data.vertices:
        v.co += HEAD_CENTER
    obj.data.update()
    geo.smooth_vertices(obj, iterations=1, factor=0.18)
    geo.recalc_normals(obj)
    _write_lip_mask(obj)
    geo.add_subsurf(obj, 2, render_levels=1)
    return obj


def _write_lip_mask(head_obj) -> None:
    """Smooth vermillion-border mask stored as a point attribute."""
    me = head_obj.data
    attr = me.attributes.get("lip_mask")
    if attr is None:
        attr = me.attributes.new(name="lip_mask", type="FLOAT", domain="POINT")
    centre_y = -0.088
    for i, v in enumerate(me.vertices):
        co = v.co - HEAD_CENTER
        if co.y > -0.02:
            attr.data[i].value = 0.0
            continue
        nx = co.x / (LIP_HALF_WIDTH * 1.06)
        # cupid's bow: the upper border dips at the centre
        bow = 0.0022 * math.cos(min(1.0, abs(nx)) * math.pi * 0.5)
        nz = (co.z - (LIP_Z + 0.0055 + bow)) / 0.0105
        nz_low = (co.z - (LIP_Z - 0.0075)) / 0.0080
        upper = math.exp(-0.5 * (nx * nx * 1.35 + nz * nz))
        lower = math.exp(-0.5 * (nx * nx * 1.55 + nz_low * nz_low))
        front = math.exp(-0.5 * ((co.y - centre_y) / 0.016) ** 2)
        attr.data[i].value = max(upper, lower) * front
    me.update()


# ---------------------------------------------------------------------------
# Eyes and eyelids
# ---------------------------------------------------------------------------


def build_eyeballs(coll, sclera, iris, pupil) -> bpy.types.Object:
    """Eyeball sphere plus iris and pupil as separate spherical caps.

    The iris and pupil are real geometry sitting millimetres proud of the
    sclera, so their silhouette is a crisp circle at any resolution instead of
    a stair-stepped material boundary.
    """
    verts_all: list[list[float]] = []
    faces_all: list[list[int]] = []
    mat_per_face: list[int] = []

    for side in ("R", "L"):
        centre = eye_centre(side)
        fwd, right, up = eye_frame(side)

        v, f = geo.sphere_grid(48, 32, radius=EYE_RADIUS)
        off = len(verts_all)
        for co in v:
            p = Vector(co)
            d = p.normalized()
            front = max(0.0, d.dot(Vector((0, -1, 0))))
            p *= 1.0 + 0.095 * (front ** 8)      # corneal bulge
            world = centre + right * p.x + up * p.z + fwd * (-p.y)
            verts_all.append([world.x, world.y, world.z])
        for face in f:
            faces_all.append([i + off for i in face])
            mat_per_face.append(0)

        # iris and pupil caps, each offset a fraction of a millimetre forward
        for mat_index, (deg, lift) in ((1, (42.0, 0.00010)), (2, (16.0, 0.00022))):
            cap_r = EYE_RADIUS * (1.0 + 0.095) + lift
            rings_n, seg = 8, 48
            base = len(verts_all)
            # pole vertex
            verts_all.append([centre.x + fwd.x * -cap_r,
                              centre.y + fwd.y * -cap_r,
                              centre.z + fwd.z * -cap_r])
            for ri in range(1, rings_n):
                theta = math.radians(deg) * ri / (rings_n - 1)
                for k in range(seg):
                    psi = geo.TAU * k / seg
                    d_local = Vector((
                        math.sin(theta) * math.cos(psi),
                        -math.cos(theta),
                        math.sin(theta) * math.sin(psi),
                    ))
                    world = (centre + right * d_local.x * cap_r + up * d_local.z * cap_r
                             + fwd * (-d_local.y) * cap_r)
                    verts_all.append([world.x, world.y, world.z])
            for k in range(seg):
                k2 = (k + 1) % seg
                faces_all.append([base, base + 1 + k, base + 1 + k2])
                mat_per_face.append(mat_index)
            for ri in range(rings_n - 2):
                for k in range(seg):
                    k2 = (k + 1) % seg
                    a = base + 1 + ri * seg
                    b = base + 1 + (ri + 1) * seg
                    faces_all.append([a + k, a + k2, b + k2, b + k])
                    mat_per_face.append(mat_index)

    obj = geo.new_object("Eyes", verts_all, faces_all, coll, smooth=True)
    for m in (sclera, iris, pupil):
        obj.data.materials.append(m)
    for poly, mi in zip(obj.data.polygons, mat_per_face):
        poly.material_index = mi
    geo.shade_auto_smooth(obj, math.radians(70))
    return obj


def lid_margin_points(side: str, samples: int = 64) -> list[Vector]:
    """Almond-shaped lid margin lying just proud of the eyeball surface."""
    centre = eye_centre(side)
    fwd, right, up = eye_frame(side)
    wx, wzu, wzd = _aperture_half_extents()
    r = EYE_RADIUS + 0.0004
    pts = []
    for k in range(samples):
        phi = geo.TAU * k / samples
        s, c = math.sin(phi), math.cos(phi)
        dx = wx * c
        dz = (wzu if s >= 0 else wzd) * s
        depth = math.sqrt(max(r * r - dx * dx - dz * dz, 1e-8))
        pts.append(centre + right * dx + up * dz + fwd * depth)
    return pts


def _aperture_half_extents() -> tuple[float, float, float]:
    """Palpebral fissure half-width, upper half-height, lower half-height."""
    return 0.0132, 0.0050, 0.0042


def build_eyelids(coll, skin) -> bpy.types.Object:
    """Lids as spherical shells wrapped around the eyeball.

    Each ring is parametrised by polar angle from the eye's forward axis: the
    margin sits at the aperture boundary (theta ~ 25-30 deg) and the shell
    wraps back toward the orbital rim (theta ~ 105 deg), so the lids follow the
    curvature of the eyeball and their outer edge is buried in the socket.
    """
    samples = 72
    rings_n = 9
    theta_rim = math.radians(106.0)
    verts_all: list[list[float]] = []
    faces_all: list[list[int]] = []

    for side in ("R", "L"):
        centre = eye_centre(side)
        fwd, right, up = eye_frame(side)
        wx, wzu, wzd = _aperture_half_extents()
        r_m = EYE_RADIUS + 0.0004
        base = len(verts_all)
        for t_i in range(rings_n):
            t = t_i / (rings_n - 1)
            ts = geo.smoothstep(t)
            for k in range(samples):
                phi = geo.TAU * k / samples
                cp, sp = math.cos(phi), math.sin(phi)
                upper = sp >= 0
                dx = wx * cp
                dz = (wzu if upper else wzd) * sp
                lateral = math.hypot(dx, dz)
                ux, uz = (dx / lateral, dz / lateral) if lateral > 1e-9 else (1.0, 0.0)
                theta_m = math.asin(min(1.0, lateral / r_m))
                theta = geo.lerp(theta_m, theta_rim, ts)
                # lid volume grows a little as it leaves the margin
                r = r_m * (1.0 + (0.16 if upper else 0.12) * ts * ts)
                lat = r * math.sin(theta)
                dep = r * math.cos(theta)
                # upper lid hood: extra tissue just above the margin
                hood = 0.0009 * math.sin(math.pi * min(1.0, t * 1.15)) if upper else 0.0
                p = centre + right * (ux * lat) + up * (uz * lat) + fwd * (dep + hood)
                verts_all.append([p.x, p.y, p.z])
        for t_i in range(rings_n - 1):
            a = base + t_i * samples
            b = base + (t_i + 1) * samples
            for k in range(samples):
                k2 = (k + 1) % samples
                faces_all.append([a + k, a + k2, b + k2, b + k])

    obj = geo.new_object("Eyelids", verts_all, faces_all, coll, material=skin)
    geo.add_solidify(obj, 0.0012, offset=-1.0)
    geo.add_subsurf(obj, 1, render_levels=2)
    geo.recalc_normals(obj)
    return obj


# ---------------------------------------------------------------------------
# Ears
# ---------------------------------------------------------------------------


def build_ear(side: str, coll, skin) -> bpy.types.Object:
    """Ear as a dish-shaped shell with a rolled helix rim, concha and lobe.

    Built in a local plane (x = front-back, y = up, z = outward) and then
    oriented onto the skull, so the concha opens outward and slightly forward.
    """
    sig = 1.0 if side == "L" else -1.0
    samples = 48
    rings_n = 9
    half_w, half_h = 0.0185, 0.0320
    verts: list[list[float]] = []
    faces: list[list[int]] = []

    for i in range(rings_n):
        s_ring = i / (rings_n - 1)
        for k in range(samples):
            phi = geo.TAU * k / samples
            cp, sp = math.cos(phi), math.sin(phi)
            # oval outline, narrower and slightly pointed at the lobe
            oz = half_h * sp
            ox = half_w * cp * (1.0 - 0.30 * max(0.0, -sp))
            # radial profile: flat centre (concha), rolled rim
            r = s_ring
            depth = 0.0105 * (r ** 3.2)
            verts.append([ox * r, oz * r, depth])
    for i in range(rings_n - 1):
        for k in range(samples):
            a = i * samples + k
            b = (i + 1) * samples + k
            k2 = (k + 1) % samples
            faces.append([a, i * samples + k2, b + 1 if False else (i + 1) * samples + k2, b])

    obj = geo.new_object(f"Body_Ear_{side}", verts, faces, coll, material=skin)

    # concha bowl, antihelix ridge, tragus, lobe
    geo.displace_mesh(
        obj,
        [
            geo.Falloff((0.0025, -0.0040, 0.0060), (0.0075, 0.0105, 0.0060), -0.0075, (0, 0, 1)),
            geo.Falloff((-0.0020, 0.0055, 0.0075), (0.0048, 0.0075, 0.0050), 0.0035, (0, 0, 1)),
            geo.Falloff((0.0075, -0.0110, 0.0075), (0.0035, 0.0050, 0.0045), 0.0028, (0, 0, 1)),
            geo.Falloff((0.0015, -0.0245, 0.0040), (0.0075, 0.0075, 0.0055), 0.0018, (0, 0, 1)),
        ],
    )

    # helix rim: a tapered tube swept round the outline for a rolled edge
    outline = []
    for k in range(samples * 3):
        phi = geo.TAU * k / (samples * 3)
        cp, sp = math.cos(phi), math.sin(phi)
        ox = half_w * cp * (1.0 - 0.30 * max(0.0, -sp))
        oz = half_h * sp
        # do not run the rim around the lobe
        outline.append(Vector((ox, oz, 0.0100)))
    rim_path = geo.catmull_rom(outline + [outline[0], outline[1]], samples_per_span=2)
    rim_radii = []
    for k in range(len(rim_path)):
        phi = geo.TAU * (k / max(1, len(rim_path))) - math.pi / 2
        # thinner over the lobe
        rim_radii.append(0.0026 * (0.45 + 0.55 * max(0.0, math.sin(phi + math.pi / 2) + 0.35)))
    rv, rf = geo.tube(rim_path, rim_radii, n=10)

    base = len(obj.data.vertices)
    me = obj.data
    all_verts = [list(v.co) for v in me.vertices] + rv
    all_faces = [list(p.vertices) for p in me.polygons] + [[i + base for i in f] for f in rf]
    obj2 = geo.new_object(f"Body_Ear_{side}", all_verts, all_faces, coll, material=skin)
    bpy.data.objects.remove(obj, do_unlink=True)

    # orient onto the skull: local x -> back, y -> up, z -> outward(+forward tilt)
    up_axis = Vector((0, 0, 1))
    out_axis = Vector((sig * 0.945, -0.325, 0.0)).normalized()
    fwd_axis = up_axis.cross(out_axis).normalized()
    M = geo.basis_matrix(
        fwd_axis * sig, up_axis, out_axis, Vector((sig * 0.0672, 0.0165, 1.5990))
    )
    obj2.matrix_world = M @ obj2.matrix_world
    bpy.context.view_layer.objects.active = obj2
    obj2.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj2.select_set(False)
    geo.recalc_normals(obj2)
    geo.add_subsurf(obj2, 1, render_levels=2)
    return obj2
