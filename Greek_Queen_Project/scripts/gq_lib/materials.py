"""Physically based material library for the Greek Queen.

Nine required production materials (skin, hair, gold, sapphire, emerald,
white fabric, crimson cape, sceptre metal, sceptre gemstone) plus the
supporting eye/lip/backdrop shaders. All values are linear-space; the figure
is modelled in metres so subsurface radii are set to real millimetre scales.
"""

from __future__ import annotations

import bpy


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _principled(name: str) -> tuple[bpy.types.Material, object, object]:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type not in {"OUTPUT_MATERIAL"}:
            nt.nodes.remove(n)
    out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat, nt, bsdf


def _set(bsdf, key: str, value) -> None:
    if key in bsdf.inputs:
        bsdf.inputs[key].default_value = value


def _tex(nt, path: str, location=(-400, -200), non_color: bool = True) -> object:
    node = nt.nodes.new("ShaderNodeTexImage")
    node.location = location
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    node.image = img
    return node


def _obj_coords(nt, location=(-1000, -220), scale: float = 1.0):
    """Object-space texture coordinates.

    The built meshes are generated procedurally and carry no UV layer, so maps
    are projected in object space at a physical scale (1 unit = 1 m). This is
    deterministic, seam-free and keeps texel density constant across parts.
    """
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = location
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (location[0] + 200, location[1])
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp


def _normal_map(nt, bsdf, path: str, strength: float = 1.0, location=(-160, -220),
                scale: float = 30.0) -> None:
    coords = _obj_coords(nt, (location[0] - 620, location[1]), scale)
    tex = _tex(nt, path, (location[0], location[1]))
    nt.links.new(coords.outputs["Vector"], tex.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (60, -260)
    nm.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def _noise_bump(nt, bsdf, scale: float = 220.0, strength: float = 0.15, detail: float = 4.0):
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.location = (-380, -520)
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -520)
    bump.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------


