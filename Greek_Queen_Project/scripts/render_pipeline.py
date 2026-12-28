"""Render pipeline: inspection views, presentation stills and contact sheets.

Presets
-------
preview     fast, low sample renders for artwork iteration
inspection  all ten cameras at review resolution
final       presentation-quality renders, denoised, higher sample count

Usage:
    python render_pipeline.py --blend ../blender/Greek_Queen_Final.blend --preset preview
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

PRESETS = {
    "preview": {"samples": 16, "face": (480, 480), "body": (460, 660), "pres": (520, 680)},
    "inspection": {"samples": 32, "face": (760, 760), "body": (700, 1040), "pres": (780, 1040)},
    "final": {"samples": 160, "face": (1400, 1400), "body": (1200, 1750), "pres": (1400, 1800)},
}

# camera -> output subfolder
CAMERA_DIRS = {
    "CAM_Face_Front_Closeup": "face",
    "CAM_Face_45L": "face",
    "CAM_Face_45R": "face",
    "CAM_Face_Profile_L": "profiles",
    "CAM_Face_Profile_R": "profiles",
    "CAM_Body_Front": "full_body",
    "CAM_Body_ThreeQuarter": "three_quarter",
    "CAM_Body_Side": "profiles",
    "CAM_Body_Back": "full_body",
    "CAM_Presentation": "final",
}


def _settings_for(name: str, preset: dict) -> tuple[int, int]:
    if name.startswith("CAM_Face"):
        return preset["face"]
    if name == "CAM_Presentation":
        return preset["pres"]
    return preset["body"]


def render_views(preset_name: str, cameras: list[str] | None, out_root: str,
                 verbose: bool = True) -> list[str]:
    preset = PRESETS[preset_name]
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = preset["samples"]
    sc.cycles.use_denoising = True
    if preset_name == "preview":
        sc.cycles.adaptive_threshold = 0.05
    else:
        sc.cycles.adaptive_threshold = 0.02

    names = cameras or list(CAMERA_DIRS.keys())
    written = []
    for name in names:
        cam = bpy.data.objects.get(name)
        if cam is None:
            print(f"[render] MISSING camera {name}", flush=True)
            continue
        sc.camera = cam
        rx, ry = _settings_for(name, preset)
        sc.render.resolution_x, sc.render.resolution_y = rx, ry
        # the close-up frames are filled by lit skin, so the same rig over-exposes
        # them; a half-stop pull keeps the face views comparable to the body ones
        sc.view_settings.exposure = -0.9 if name.startswith("CAM_Face") else 0.0
        sub = CAMERA_DIRS.get(name, "final")
        outdir = os.path.join(out_root, sub)
        os.makedirs(outdir, exist_ok=True)
        path = os.path.join(outdir, f"{name}.png")
        sc.render.filepath = path
        if verbose:
            print(f"[render] {name} -> {path} ({rx}x{ry}, {preset['samples']} spp)", flush=True)
        bpy.ops.render.render(write_still=True)
        written.append(path)
    return written


def all_render_paths() -> list[str]:
    """Every delivered view, in camera order, for a complete contact sheet."""
    order = ["CAM_Face_Front_Closeup", "CAM_Face_45L", "CAM_Face_45R",
             "CAM_Face_Profile_L", "CAM_Face_Profile_R", "CAM_Body_Front",
             "CAM_Body_ThreeQuarter", "CAM_Body_Side", "CAM_Body_Back",
             "CAM_Presentation"]
    out = []
    for name in order:
        for sub in ("face", "profiles", "full_body", "three_quarter", "final"):
            p = os.path.join(ROOT, "renders", sub, name + ".png")
            if os.path.exists(p):
                out.append(p)
                break
    return out


def contact_sheet(paths: list[str], out_path: str, cols: int = 5, cell: int = 340) -> str | None:
    """Composite renders into one sheet using Blender's image API + numpy."""
    if not paths:
        return None
    rows = math.ceil(len(paths) / cols)
    sheet = np.full((rows * cell, cols * cell, 4), 0.06, dtype=np.float32)
    sheet[..., 3] = 1.0
    for i, p in enumerate(paths):
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        scale = max(1, math.ceil(max(w, h) / cell))
        arr = arr[::scale, ::scale]
        ah, aw = arr.shape[0], arr.shape[1]
        r, c = divmod(i, cols)
        y0 = (rows - 1 - r) * cell
        sheet[y0:y0 + ah, c * cell:c * cell + aw] = arr[: min(ah, cell), : min(aw, cell)]
        bpy.data.images.remove(img)
    out = bpy.data.images.new("contact", width=cols * cell, height=rows * cell, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = out_path
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)
    return out_path


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "blender", "Greek_Queen_Final.blend"))
    ap.add_argument("--preset", default="inspection", choices=list(PRESETS))
    ap.add_argument("--cameras", nargs="*", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--contact-only", action="store_true",
                    help="rebuild the contact sheet from every rendered view and exit")
    ap.add_argument("--tags", nargs="*", default=None, help="subfolder tag, e.g. iteration labels")
    args = ap.parse_args(argv)

    if args.contact_only:
        paths = all_render_paths()
        sheet = contact_sheet(paths, os.path.join(ROOT, "renders", "contact", "contact_sheet.png"),
                             cols=5, cell=340)
        print(f"[render] contact sheet from {len(paths)} views -> {sheet}", flush=True)
        return

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    tag = ("_" + "_".join(args.tags)) if args.tags else ""
    out_root = args.out or os.path.join(ROOT, "renders" + tag)
    paths = render_views(args.preset, args.cameras, out_root)
    sheet = contact_sheet(paths, os.path.join(ROOT, "renders", "contact", f"contact_sheet{tag}.png"))
    print(f"[render] wrote {len(paths)} images; contact sheet: {sheet}", flush=True)


if __name__ == "__main__":
    main()
