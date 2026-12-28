# Production Notes — Greek Queen

Chronological record of what was attempted, what broke, how it was diagnosed and
what remains. Written during the build, not reconstructed afterwards.

## 1. Environment findings (blocking, resolved)

| Problem | Diagnosis | Resolution |
| :--- | :--- | :--- |
| No Blender installed | `which blender` empty | Installed `bpy==4.5.18` (Blender as a Python module) into `.venv` |
| `import bpy` → `ImportError: libXrender.so.1` | Container lacks X11/GL libs; Debian mirrors unreachable | Generated stub `.so` files; a loop parsed the loader's `undefined symbol:` errors and rebuilt stubs until import succeeded (48 symbols) |
| EEVEE render → process aborted, no output, silent | No GPU / no EGL context | Renderer switched to **Cycles CPU** everywhere; EEVEE is not used |
| `displace_mesh` had no visible effect for most blobs | `mesh.vertices[i].normal` returns zero-length normals on a mesh built with `from_pydata` before normals are computed | `displace_mesh` now works on a bmesh copy with `normal_update()` |
| Anatomy blobs pushed the *wrong way* | `sphere_grid` face winding produced inward normals | `new_object` and `displace_mesh` now run `bmesh.ops.recalc_face_normals`; this alone changed the whole character (sockets recessed, bust read as volume) |
| Close-up renders showed stair-stepped patches and a hard vertical seam | Image normal maps sampled in a fallback coordinate space (no UVs) | Skin/cloth/velvet switched to procedural bump; only brushed metal keeps an image map |

**Lesson recorded:** every one of these looked like "the model is bad" before it
was diagnosed. Renders alone would have led to re-sculpting instead of fixing
the cause; the numeric probes (surface depth queries, bbox dumps, normal dumps)
found each one.

## 2. Iteration history (modelling)

1. **Blockout v1** — torso loft + sphere head. Revealed: flat shading artifacts,
   arms detached from the shoulders, egg-shaped skull, eyelids flaring forward.
2. **Head v2** — resolved winding bug; orbital sockets finally read as cavities;
   eyelids rebuilt as spherical annuli parametrised by polar angle.
3. **Eyes v2** — iris/pupil rebuilt as separate spherical caps because a
   face-material classification produced a square pupil.
4. **Body v2** — neck merged into the torso loft (one continuous surface),
   shoulders widened, arms started inside the shoulder mass, legs brought closer.
5. **Hair v2** — replaced "spaghetti from the scalp" with a hair mass derived by
   offsetting the actual skull mesh along its normals, plus surface-projected
   strands, a chignon and a hair fall.
6. **Cloth layering** — bust was poking through the bodice (skin visible as
   "torn" patches). Bodice offset ramped from 10 mm at the waist to 34 mm through
   the bust; skirt offset raised to 30 mm at the hips so the glutes cannot break
   through. QA overlap probe went 1 344 → **0** overlapping face pairs.
7. **Cape** — originally a wide cone wrapping the arms (190 overlapping pairs
   with the left arm). Narrowed to ±43° about the back, pushed 64 mm behind the
   body, and the arm overlap dropped to 0.
8. **Diadem** — sat too low (over the brows) and read like a hat brim; raised to
   Z = 1.696 m, band height cut to 21 mm, plaque shortened, sapphire 15.5 mm.
9. **Hair rendered as translucent plastic** (the single worst defect). Cause: the
   hair *mass* is a closed mesh shell, and a Principled **Hair** BSDF shades
   every point as if it were a fibre, so the shell looked like clear plastic and
   the scalp showed through. Fix: split into `M_Hair` (surface BSDF, anisotropic
   0.72, Wave-bump comb grooves) for the mass and `M_Hair_Strands` (hair BSDF)
   for the fibre meshes. After the split the mass read as a cream "wimple" over
   the cheeks; the hairline fade was then changed so that outside the mask the
   shell is pushed *inside* the skull (negative offset) instead of thinning to a
   skin-tight film, and the skull mesh was raised to 200 × 132 so the remaining
   intersection is sub-millimetre.
10. **Silent regression from an inserted block.** While replacing the hair
    material I left a stale `mats["hair"] = mat` line after the new strand
    material, which re-pointed the mass at the strand shader; the next render
    looked *identical* to the previous one and the change appeared to have been
    ignored. Always re-open the saved file and print `object.material_slots` and
    the BSDF parameters after a shading change — the render alone did not reveal
    it.

11. **Full-body framing was never inspected until late** — every iteration had
    been judged on face close-ups, so the dress read as a white bell and the belt
    and sash were completely buried under the overfold in body shots. Lesson:
    inspect *every* camera, not the one being worked on.
12. **Cloth/fabric "skin blotches"** — after re-profiling the skirt the waist
    offset fell below the torso's blob displacement again; the QA overlap probe
    (78 pairs) caught it immediately and the offset was restored.
