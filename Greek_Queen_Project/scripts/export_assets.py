"""Export deliverable assets: glTF for interchange, OBJ for the head sculpture,
and a decimated optimisation pass saved as a separate .blend.

Usage:
    python export_assets.py --blend ../blender/Greek_Queen_Final.blend
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CHAR_COLLECTIONS = ("GQ_Character", "GQ_Character_Face", "GQ_Hair", "GQ_Clothing", "GQ_Regalia")


def select_character() -> list[bpy.types.Object]:
    bpy.ops.object.select_all(action="DESELECT")
    objs = []
    for name in CHAR_COLLECTIONS:
        coll = bpy.data.collections.get(name)
        if coll:
            for o in coll.all_objects:
                if o.type == "MESH":
                    o.select_set(True)
                    objs.append(o)
    return objs


def export_glb(path: str) -> bool:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        bpy.ops.export_scene.gltf(
            filepath=path,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_yup=True,
        )
        return os.path.exists(path)
    except Exception as exc:
        print(f"[export] glTF failed: {exc}", flush=True)
        return False


def export_obj(obj_names: list[str], path: str) -> bool:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for name in obj_names:
        o = bpy.data.objects.get(name)
        if o:
            o.select_set(True)
    try:
        bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, export_materials=True)
        return os.path.exists(path)
    except Exception as exc:
        print(f"[export] OBJ failed: {exc}", flush=True)
        return False


def save_optimized(path: str, ratio: float = 0.45) -> bool:
    """Decimate the heaviest meshes into a lighter scene for real-time use."""
    targets = []
    for name in CHAR_COLLECTIONS:
        coll = bpy.data.collections.get(name)
        if not coll:
            continue
        for o in coll.all_objects:
            if o.type == "MESH" and len(o.data.vertices) > 800:
                targets.append(o)
    for o in targets:
        mod = o.modifiers.new("Optimize_Decimate", "DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print(f"[export] optimized scene with {len(targets)} decimated meshes -> {path}", flush=True)
    return os.path.exists(path)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    args = ap.parse_args(argv)

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    select_character()

    results = {}
    results["glb"] = export_glb(os.path.join(ROOT, "models", "character_meshes", "greek_queen_character.glb"))
    results["head_obj"] = export_obj(
        ["Body_Head", "Eyes", "Eyelids", "Body_Ear_L", "Body_Ear_R"],
        os.path.join(ROOT, "models", "character_meshes", "head_sculpt.obj"),
    )
    results["body_obj"] = export_obj(
        ["Body_Torso", "Body_Arm_L", "Body_Arm_R", "Body_Leg_L", "Body_Leg_R",
         "Body_Hand_L", "Body_Hand_R", "Body_Foot_L", "Body_Foot_R"],
        os.path.join(ROOT, "models", "character_meshes", "body_meshes.obj"),
    )
    results["optimized"] = save_optimized(os.path.join(ROOT, "optimized", "Greek_Queen_Optimized.blend"))

    for k, v in results.items():
        print(f"[export] {k}: {'ok' if v else 'FAILED'}", flush=True)


if __name__ == "__main__":
    main()
