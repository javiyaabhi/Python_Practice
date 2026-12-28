# Material Report — Greek Queen

Nine production materials were required and all nine are delivered, plus a
dedicated face shader, a separate strand-fibre shader, three eye shaders, a
brow/lash keratin shader and two studio materials (17 in total). All are physically based Principled BSDF
setups (hair uses Blender's Principled Hair BSDF), authored in
`scripts/gq_lib/materials.py` and verified by `scripts/quality_check.py`,
which reads the parameters back out of the saved `.blend`.

## 1. Required materials (verified values from the saved file)

| # | Material | Base colour (linear) | Metallic | Roughness | Transmission | SSS | Notes |
| :-- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `M_Skin` | (0.520, 0.330, 0.262) | 0.0 | 0.46 | – | 0.14 | SSS radius (4.2, 1.8, 1.1) mm at real scale, two-layer procedural pore/follicle bump, coat 0.03 |
| 2 | `M_Hair` | old gold, noise ramp 0.110→0.265 | 0.0 | 0.42 | – | – | **Principled** with anisotropic 0.72, sheen 0.10 and a Wave-driven comb-groove bump. Used on the hair mass, fall, chignon and face locks. |
| 2b | `M_Hair_Strands` | melanin 0.30 | – | 0.42 | – | – | Principled **Hair** BSDF (radial roughness 0.55, random roughness 0.40) for the 1 100 fibre meshes only |
| 3 | `M_Gold` | (0.944, 0.700, 0.290) | 1.0 | 0.16 | – | – | Anisotropy 0.35, brushed micro-normal from `textures/metals/gold_brushed_normal.png` |
| 4 | `M_Sapphire` | (0.020, 0.075, 0.330) | 0.0 | 0.035 | 1.0 | – | IOR 1.77, coat 0.25 / roughness 0.03 |
| 5 | `M_Emerald` | (0.012, 0.190, 0.062) | 0.0 | 0.045 | 1.0 | – | IOR 1.58, coat 0.20 |
| 6 | `M_Fabric_White` | (0.845, 0.838, 0.820) | 0.0 | 0.62 | – | – | Sheen 0.45, procedural Wave+Noise weave bump (alias-free) |
| 7 | `M_Cape_Crimson` | (0.245, 0.020, 0.030) | 0.0 | 0.58 | – | – | Sheen 0.55 with warm tint, procedural velvet bump |
| 8 | `M_Sceptre_Metal` | (0.930, 0.735, 0.360) | 1.0 | 0.22 | – | – | Slightly warmer and rougher than the crown gold, separate material as required |
| 9 | `M_Sceptre_Gem` | (0.030, 0.110, 0.420) | 0.0 | 0.030 | 1.0 | – | IOR 1.77, coat 0.30 |

## 2. Supporting shaders

| Material | Purpose | Key settings |
| :--- | :--- | :--- |
| `M_Skin_Face` | Skin ↔ lip blend on the head | `lip_mask` float attribute drives a Mix Colour (to 0.300, 0.080, 0.075), roughness 0.46 → 0.26, SSS 0.14 → 0.30 |
| `M_Lips` | Standalone lip surface shader | base (0.352, 0.118, 0.104), roughness 0.30, SSS 0.22 |
| `M_Eye_Sclera` | Eyeball white | base (0.585, 0.560, 0.535), roughness 0.30, coat 0.60 |
| `M_Eye_Iris` | Light-blue iris with radial fibre bump | base (0.130, 0.360, 0.560), coat 0.85 with roughness 0.005 |
| `M_Eye_Pupil` | Pupil | base (0.008, 0.008, 0.010), fully coated |
| `M_BrowLash` | Brows and lashes | dark keratin (0.088, 0.052, 0.028), roughness 0.42 |
| `M_Backdrop` | Cyclorama | neutral grey 0.135, roughness 0.85 |
| `M_Marble` | Presentation plinth | warm grey, roughness 0.28, procedural veining bump |

## 3. Texture assets (`textures/`)

Maps are **synthesised from scratch** by `scripts/gq_lib/textures.py`
(multi-octave value noise + Worley cell edges, deterministic seeds). No external
or licensed image was downloaded.

| File | Size | File size | Measured σ | Use |
| :--- | :--- | :--- | :--- | :--- |
| `skin/skin_pores_normal.png` | 512² | 274 KB | 0.236 | pore/crease normal (external workflows) |
| `skin/skin_tone_variation.png` | 512² | 279 KB | 0.183 | mottling / subsurface breakup |
| `hair/hair_strands_normal.png` | 512² | 250 KB | 0.236 | strand direction |
| `clothing/linen_weave_normal.png` | 512² | 286 KB | 0.242 | weave |
| `clothing/velvet_normal.png` | 512² | 258 KB | 0.236 | velvet nap |
| `metals/gold_brushed_normal.png` | 512² | 191 KB | 0.236 | brushed gold micro-normal (**in use** by `M_Gold`) |
| `gemstones/gem_inclusions.png` | 512² | 181 KB | 0.133 | inclusion noise |

**Bug found and fixed during delivery QA:** the first generated maps were
*completely blank* (every pixel 0.000, 3.6 KB files). Two causes: `Image.save()`
silently wrote an empty buffer for images made with
`bpy.data.images.new()` + `pixels.foreach_set()` in this headless build, and the
normal vectors were being written raw in [-1, 1] instead of being encoded as
`n*0.5+0.5`, so every negative component clamped to black. Maps are now encoded
by a small dependency-free PNG writer and verified by reading them back
(`mean 0.667, σ 0.24` for normals, which is the correct encoding of a mostly
+Z-facing normal map).

**Important shading decision.** The meshes are generated procedurally and carry
no UV layers, so image-space normal maps projected in object space aliased badly
at close range (visible stair-stepping and moiré). Skin, cloth and velvet
therefore use procedurally generated bump (analytically filtered by Cycles),
while the image maps remain available in `textures/` for pipelines that do wrap
UVs. The image maps are still used where the detail is high-frequency and the
surface is small (brushed metal).

### Why hair needed two shaders

The first version used one Hair BSDF for everything. On a *mesh surface* a hair
BSDF shades every point as if it were a fibre, so the closed hair mass rendered
as translucent plastic and the scalp showed through — a white "veil" over the
cheeks. Splitting it fixed the read: the mass uses a normal surface BSDF with
strong anisotropy (comb direction) and a wave bump; only the actual fibre meshes
keep the hair BSDF.

## 4. Colour management

AgX view transform, "AgX - Medium High Contrast" look, exposure 0.0. The
studio lighting rig is fixed in world space (key 420 W, fill 90 W, rim 300 W,
kick 70 W, top 130 W, world 0.30) so every camera view is lit identically and
iterations can be compared frame-to-frame.