13. **Reference arrived mid-build** — long loose hair, blue sash and gold cape
    trim were added at that point (see `FINAL_CHARACTER_REPORT.md` §2b).

## 3. Quality gates used

* `scripts/quality_check.py` — 22 automated checks: proportions vs. the anatomy
  sheet, bilateral and paired symmetry, topology/manifold stats, BVH
  interpenetration probes, camera/light/material inventory, render inventory.
* Eye-level visual review of every camera view, then correction, then re-render.
* Renders were never accepted as proof of correctness on their own: the QA
  report is generated from the saved `.blend`, so it describes the file that
  ships, not a transient session state.

14. **All seven texture maps were blank.** Caught in the final delivery audit by
    loading each PNG back and measuring pixel variance: every map was a uniform
    0.000 (3.6 KB). Two independent bugs: (a) `Image.save()` wrote an empty
    buffer for images created with `bpy.data.images.new()`, and (b) normal
    vectors in [-1, 1] were written raw to an 8-bit PNG, clamping all negative
    components to black. Replaced with a dependency-free PNG encoder that
    encodes normals as `n*0.5+0.5`; maps now measure σ 0.13–0.24 and 180–290 KB.
    **Lesson: byte size is not proof of content — read the pixels back.**

15. **Back view rendered pure black.** The cyclorama was a flat wall behind the
    subject; the back camera (azimuth 180 deg) therefore sat outside it. Rebuilt
    the sweep as a 360-degree revolved bowl, so all eight angles share the same
    background.
16. **Body cameras cropped the feet.** 85 mm at 3.6 m covers only ~1.52 m
    vertically on a 700x1040 frame, so the very feet the brief asks for were
    outside the frame. Cameras moved to 4.55 m (~1.93 m coverage) and the hem
    lifted to ankle height so the feet are visible.
17. **Contact sheet was built only from the current run** and left dead cells.
    It now gathers all ten delivered views in camera order (`--contact-only`).
18. **Plinth rendered as a black disc** after the cyclorama change (coplanar with
    the new floor and fully shadowed). Removed; the character stands on the
    studio floor.

## 4. Known limitations (honest)

1. **Face is a procedural sculpt, not a hand-sculpted AAA head.** The skull,
   sockets, nose, lips and jaw are shaped by analytic falloff fields. It has
   correct proportions and continuous form, but no pore-level sculpt detail, no
   wrinkle maps and no likeness. It is a strong stylised/realistic *base mesh*.
2. **Hair is stylised.** A grooved mass plus 1 100 fine strands and a
   chignon. There is no clumping, frizz, flyaway or per-strand grooming control,
   and strands are not simulated. At extreme close-up the hairline still shows a
   fine sawtooth where the mass dives under the scalp; it is hidden under the
   diadem at the front but visible in `CAM_Face_45L` if you look for it.
3. **Garments are modelled and pleated, not simulated.** No cloth solve, so
   folds are procedural and do not react to the body.
4. **No UV layout.** Texturing is object-space/procedural. A UV pass is required
   before hand-painted maps, baking or most game pipelines.
5. **No armature/rig and no skin weights.** The character is a static posed
   mesh; the right hand is modelled in a grip pose.
6. **Hands and ears are simplified.** Fingers have three phalanges and a proper
   curl, but nail beds, knuckle creases and palm creases are absent. Ears have
   helix, concha, tragus and lobe but no fine cartilage detail.
7. **Separate body parts, not a single watertight body.** Limbs meet the torso by
   overlap (hidden under the chiton/cape). A voxel-remesh + retopo union is the
   next step for deformation work.
8. **Renders are CPU Cycles at 32 spp with OIDN** at 700–780 px. Clean, but not
   a poster-resolution beauty render; a GPU pass at 512+ spp would be needed for
   print.
9. **No cloth/hair simulation, no sculpt-mode brushes** — the sandbox has no
   interactive Blender, so everything is script-driven.
10. **Cape reads salmon rather than crimson** in the front-lit views even after
    deepening the base colour; a proper fix needs a darker flock/velvet shader
    and a lower key-to-cape angle.
11. **The back view is dominated by the cape** and shows very little anatomy,
    which is correct for the costume but means the back is not a useful
    anatomical inspection view.

## 5. Reproducing

```bash
bash scripts/bootstrap_blender.sh                     # env (bpy + headless shims)
python scripts/character_creation.py                  # rebuild character + studio
python scripts/render_pipeline.py --preset inspection # 10 inspection views
python scripts/quality_check.py                       # regenerate QA report
python scripts/export_assets.py                       # glTF / OBJ / optimised blend
```

Deterministic seeds are fixed in `grooming.build_all` (seed 7) and
`textures.generate_all`, so rebuilds are byte-comparable in layout.
