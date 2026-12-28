"""Scene setup entry point — world, cyclorama, plinth and the 5-light studio rig.

    python scripts/scene_setup.py --blend blender/Greek_Queen_Final.blend [--save]

Rebuilds only the studio half of the scene, leaving all character geometry
untouched. Used by `character_creation.py` (which shares the same library code).
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from mathutils import Vector

from gq_lib import materials, staging, textures

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def studio_collection() -> bpy.types.Collection:
    coll = bpy.data.collections.get("GQ_Studio")
    if coll is None:
        coll = bpy.data.collections.new("GQ_Studio")
        bpy.context.scene.collection.children.link(coll)
    return coll


def build(mat=None, clear: bool = True) -> dict:
    if mat is None:
        tex = textures.generate_all(os.path.join(ROOT, "textures"), verbose=False)
        mat = materials.build_all(tex)

    coll = studio_collection()
    if clear:
        for obj in list(coll.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)

    staging.setup_world()
    staging.build_cyclorama(coll, mat["backdrop"])
    staging.build_plinth(coll, mat["marble"])
    lights = staging.build_lights(coll)
    cams = staging.build_cameras(
        coll, Vector((0.0, -0.012, 1.612)), Vector((0.0, 0.0, 0.95))
    )
    staging.setup_render(samples=64, res_x=1000, res_y=1400)
    bpy.context.scene.camera = cams["CAM_Presentation"]
    print(f"[scene_setup] world + cyclorama + plinth + {len(lights)} lights + "
          f"{len(cams)} cameras", flush=True)
    return {"lights": lights, "cameras": cams, "materials": mat}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args(argv)

    if os.path.exists(args.blend):
        bpy.ops.wm.open_mainfile(filepath=args.blend)

    build()

    if args.save:
        bpy.ops.wm.save_mainfile(filepath=args.blend, compress=True)
        print(f"[scene_setup] saved {args.blend}", flush=True)


if __name__ == "__main__":
    main()
