"""Studio staging: world, cyclorama, lights, cameras and render settings.

The lighting rig is fixed in world space so every camera view shares identical
illumination — a requirement for comparing character iterations.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Euler, Vector

from . import geo

# consistent optics across all inspection cameras
FACE_FOCAL = 100.0
BODY_FOCAL = 85.0
PRES_FOCAL = 70.0

CAMERAS = [
    # name, kind, azimuth (deg, 0 = front, + = character's left), distance, elevation
    ("CAM_Face_Front_Closeup", "face", 0.0, 0.62, 2.0),
    ("CAM_Face_45L", "face", -35.0, 0.62, 2.0),
    ("CAM_Face_45R", "face", 35.0, 0.62, 2.0),
    ("CAM_Face_Profile_L", "face", -90.0, 0.62, 2.0),
    ("CAM_Face_Profile_R", "face", 90.0, 0.62, 2.0),
    ("CAM_Body_Front", "body", 0.0, 4.55, 3.0),
    ("CAM_Body_ThreeQuarter", "body", -35.0, 4.55, 3.0),
    ("CAM_Body_Side", "body", -90.0, 4.55, 3.0),
    ("CAM_Body_Back", "body", 180.0, 4.55, 3.0),
]


def setup_world(strength: float = 0.30) -> None:
    world = bpy.data.worlds.get("GQ_World") or bpy.data.worlds.new("GQ_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.055, 0.058, 0.065, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def build_cyclorama(coll, material) -> bpy.types.Object:
    """Seamless 360-degree floor-to-wall sweep.

    The first version was a flat wall behind the subject, which made the back
    camera (azimuth 180 deg) sit *outside* it and render pure black. The sweep is
    now revolved around the subject, so every one of the eight viewing angles
    sees the same continuous studio background.
    """
    profile = [           # (z, radius)
        (0.000, 0.060),
        (0.000, 2.200),
        (0.000, 4.200),
        (0.030, 5.400),
        (0.400, 6.100),
        (1.300, 6.450),
        (2.800, 6.600),
        (4.600, 6.650),
    ]
    n = 96
    rings = []
    for (z, r) in profile:
        rings.append([
            Vector((math.cos(geo.TAU * k / n) * r, math.sin(geo.TAU * k / n) * r, z))
            for k in range(n)
        ])
    verts, faces = geo.loft(rings, cap_start=False, cap_end=False)
    obj = geo.new_object("Studio_Cyclorama", verts, faces, coll, material=material)
    geo.recalc_normals(obj)
    geo.shade_auto_smooth(obj, 60.0)
    return obj


def build_plinth(coll, material, radius: float = 0.62, height: float = 0.05) -> bpy.types.Object:
    rings = []
    for (r, z) in [(radius, -height), (radius, -0.004), (radius * 0.997, 0.0)]:
        rings.append(geo.ring(Vector((0, 0, z)), r, r, 96, exponent=2.0))
    verts, faces = geo.loft(rings, cap_start=True, cap_end=True)
    obj = geo.new_object("Studio_Plinth", verts, faces, coll, material=material)
    geo.add_bevel(obj, 0.004, segments=2)
    return obj


def _area_light(coll, name, loc, rot, energy, size, color=(1, 1, 1), shape="RECTANGLE",
                size_y=None) -> bpy.types.Object:
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = shape
    data.size = size
    if size_y is not None:
        data.size_y = size_y
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = rot
    coll.objects.link(obj)
    return obj


def _aim(light_obj, target: Vector) -> None:
    direction = target - Vector(light_obj.location)
    light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_lights(coll) -> dict[str, bpy.types.Object]:
    """Key / fill / rim / kick + soft ambient, tuned for skin and metal."""
    lights = {}
    key = _area_light(coll, "LGT_Key", (-1.85, -2.15, 2.35), (0, 0, 0), 420.0, 1.6,
                      color=(1.0, 0.965, 0.915), size_y=1.9)
    _aim(key, Vector((0, 0, 1.25)))
    lights["key"] = key

    fill = _area_light(coll, "LGT_Fill", (2.35, -1.75, 1.35), (0, 0, 0), 90.0, 2.2,
                       color=(0.86, 0.92, 1.0))
    _aim(fill, Vector((0, 0, 1.05)))
    lights["fill"] = fill

    rim = _area_light(coll, "LGT_Rim", (0.55, 2.45, 2.55), (0, 0, 0), 300.0, 1.2,
                      color=(1.0, 0.94, 0.86), size_y=2.4)
    _aim(rim, Vector((0, 0, 1.35)))
    lights["rim"] = rim

    kick = _area_light(coll, "LGT_Kick", (-2.3, 1.7, 0.85), (0, 0, 0), 70.0, 1.0,
                       color=(0.95, 0.93, 1.0))
    _aim(kick, Vector((-0.1, 0, 0.95)))
    lights["kick"] = kick

    # top light: crown / hair highlights
    top = _area_light(coll, "LGT_Top", (0.0, 0.25, 3.15), (0, 0, 0), 130.0, 1.0,
                      color=(1.0, 0.98, 0.95))
    _aim(top, Vector((0, 0, 1.55)))
    lights["top"] = top
    return lights


def _camera(coll, name: str, focal: float) -> bpy.types.Object:
    data = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    data.lens = focal
    data.sensor_fit = "AUTO"
    data.clip_start = 0.05
    data.clip_end = 100.0
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, data)
        coll.objects.link(obj)
    return obj


def point_at(cam, target: Vector, distance: float, azimuth_deg: float, elevation_deg: float) -> None:
    """Place a camera on an orbit around `target` and aim it."""
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    # azimuth 0 = in front of the character (-Y side)
    x = math.sin(az) * math.cos(el) * distance
    y = -math.cos(az) * math.cos(el) * distance
    z = math.sin(el) * distance
    cam.location = Vector((target.x + x, target.y + y, target.z + z))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_cameras(coll, face_target: Vector, body_target: Vector) -> dict[str, bpy.types.Object]:
    cams: dict[str, bpy.types.Object] = {}
    for (name, kind, az, dist, elev) in CAMERAS:
        focal = FACE_FOCAL if kind == "face" else BODY_FOCAL
        cam = _camera(coll, name, focal)
        target = face_target if kind == "face" else body_target
        point_at(cam, target, dist, az, elev)
        cams[name] = cam

    # presentation: three-quarter full body with slight lens compression
    pres = _camera(coll, "CAM_Presentation", PRES_FOCAL)
    point_at(pres, Vector((0, 0, 0.98)), 4.3, -28.0, 7.0)
    pres.data.dof.use_dof = True
    pres.data.dof.focus_distance = 4.3
    pres.data.dof.aperture_fstop = 5.6
    cams["CAM_Presentation"] = pres
    return cams


def setup_render(samples: int = 64, res_x: int = 900, res_y: int = 1400, presentation: bool = False) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
