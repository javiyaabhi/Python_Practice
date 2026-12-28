"""Build the complete Greek Queen character from the procedural module library.

Usage (inside Blender or the bpy module):
    python character_creation.py --out ../blender/Greek_Queen_Final.blend

Stages map to the production phases: body → head/face → hands/feet → grooming →
garments → regalia → material assignment → collection organisation.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from mathutils import Vector

from gq_lib import (
    anatomy_body,
    anatomy_head,
    garments,
    geo,
    grooming,
    materials,
    regalia,
    staging,
    textures,
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# hand placement: the right hand grips the sceptre, the left hangs relaxed
WRIST = {
    "R": Vector((-0.200, 0.032, 0.906)),
    "L": Vector((0.200, 0.032, 0.906)),
}
HAND_DOWN = Vector((0.09, 0.03, -0.995)).normalized()
PALM_DIR = {
    "R": Vector((-0.94, -0.34, 0.0)).normalized(),
    "L": Vector((-0.94, -0.34, 0.0)).normalized(),
}
GRIP_OFFSET = (HAND_DOWN * 0.055 + PALM_DIR["R"] * 0.021)
SCEPTRE_AXIS = WRIST["R"] + GRIP_OFFSET


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "METERS"


def build_character(texture_dir: str | None = None, verbose: bool = True):
    """Create every object of the character and return (collections, materials)."""
    texture_dir = texture_dir or os.path.join(ROOT, "textures")

    coll_char = geo.ensure_collection("GQ_Character")
    coll_face = geo.ensure_collection("GQ_Character_Face", coll_char)
    coll_hair = geo.ensure_collection("GQ_Hair", coll_char)
    coll_cloth = geo.ensure_collection("GQ_Clothing", coll_char)
    coll_reg = geo.ensure_collection("GQ_Regalia", coll_char)
    coll_studio = geo.ensure_collection("GQ_Studio")

    tex = textures.generate_all(texture_dir)
    mats = materials.build_all(tex)
    if verbose:
        print("[build] materials ready", flush=True)

    objs: dict[str, object] = {}
    # ---- body -----------------------------------------------------------
    objs.update(anatomy_body.build_body(coll_char, mats["skin"]))
    objs["hand_R"] = anatomy_body.build_hand(
        "R", coll_char, mats["skin"], WRIST["R"], HAND_DOWN, PALM_DIR["R"], grip=1.0
    )
    objs["hand_L"] = anatomy_body.build_hand(
        "L", coll_char, mats["skin"], WRIST["L"], HAND_DOWN, PALM_DIR["L"], grip=0.12
    )
    if verbose:
        print("[build] body complete", flush=True)

    # ---- head & face ----------------------------------------------------
    objs["head"] = anatomy_head.build_head(coll_face, mats["face"])
    objs["eyes"] = anatomy_head.build_eyeballs(coll_face, mats["sclera"], mats["iris"], mats["pupil"])
    objs["eyelids"] = anatomy_head.build_eyelids(coll_face, mats["skin"])
    objs["ear_R"] = anatomy_head.build_ear("R", coll_face, mats["skin"])
    objs["ear_L"] = anatomy_head.build_ear("L", coll_face, mats["skin"])
    if verbose:
        print("[build] head complete", flush=True)

    # ---- hair -----------------------------------------------------------
    objs.update(grooming.build_all(coll_hair, mats, objs["head"]))
    if verbose:
        print("[build] grooming complete", flush=True)

    # ---- clothing -------------------------------------------------------
    objs["chiton"] = garments.build_chiton(coll_cloth, mats["fabric_white"])
    objs["apoptygma"] = garments.build_apoptygma(coll_cloth, mats["fabric_white"])
    objs["straps"] = garments.build_straps(coll_cloth, mats["fabric_white"])
    objs["belt"] = garments.build_belt(coll_cloth, mats["gold"])
    sash_parts = garments.build_sash(coll_cloth, mats["sash"], mats["gold"])
    objs["sash"] = sash_parts["sash"]
    objs["sash_tail"] = sash_parts["tail"]
    cape_parts = garments.build_cape(coll_cloth, mats["cape"], mats["gold"])
    objs.update(cape_parts)
    if verbose:
        print("[build] clothing complete", flush=True)

    # ---- regalia --------------------------------------------------------
    objs.update(regalia.build_diadem(coll_reg, mats["gold"], mats["sapphire"], mats["emerald"]))
    objs.update(regalia.build_belt_gem(coll_reg, mats["gold"], mats["sapphire"]))
    objs.update(
        regalia.build_sceptre(coll_reg, mats["sceptre_metal"], mats["sceptre_gem"],
                              axis_x=SCEPTRE_AXIS.x, axis_y=SCEPTRE_AXIS.y)
    )
    if verbose:
        print("[build] regalia complete", flush=True)

    geo.tune_shading(bpy.data.objects)
    return {
        "collections": {
            "character": coll_char,
            "face": coll_face,
            "hair": coll_hair,
            "clothing": coll_cloth,
            "regalia": coll_reg,
            "studio": coll_studio,
        },
        "objects": objs,
        "materials": mats,
        "textures": tex,
    }


def build_studio(ctx) -> None:
    coll = ctx["collections"]["studio"]
    mats = ctx["materials"]
    staging.setup_world()
    staging.build_cyclorama(coll, mats["backdrop"])
    # no plinth: it was coplanar with the cyclorama floor and read as a black disc
    staging.build_lights(coll)
    face_target = Vector((0.0, -0.012, 1.612))
    body_target = Vector((0.0, 0.0, 0.88))
    cams = staging.build_cameras(coll, face_target, body_target)
    staging.setup_render(samples=64, res_x=1000, res_y=1400)
    bpy.context.scene.camera = cams["CAM_Presentation"]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    args = ap.parse_args(argv)

    reset_scene()
    ctx = build_character()
    build_studio(ctx)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=args.out, compress=True)
    print(f"[build] saved {args.out}", flush=True)


if __name__ == "__main__":
    main()
