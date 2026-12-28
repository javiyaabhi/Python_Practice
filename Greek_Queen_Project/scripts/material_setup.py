"""Material setup entry point.

Regenerates the nine production materials (plus supporting shaders) and
re-applies them to the character objects by their canonical names. Useful when
only shading changes and the geometry does not need a rebuild.

    python scripts/material_setup.py --blend blender/Greek_Queen_Final.blend [--save]
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy

from gq_lib import materials, textures

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# object name -> material key
ASSIGNMENTS = {
    "Body_Head": "face", "Body_Torso": "skin", "Body_Ear_L": "skin", "Body_Ear_R": "skin",
    "Eyes": "sclera", "Eyelids": "skin",
    "Hair_Mass": "hair", "Hair_Fall": "hair", "Hair_Strands": "hair",
    "Hair_FaceLocks": "hair", "Hair_Chignon": "hair",
    "Brows": "brow", "Lashes": "brow",
    "Dress_Chiton": "fabric_white", "Dress_Apoptygma": "fabric_white", "Dress_Straps": "fabric_white",
    "Belt_Gold": "gold", "Belt_Sapphire": "sapphire", "Belt_Gem_Setting": "gold",
    "Cape_Crimson": "cape", "Cape_Clasps": "gold",
    "Crown_Band": "gold", "Crown_Plaque": "gold", "Crown_Prongs": "gold",
    "Crown_Beads": "gold", "Crown_Sapphire": "sapphire",
    "Crown_Emerald_L": "emerald", "Crown_Emerald_R": "emerald",
    "Sceptre_Shaft": "sceptre_metal", "Sceptre_Collars": "sceptre_metal",
    "Sceptre_Cup": "sceptre_metal", "Sceptre_Finial": "sceptre_metal",
    "Sceptre_Gem": "sceptre_gem",
}
PREFIXED = {
    "Body_Arm": "skin", "Body_Hand": "skin", "Body_Leg": "skin", "Body_Foot": "skin",
}


def assign(mats: dict) -> int:
    touched = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        key = ASSIGNMENTS.get(obj.name)
        if key is None:
            for prefix, pkey in PREFIXED.items():
                if obj.name.startswith(prefix):
                    key = pkey
                    break
        if key and key in mats:
            obj.data.materials.clear()
            obj.data.materials.append(mats[key])
            touched += 1
    return touched


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args(argv)

    if os.path.exists(args.blend):
        bpy.ops.wm.open_mainfile(filepath=args.blend)

    tex = textures.generate_all(os.path.join(ROOT, "textures"), verbose=False)
    mats = materials.build_all(tex)
    count = assign(mats)
    print(f"[material_setup] {len(mats)} materials built, {count} objects re-bound", flush=True)

    if args.save:
        bpy.ops.wm.save_mainfile(filepath=args.blend, compress=True)
        print(f"[material_setup] saved {args.blend}", flush=True)


if __name__ == "__main__":
    main()
