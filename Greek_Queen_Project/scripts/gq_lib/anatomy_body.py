"""Female anatomy for the Greek Queen: torso, limbs, hands, feet.

Every landmark is expressed in metres on a 1.72 m figure. Proportions follow
canonical 8-head female figure construction (head height ~0.225 m, biacromial
~0.36 m, waist ~0.24 m, hip ~0.35 m) and are stored in `PROPORTIONS` so the
QA stage can verify them against the built geometry.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from . import geo

# ---------------------------------------------------------------------------
# Proportion sheet (metres, floor at Z=0, character faces -Y)
# ---------------------------------------------------------------------------

PROPORTIONS = {
    "height": 1.72,
    "head_top": 1.720,
    "chin": 1.504,
    "eye_line": 1.619,
    "shoulder_z": 1.385,
    "bust_z": 1.250,
    "waist_z": 1.075,
    "hip_z": 0.910,
    "crotch_z": 0.795,
    "knee_z": 0.470,
    "ankle_z": 0.085,
    "shoulder_half_width": 0.179,
    "waist_half_width": 0.122,
    "hip_half_width": 0.172,
    "head_height": 0.216,
    "eye_spacing": 0.059,  # pupil to pupil
}

N = 56  # cross-section resolution for body lofts


def _sgn_pow(v: float, p: float) -> float:
    return math.copysign(abs(v) ** p, v)


def basis_matrix(x: Vector, y: Vector, z: Vector, origin: Vector) -> Matrix:
    """Matrix mapping local (X,Y,Z) to the given orthonormal world axes."""
    m = Matrix.Identity(4)
    for i, axis in enumerate((x, y, z)):
        m[0][i], m[1][i], m[2][i] = axis.x, axis.y, axis.z
    m[0][3], m[1][3], m[2][3] = origin.x, origin.y, origin.z
    return m


# ---------------------------------------------------------------------------
# Torso
# ---------------------------------------------------------------------------

# (z, half_width, half_depth, y_centre, superellipse exponent)
# The torso loft continues into the trapezius and neck so the neck/shoulder
# junction is one continuous surface rather than two intersecting objects.
TORSO_SECTIONS = [
    (0.776, 0.082, 0.074, 0.008, 2.40),
    (0.820, 0.126, 0.092, 0.005, 2.30),
    (0.860, 0.152, 0.100, 0.003, 2.22),
    (0.900, 0.168, 0.104, 0.001, 2.16),
    (0.935, 0.170, 0.104, 0.000, 2.14),
    (0.970, 0.163, 0.100, 0.000, 2.16),
    (1.010, 0.147, 0.092, 0.000, 2.20),
    (1.050, 0.130, 0.085, 0.000, 2.26),
    (1.082, 0.122, 0.082, 0.000, 2.30),
    (1.115, 0.124, 0.086, -0.001, 2.34),
    (1.155, 0.131, 0.094, -0.002, 2.40),
    (1.195, 0.139, 0.099, -0.002, 2.46),
    (1.235, 0.145, 0.101, -0.002, 2.52),
    (1.268, 0.148, 0.099, -0.002, 2.54),
    (1.300, 0.152, 0.095, 0.000, 2.50),
    (1.330, 0.157, 0.092, 0.002, 2.36),
    (1.356, 0.156, 0.087, 0.004, 2.24),
    (1.378, 0.146, 0.082, 0.006, 2.14),
    (1.396, 0.124, 0.077, 0.008, 2.08),
    (1.414, 0.096, 0.074, 0.010, 2.04),
    (1.432, 0.076, 0.068, 0.011, 2.02),
    (1.452, 0.060, 0.062, 0.012, 2.00),
    (1.475, 0.054, 0.057, 0.012, 2.00),
    (1.500, 0.052, 0.055, 0.011, 2.00),
    (1.522, 0.054, 0.057, 0.010, 2.00),
    (1.536, 0.057, 0.061, 0.009, 2.00),
]


def build_torso(coll, material) -> bpy.types.Object:
    rings = []
    for (z, hw, hd, yc, exp) in TORSO_SECTIONS:
        rings.append(geo.ring(Vector((0, yc, z)), hw, hd, N, exponent=exp))
    verts, faces = geo.loft(rings, cap_start=True, cap_end=True)
    obj = geo.new_object("Body_Torso", verts, faces, coll, material=material)

    blobs = [
        # breasts
        geo.Falloff((0.056, -0.066, 1.238), (0.058, 0.050, 0.052), 0.030, (0.16, -1.0, 0.02)),
        geo.Falloff((-0.056, -0.066, 1.238), (0.058, 0.050, 0.052), 0.030, (-0.16, -1.0, 0.02)),
        # sternum valley and under-bust creases
        geo.Falloff((0.0, -0.098, 1.238), (0.016, 0.026, 0.062), -0.010, (0, -1, 0)),
        geo.Falloff((0.050, -0.082, 1.196), (0.055, 0.034, 0.013), -0.007, (0, -1, 0)),
        geo.Falloff((-0.050, -0.082, 1.196), (0.055, 0.034, 0.013), -0.007, (0, -1, 0)),
        # glutes + sacral dimples
        geo.Falloff((0.062, 0.074, 0.900), (0.068, 0.052, 0.060), 0.026, (0.05, 1, -0.12)),
        geo.Falloff((-0.062, 0.074, 0.900), (0.068, 0.052, 0.060), 0.026, (-0.05, 1, -0.12)),
        geo.Falloff((0.048, 0.088, 0.958), (0.014, 0.020, 0.014), -0.004, (0, 1, 0)),
        geo.Falloff((-0.048, 0.088, 0.958), (0.014, 0.020, 0.014), -0.004, (0, 1, 0)),
        # abdomen, navel
        geo.Falloff((0.0, -0.087, 1.020), (0.062, 0.028, 0.060), 0.004, (0, -1, 0)),
        geo.Falloff((0.0, -0.084, 1.030), (0.009, 0.018, 0.011), -0.006, (0, -1, 0)),
        # iliac crest / lower belly softness
        geo.Falloff((0.075, -0.050, 0.960), (0.040, 0.040, 0.030), 0.004),
        geo.Falloff((-0.075, -0.050, 0.960), (0.040, 0.040, 0.030), 0.004),
        # clavicles, suprasternal notch
        geo.Falloff((0.068, -0.068, 1.374), (0.062, 0.028, 0.012), 0.0055, (0, -1, 0.4)),
        geo.Falloff((-0.068, -0.068, 1.374), (0.062, 0.028, 0.012), 0.0055, (0, -1, 0.4)),
        geo.Falloff((0.0, -0.070, 1.396), (0.013, 0.018, 0.012), -0.0055, (0, -1, 0)),
        # trapezius slope
        geo.Falloff((0.070, 0.024, 1.406), (0.062, 0.062, 0.024), 0.009),
        geo.Falloff((-0.070, 0.024, 1.406), (0.062, 0.062, 0.024), 0.009),
        # spine groove and shoulder-blade planes
        geo.Falloff((0.0, 0.100, 1.180), (0.013, 0.026, 0.110), -0.005, (0, 1, 0)),
        geo.Falloff((0.062, 0.088, 1.300), (0.040, 0.030, 0.045), 0.004, (0, 1, 0)),
        geo.Falloff((-0.062, 0.088, 1.300), (0.040, 0.030, 0.045), 0.004, (0, 1, 0)),
        # sternocleidomastoid ridges on the neck
        geo.Falloff((0.030, -0.040, 1.455), (0.016, 0.024, 0.042), 0.0035),
        geo.Falloff((-0.030, -0.040, 1.455), (0.016, 0.024, 0.042), 0.0035),
    ]
    geo.displace_mesh(obj, blobs)
    for v in obj.data.vertices:
        if v.co.z < 0.840:
            t = geo.smoothstep((0.840 - v.co.z) / 0.062)
            v.co.x *= 1.0 - 0.26 * t
            v.co.y *= 1.0 - 0.16 * t
    obj.data.update()
    geo.smooth_vertices(obj, iterations=1, factor=0.3)
    geo.add_subsurf(obj, 1, render_levels=2)
    return obj


# ---------------------------------------------------------------------------
# Arms and hands
# ---------------------------------------------------------------------------

ARM_PATHS = {
    # The first points sit *inside* the shoulder volume so the deltoid fuses
    # with the torso silhouette instead of floating beside it.
    "R": [
        (-0.086, 0.006, 1.372),
        (-0.118, 0.004, 1.352),
        (-0.140, 0.006, 1.316),
        (-0.152, 0.010, 1.262),
        (-0.160, 0.014, 1.196),
        (-0.166, 0.018, 1.128),
        (-0.172, 0.022, 1.096),
        (-0.182, 0.026, 1.020),
        (-0.192, 0.030, 0.955),
        (-0.200, 0.032, 0.906),
    ],
    "L": [
        (0.086, 0.006, 1.372),
        (0.118, 0.004, 1.352),
        (0.140, 0.006, 1.316),
        (0.152, 0.010, 1.262),
        (0.160, 0.014, 1.196),
        (0.166, 0.018, 1.128),
        (0.172, 0.022, 1.096),
        (0.182, 0.026, 1.020),
        (0.192, 0.030, 0.955),
        (0.200, 0.032, 0.906),
    ],
}
ARM_RADII = [0.062, 0.056, 0.049, 0.044, 0.039, 0.035, 0.034, 0.031, 0.027, 0.025]


def build_arm(side: str, coll, material) -> bpy.types.Object:
    pts = [Vector(p) for p in ARM_PATHS[side]]
    path = geo.catmull_rom(pts, samples_per_span=5)
    radii = geo.resample_radii(ARM_RADII, len(path))
    # forearm flares slightly then tapers to the wrist
    for i in range(len(radii)):
        t = i / (len(radii) - 1)
        if t > 0.62:
            radii[i] *= 1.0 + 0.10 * math.sin((t - 0.62) / 0.38 * math.pi)
    verts, faces = geo.tube(path, radii, n=28, squash=0.94)
    obj = geo.new_object(f"Body_Arm_{side}", verts, faces, coll, material=material)
    # deltoid cap, elbow and wrist tuning
    sgn = -1.0 if side == "R" else 1.0
    geo.displace_mesh(
        obj,
        [
            geo.Falloff((sgn * 0.140, 0.004, 1.330), (0.048, 0.050, 0.048), 0.006, None),
            geo.Falloff((sgn * 0.163, 0.014, 1.196), (0.028, 0.026, 0.032), 0.003, None),
            geo.Falloff((sgn * 0.199, 0.032, 0.913), (0.020, 0.020, 0.020), -0.002, None),
        ],
    )
    geo.smooth_vertices(obj, iterations=1, factor=0.3)
    geo.add_subsurf(obj, 1, render_levels=2)
    return obj


def _finger(
    base: Vector,
    direction: Vector,
    lengths: list[float],
    radii: list[float],
    curls: list[float],
    palm_normal: Vector,
    segments: int = 3,
) -> tuple[list[list[float]], list[list[int]]]:
    """Build one curled finger as a swept tube. Returns (verts, faces)."""
    pts = [base.copy()]
    d = direction.normalized()
    # curl rotates the direction toward the palm side progressively
    for i in range(segments):
        axis = d.cross(palm_normal)
        if axis.length < 1e-6:
            axis = Vector((1, 0, 0))
        else:
            axis.normalize()
        rot = Matrix.Rotation(curls[i], 3, axis)
        d = (rot @ d).normalized()
        pts.append(pts[-1] + d * lengths[i])
    path = geo.catmull_rom(pts, samples_per_span=4)
    rad = geo.resample_radii(radii, len(path))
    return geo.tube(path, rad, n=12, cap_start=True, cap_end=True)


def build_hand(
    side: str,
    coll,
    material,
    wrist: Vector,
    hand_down: Vector,
    palm_dir: Vector,
    grip: float = 0.0,
    name: str | None = None,
) -> bpy.types.Object:
    """Build a hand in a local frame and place it in world space.

    Local frame: hand extends toward -Z, palm surface faces -Y.
    `grip` 0 = relaxed open hand, 1 = fingers wrapped around a vertical shaft.
    """
    sgn = -1.0 if side == "R" else 1.0  # thumb sits on the body-facing side
    parts_verts: list[list[float]] = []
    parts_faces: list[list[int]] = []

    def add(v, f):
        off = len(parts_verts)
        parts_verts.extend(v)
        parts_faces.extend([[i + off for i in face] for face in f])

    # --- palm: lofted from wrist to knuckles ------------------------------
    palm_sections = [
        (0.000, 0.0235, 0.0170),
        (-0.022, 0.0260, 0.0165),
        (-0.050, 0.0300, 0.0150),
        (-0.076, 0.0315, 0.0130),
        (-0.092, 0.0295, 0.0115),
    ]
    rings = []
    for (z, hw, hd) in palm_sections:
        rings.append(geo.ring(Vector((0, 0, z)), hw, hd, 20, exponent=2.6))
    add(*geo.loft(rings, cap_start=True, cap_end=True))

    # --- four fingers -----------------------------------------------------
    spread = [0.0215, 0.0068, -0.0080, -0.0222]  # index → pinky along X
    base_z = -0.090
    lengths = [
        [0.030, 0.022, 0.017],
        [0.033, 0.025, 0.018],
        [0.031, 0.023, 0.017],
        [0.024, 0.017, 0.014],
    ]
    base_r = [0.0098, 0.0102, 0.0095, 0.0082]
    spread_dirs = [0.18, 0.06, -0.06, -0.20]
    for i in range(4):
        d = Vector((spread_dirs[i], 0, -1.0)).normalized()
        curls = [math.radians(8 + 46 * grip)] * 3
        if grip > 0.4:
            curls = [math.radians(30), math.radians(52), math.radians(40)]
            curls = [c * (0.35 + 0.65 * grip) for c in curls]
        base = Vector((spread[i], 0.0, base_z))
        v, f = _finger(
            base,
            d,
            lengths[i],
            [base_r[i], base_r[i] * 0.88, base_r[i] * 0.78, base_r[i] * 0.70, base_r[i] * 0.62],
            curls,
            palm_normal=Vector((0, -1, 0)),
        )
        add(v, f)

    # --- thumb ------------------------------------------------------------
    thumb_base = Vector((sgn * 0.024, -0.004, -0.030))
    thumb_dir = Vector((sgn * 0.55, -0.45, -0.70)).normalized()
    thumb_curls = [math.radians(14 + 24 * grip), math.radians(16 + 26 * grip)]
    tv, tf = _finger(
        thumb_base,
        thumb_dir,
        [0.030, 0.026, 0.019],
        [0.0125, 0.0112, 0.0100, 0.0092, 0.0082],
        thumb_curls + [0.0],
        palm_normal=Vector((0, -1, 0)),
        segments=2,
    )
    add(tv, tf)

    # --- place in world ---------------------------------------------------
    z_axis = (-hand_down).normalized()          # local +Z points up the arm
    y_axis = (-palm_dir).normalized()           # local +Y is the back of the hand
    y_axis = (y_axis - z_axis * y_axis.dot(z_axis)).normalized()
    x_axis = y_axis.cross(z_axis).normalized()
    if x_axis.length < 1e-6:
        x_axis = Vector((1, 0, 0))
    M = basis_matrix(x_axis, y_axis, z_axis, wrist)
    world = [(M @ Vector(v))[:] for v in parts_verts]
    obj = geo.new_object(name or f"Body_Hand_{side}", world, parts_faces, coll, material=material)
    geo.smooth_vertices(obj, iterations=1, factor=0.25)
    geo.add_subsurf(obj, 1, render_levels=2)
    return obj


# ---------------------------------------------------------------------------
# Legs and feet
# ---------------------------------------------------------------------------

LEG_PATHS = {
    "R": [
        (-0.076, 0.004, 0.912),
        (-0.079, 0.006, 0.800),
        (-0.081, 0.010, 0.690),
        (-0.079, 0.012, 0.570),
        (-0.077, 0.014, 0.470),
        (-0.075, 0.016, 0.380),
        (-0.072, 0.012, 0.280),
        (-0.069, 0.006, 0.180),
        (-0.068, 0.004, 0.090),
    ],
    "L": [
        (0.076, 0.004, 0.912),
        (0.079, 0.006, 0.800),
        (0.081, 0.010, 0.690),
        (0.079, 0.012, 0.570),
        (0.077, 0.014, 0.470),
        (0.075, 0.016, 0.380),
        (0.072, 0.012, 0.280),
        (0.069, 0.006, 0.180),
        (0.068, 0.004, 0.090),
    ],
}
LEG_RADII = [0.098, 0.092, 0.082, 0.068, 0.056, 0.060, 0.050, 0.037, 0.028]


def build_leg(side: str, coll, material) -> bpy.types.Object:
    pts = [Vector(p) for p in LEG_PATHS[side]]
    path = geo.catmull_rom(pts, samples_per_span=5)
    radii = geo.resample_radii(LEG_RADII, len(path))
    verts, faces = geo.tube(path, radii, n=28, squash=0.96)
    obj = geo.new_object(f"Body_Leg_{side}", verts, faces, coll, material=material)
    sgn = -1.0 if side == "R" else 1.0
    geo.displace_mesh(
        obj,
        [
            # calf muscle on the back
            geo.Falloff((sgn * 0.073, 0.050, 0.345), (0.030, 0.030, 0.075), 0.008, None),
            # knee cap
            geo.Falloff((sgn * 0.077, -0.050, 0.472), (0.024, 0.024, 0.030), 0.004, None),
            # shin flattening
            geo.Falloff((sgn * 0.072, -0.044, 0.300), (0.018, 0.024, 0.070), -0.003, None),
        ],
    )
    geo.smooth_vertices(obj, iterations=1, factor=0.3)
    geo.add_subsurf(obj, 1, render_levels=2)
    return obj


def build_foot(side: str, coll, material) -> bpy.types.Object:
    """Foot with arch, ankle, toes. Built along -Y with a flat sole."""
    ankle_x = -0.068 if side == "R" else 0.068
    # sections along the foot: (y, half_width, height_above_sole, z_offset)
    sections = [
        (0.052, 0.028, 0.070),   # heel back
        (0.028, 0.032, 0.082),
        (0.000, 0.034, 0.078),   # under ankle
        (-0.030, 0.036, 0.062),
        (-0.060, 0.039, 0.048),  # arch
        (-0.090, 0.043, 0.038),  # ball
        (-0.118, 0.043, 0.032),
        (-0.145, 0.039, 0.026),  # toes
        (-0.168, 0.030, 0.020),
        (-0.180, 0.018, 0.014),  # toe tips
    ]
    rings = []
    for (y, hw, h) in sections:
        pts = []
        for k in range(24):
            th = geo.TAU * k / 24
            # ellipse in X/Z, flattened at the sole using a boxy exponent
            x = hw * math.copysign(abs(math.cos(th)) ** (2 / 2.8), math.cos(th))
            zc = math.copysign(abs(math.sin(th)) ** (2 / 2.8), math.sin(th))
            z = (h * 0.5) + zc * (h * 0.5)
            pts.append(Vector((x, y, z)))
        rings.append(pts)
    verts, faces = geo.loft(rings, cap_start=True, cap_end=True)
    # place at the ankle, sole resting on Z=0
    verts = [[v[0] + ankle_x, v[1], v[2] + 0.004] for v in verts]
    obj = geo.new_object(f"Body_Foot_{side}", verts, faces, coll, material=material)

    # ankle bone, heel volume, toe definition
    sgn = -1.0 if side == "R" else 1.0
    geo.displace_mesh(
        obj,
        [
            geo.Falloff((ankle_x + sgn * 0.026, -0.004, 0.062), (0.014, 0.020, 0.020), 0.004, None),
            geo.Falloff((ankle_x - sgn * 0.006, -0.004, 0.058), (0.014, 0.020, 0.018), 0.003, None),
            geo.Falloff((ankle_x, 0.042, 0.030), (0.024, 0.020, 0.024), 0.004, None),
            # ball of foot padding
            geo.Falloff((ankle_x, -0.095, 0.032), (0.040, 0.030, 0.016), 0.003, None),
            # toe separations
            geo.Falloff((ankle_x + 0.016, -0.168, 0.018), (0.003, 0.022, 0.010), -0.004, None),
            geo.Falloff((ankle_x - 0.014, -0.166, 0.018), (0.003, 0.022, 0.010), -0.004, None),
        ],
    )
    geo.smooth_vertices(obj, iterations=1, factor=0.3)
    geo.add_subsurf(obj, 1, render_levels=2)
    return obj


# ---------------------------------------------------------------------------
# Assembled body
# ---------------------------------------------------------------------------


def build_body(coll, skin) -> dict[str, bpy.types.Object]:
    """Create torso, arms, legs and feet (head/hands are built separately)."""
    parts: dict[str, bpy.types.Object] = {}
    parts["torso"] = build_torso(coll, skin)
    parts["arm_R"] = build_arm("R", coll, skin)
    parts["arm_L"] = build_arm("L", coll, skin)
    parts["leg_R"] = build_leg("R", coll, skin)
    parts["leg_L"] = build_leg("L", coll, skin)
    parts["foot_R"] = build_foot("R", coll, skin)
    parts["foot_L"] = build_foot("L", coll, skin)
    return parts