def build_all(tex: dict[str, str]) -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}

    # 1. SKIN ------------------------------------------------------------
    mat, nt, b = _principled("M_Skin")
    _set(b, "Base Color", (0.472, 0.288, 0.216, 1.0))
    _set(b, "Roughness", 0.52)
    _set(b, "IOR", 1.4)
    _set(b, "Subsurface Weight", 0.14)
    if "Subsurface Radius" in b.inputs:
        b.inputs["Subsurface Radius"].default_value = (0.0042, 0.0018, 0.0011)
    _set(b, "Subsurface Scale", 1.0)
    _set(b, "Specular IOR Level", 0.34)
    _set(b, "Coat Weight", 0.03)
    _set(b, "Sheen Weight", 0.04)
    # Two procedural bump layers: fine pores plus a broader, softer irregularity.
    # Procedural textures are analytically filtered by Cycles, so they stay
    # alias-free at close-up range where an image map would show stair-stepping.
    pores = nt.nodes.new("ShaderNodeTexNoise")
    pores.location = (-620, -430)
    pores.inputs["Scale"].default_value = 1400.0
    pores.inputs["Detail"].default_value = 6.0
    pores.inputs["Roughness"].default_value = 0.62
    bump_hi = nt.nodes.new("ShaderNodeBump")
    bump_hi.location = (60, -430)
    bump_hi.inputs["Strength"].default_value = 0.10
    bump_hi.inputs["Distance"].default_value = 0.0006
    nt.links.new(pores.outputs["Fac"], bump_hi.inputs["Height"])

    broad = nt.nodes.new("ShaderNodeTexNoise")
    broad.location = (-620, -650)
    broad.inputs["Scale"].default_value = 180.0
    broad.inputs["Detail"].default_value = 3.0
    bump_lo = nt.nodes.new("ShaderNodeBump")
    bump_lo.location = (240, -560)
    bump_lo.inputs["Strength"].default_value = 0.06
    bump_lo.inputs["Distance"].default_value = 0.002
    nt.links.new(broad.outputs["Fac"], bump_lo.inputs["Height"])
    nt.links.new(bump_hi.outputs["Normal"], bump_lo.inputs["Normal"])
    nt.links.new(bump_lo.outputs["Normal"], b.inputs["Normal"])

    # subtle colour mottling, also procedural
    mott = nt.nodes.new("ShaderNodeTexNoise")
    mott.location = (-620, 200)
    mott.inputs["Scale"].default_value = 9.0
    mott.inputs["Detail"].default_value = 2.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-380, 200)
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.498, 0.310, 0.246, 1.0)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (0.536, 0.344, 0.276, 1.0)
    nt.links.new(mott.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    mats["skin"] = mat

    # lips: slightly deeper, smoother, translucent
    mat, nt, b = _principled("M_Lips")
    _set(b, "Base Color", (0.352, 0.118, 0.104, 1.0))
    _set(b, "Roughness", 0.30)
    _set(b, "Subsurface Weight", 0.22)
    if "Subsurface Radius" in b.inputs:
        b.inputs["Subsurface Radius"].default_value = (0.0035, 0.0012, 0.0010)
    _set(b, "Specular IOR Level", 0.55)
    _noise_bump(nt, b, scale=260.0, strength=0.08)
    mats["lips"] = mat

    # head shader: skin ↔ lips blended by the `lip_mask` point attribute so the
    # vermillion border is smooth instead of a faceted material patch
    face = mat_skin = mats["skin"].copy()
    face.name = "M_Skin_Face"
    face.use_fake_user = True
    nt = face.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "lip_mask"
    attr.attribute_type = "GEOMETRY"
    attr.location = (-360, 420)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (40, 420)
    src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
    if src is not None:
        nt.links.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = (0.520, 0.330, 0.262, 1.0)
    mix.inputs[7].default_value = (0.300, 0.080, 0.075, 1.0)
    nt.links.new(attr.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.location = (40, 240)
    rough.inputs["To Min"].default_value = 0.46
    rough.inputs["To Max"].default_value = 0.26
    nt.links.new(attr.outputs["Fac"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    sss = nt.nodes.new("ShaderNodeMapRange")
    sss.location = (40, 60)
    sss.inputs["To Min"].default_value = 0.14
    sss.inputs["To Max"].default_value = 0.30
    nt.links.new(attr.outputs["Fac"], sss.inputs["Value"])
    if "Subsurface Weight" in bsdf.inputs:
        nt.links.new(sss.outputs["Result"], bsdf.inputs["Subsurface Weight"])
    mats["face"] = face

    # 2. HAIR ------------------------------------------------------------
    # The hair MASS is a closed mesh shell and must use a surface BSDF: a Hair
    # BSDF on a shell renders as translucent plastic because it shades the
    # surface as if every point were a fibre. The mass therefore gets a
    # Principled shader with anisotropic golden sheen plus strand-direction
    # bump; M_Hair_Strands (below) keeps the true hair BSDF for the fibres.
    mat, nt, b = _principled("M_Hair")
    _set(b, "Base Color", (0.118, 0.058, 0.018, 1.0))
    _set(b, "Roughness", 0.46)
    _set(b, "IOR", 1.55)
    _set(b, "Specular IOR Level", 0.50)
    _set(b, "Anisotropic", 0.55)
    _set(b, "Sheen Weight", 0.06)
    _set(b, "Coat Weight", 0.0)

    # gentle strand-direction relief only; a strong wave bump read as painted
    # strokes rather than hair
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-620, -380)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 320.0
    wave.inputs["Distortion"].default_value = 3.0
    wave.inputs["Detail"].default_value = 2.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-260, -380)
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(wave.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    mats["hair"] = mat

    # fibre shader for the actual strand meshes
    mat = bpy.data.materials.get("M_Hair_Strands") or bpy.data.materials.new("M_Hair_Strands")
    mat.use_nodes = True
    mat.use_fake_user = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes.get("Material Output")
    hair = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.location = (200, 0)
    hair.parametrization = "MELANIN"
    if "Melanin" in hair.inputs:
        hair.inputs["Melanin"].default_value = 0.30
    if "Melanin Redness" in hair.inputs:
        hair.inputs["Melanin Redness"].default_value = 0.45
    if "Roughness" in hair.inputs:
        hair.inputs["Roughness"].default_value = 0.42
    if "Radial Roughness" in hair.inputs:
        hair.inputs["Radial Roughness"].default_value = 0.55
    if "Coat" in hair.inputs:
        hair.inputs["Coat"].default_value = 0.04
    if "Random Color" in hair.inputs:
        hair.inputs["Random Color"].default_value = 0.12
    if "Random Roughness" in hair.inputs:
        hair.inputs["Random Roughness"].default_value = 0.4
    nt.links.new(hair.outputs["BSDF"], out.inputs["Surface"])
    mats["hair_strands"] = mat

    # brows / lashes: darker keratin, plain principled (mesh strands)
    mat, nt, b = _principled("M_BrowLash")
    _set(b, "Base Color", (0.088, 0.052, 0.028, 1.0))
    _set(b, "Roughness", 0.42)
    _set(b, "Specular IOR Level", 0.4)
    mats["brow"] = mat

    # deep-blue draped sash (the cummerbund in the reference)
    mat, nt, b = _principled("M_Sash_Blue")
    _set(b, "Base Color", (0.018, 0.038, 0.125, 1.0))
    _set(b, "Roughness", 0.52)
    _set(b, "Sheen Weight", 0.16)
    _set(b, "Sheen Roughness", 0.35)
    _set(b, "Sheen Tint", (0.55, 0.68, 1.0, 1.0))
    _set(b, "Specular IOR Level", 0.38)
    _noise_bump(nt, b, scale=420.0, strength=0.22, detail=5.0)
    mats["sash"] = mat

    # 3. GOLD ------------------------------------------------------------
    mat, nt, b = _principled("M_Gold")
    _set(b, "Base Color", (0.944, 0.700, 0.290, 1.0))
    _set(b, "Metallic", 1.0)
    _set(b, "Roughness", 0.16)
    _set(b, "Anisotropic", 0.35)
    _normal_map(nt, b, tex["gold_brushed_normal"], strength=0.12, scale=120.0)
    mats["gold"] = mat

    # 4. SAPPHIRE --------------------------------------------------------
    mat, nt, b = _principled("M_Sapphire")
    _set(b, "Base Color", (0.020, 0.075, 0.330, 1.0))
    _set(b, "Metallic", 0.0)
    _set(b, "Roughness", 0.035)
    _set(b, "IOR", 1.77)
    _set(b, "Transmission Weight", 1.0)
    _set(b, "Specular IOR Level", 0.62)
    _set(b, "Coat Weight", 0.25)
    _set(b, "Coat Roughness", 0.03)
    mats["sapphire"] = mat

    # 5. EMERALD ---------------------------------------------------------
    mat, nt, b = _principled("M_Emerald")
    _set(b, "Base Color", (0.012, 0.190, 0.062, 1.0))
    _set(b, "Roughness", 0.045)
    _set(b, "IOR", 1.58)
    _set(b, "Transmission Weight", 1.0)
    _set(b, "Specular IOR Level", 0.6)
    _set(b, "Coat Weight", 0.2)
    mats["emerald"] = mat

    # 6. WHITE FABRIC ----------------------------------------------------
    mat, nt, b = _principled("M_Fabric_White")
    _set(b, "Base Color", (0.845, 0.838, 0.820, 1.0))
    _set(b, "Roughness", 0.62)
    _set(b, "Sheen Weight", 0.45)
    _set(b, "Sheen Roughness", 0.35)
    _set(b, "Specular IOR Level", 0.32)
    # Weave is built from a Wave texture crossed with noise: procedurally
    # filtered by Cycles, so it does not alias the way a tiled image map does
    # on a surface with no UVs.
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-620, -430)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 900.0
    wave.inputs["Distortion"].default_value = 3.0
    wave.inputs["Detail"].default_value = 2.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-620, -640)
    noise.inputs["Scale"].default_value = 320.0
    noise.inputs["Detail"].default_value = 4.0
    mixw = nt.nodes.new("ShaderNodeMix")
    mixw.data_type = "FLOAT"
    mixw.location = (-380, -520)
    mixw.inputs["Factor"].default_value = 0.45
    nt.links.new(wave.outputs["Fac"], mixw.inputs[2])
    nt.links.new(noise.outputs["Fac"], mixw.inputs[3])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -520)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(mixw.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    mats["fabric_white"] = mat

    # 7. CRIMSON CAPE ----------------------------------------------------
    mat, nt, b = _principled("M_Cape_Crimson")
    _set(b, "Base Color", (0.165, 0.010, 0.018, 1.0))
    _set(b, "Roughness", 0.58)
    _set(b, "Sheen Weight", 0.16)
    _set(b, "Sheen Tint", (0.85, 0.35, 0.30, 1.0))
    _set(b, "Sheen Roughness", 0.30)
    _noise_bump(nt, b, scale=420.0, strength=0.20, detail=6.0)
    mats["cape"] = mat

    # 8. SCEPTRE METAL ---------------------------------------------------
    mat, nt, b = _principled("M_Sceptre_Metal")
    _set(b, "Base Color", (0.930, 0.735, 0.360, 1.0))
    _set(b, "Metallic", 1.0)
    _set(b, "Roughness", 0.22)
    _normal_map(nt, b, tex["gold_brushed_normal"], strength=0.18, scale=90.0)
    mats["sceptre_metal"] = mat

    # 9. SCEPTRE GEMSTONE ------------------------------------------------
    mat, nt, b = _principled("M_Sceptre_Gem")
    _set(b, "Base Color", (0.030, 0.110, 0.420, 1.0))
    _set(b, "Roughness", 0.03)
    _set(b, "IOR", 1.77)
    _set(b, "Transmission Weight", 1.0)
    _set(b, "Coat Weight", 0.3)
    mats["sceptre_gem"] = mat

    # eyes ---------------------------------------------------------------
    mat, nt, b = _principled("M_Eye_Sclera")
    _set(b, "Base Color", (0.500, 0.478, 0.458, 1.0))
    _set(b, "Roughness", 0.30)
    _set(b, "Subsurface Weight", 0.06)
    _set(b, "Coat Weight", 0.6)
    _set(b, "Coat Roughness", 0.02)
    mats["sclera"] = mat

    mat, nt, b = _principled("M_Eye_Iris")
    _set(b, "Base Color", (0.130, 0.360, 0.560, 1.0))
    _set(b, "Roughness", 0.14)
    _set(b, "Coat Weight", 0.85)
    _set(b, "Coat Roughness", 0.005)
    _noise_bump(nt, b, scale=900.0, strength=0.15)
    mats["iris"] = mat

    mat, nt, b = _principled("M_Eye_Pupil")
    _set(b, "Base Color", (0.008, 0.008, 0.010, 1.0))
    _set(b, "Roughness", 0.10)
    _set(b, "Coat Weight", 0.85)
    _set(b, "Coat Roughness", 0.005)
    mats["pupil"] = mat

    # studio backdrop ----------------------------------------------------
    mat, nt, b = _principled("M_Backdrop")
    _set(b, "Base Color", (0.135, 0.130, 0.128, 1.0))
    _set(b, "Roughness", 0.85)
    _set(b, "Specular IOR Level", 0.2)
    mats["backdrop"] = mat

    # marble plinth ------------------------------------------------------
    mat, nt, b = _principled("M_Marble")
    _set(b, "Base Color", (0.640, 0.620, 0.585, 1.0))
    _set(b, "Roughness", 0.28)
    _set(b, "Specular IOR Level", 0.45)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -420)
    bump.inputs["Strength"].default_value = 0.08
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-380, -420)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    mats["marble"] = mat

    return mats
