"""Developer scratch preview: body + head only, 3 fast renders.

Used during modelling iteration to judge silhouette and facial structure
before hair/clothing/regalia are added. Not part of the delivery pipeline.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from mathutils import Vector

from gq_lib import anatomy_body, anatomy_head, geo, materials, staging, textures

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main():
    clear()
    sc = bpy.context.scene
    coll_char = geo.ensure_collection("GQ_Character")
    coll_studio = geo.ensure_collection("GQ_Studio")

    tex = textures.generate_all(os.path.join(ROOT, "textures"), size=256, verbose=True)
    mats = materials.build_all(tex)

    anatomy_body.build_body(coll_char, mats["skin"])
    head = anatomy_head.build_head(coll_char, mats["face"])
    anatomy_head.build_eyeballs(coll_char, mats["sclera"], mats["iris"], mats["pupil"])
    anatomy_head.build_eyelids(coll_char, mats["skin"])
    anatomy_head.build_ear("L", coll_char, mats["skin"])
    anatomy_head.build_ear("R", coll_char, mats["skin"])

    staging.setup_world()
    staging.build_cyclorama(coll_studio, mats["backdrop"])
    staging.build_plinth(coll_studio, mats["marble"])
    staging.build_lights(coll_studio)
    face_target = Vector((0, -0.01, 1.607))
    body_target = Vector((0, 0, 0.95))
    cams = staging.build_cameras(coll_studio, face_target, body_target)
    staging.setup_render(samples=32, res_x=600, res_y=900)
    geo.tune_shading(bpy.data.objects)

    outdir = os.path.join(ROOT, "renders", "contact")
    os.makedirs(outdir, exist_ok=True)
    for cam_name, res in (("CAM_Body_Front", (600, 900)),
                          ("CAM_Face_Front_Closeup", (620, 620)),
                          ("CAM_Face_Profile_L", (620, 620))):
        sc.camera = cams[cam_name]
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(outdir, f"dev_{cam_name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath, flush=True)


main()
