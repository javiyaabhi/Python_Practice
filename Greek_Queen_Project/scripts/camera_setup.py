"""Camera setup entry point — builds the ten named inspection cameras.

    python scripts/camera_setup.py [--blend ...] [--save]

Cameras: 3 face front/45s at 100 mm, 2 face profiles at 100 mm, 4 body views at
85 mm, 1 presentation camera at 70 mm with depth of field enabled.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from mathutils import Vector

from gq_lib import staging

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def build() -> dict:
    coll = bpy.data.collections.get("GQ_Studio")
    if coll is None:
        coll = bpy.data.collections.new("GQ_Studio")
        bpy.context.scene.collection.children.link(coll)
    for obj in list(coll.all_objects):
        if obj.type == "CAMERA":
            bpy.data.objects.remove(obj, do_unlink=True)

    cams = staging.build_cameras(
        coll, Vector((0.0, -0.012, 1.612)), Vector((0.0, 0.0, 0.95))
    )
    for name, cam in sorted(cams.items()):
        print(f"[camera_setup] {name:26s} {cam.data.lens:5.1f} mm", flush=True)
    return cams


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--active", default="CAM_Presentation")
    args = ap.parse_args(argv)

    if os.path.exists(args.blend):
        bpy.ops.wm.open_mainfile(filepath=args.blend)

    cams = build()
    bpy.context.scene.camera = cams.get(args.active) or next(iter(cams.values()))

    if args.save:
        bpy.ops.wm.save_mainfile(filepath=args.blend, compress=True)
        print(f"[camera_setup] saved {args.blend}", flush=True)


if __name__ == "__main__":
    main()
