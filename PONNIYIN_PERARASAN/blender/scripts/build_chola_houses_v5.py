"""V5 Chola Village Houses, Coastal Palms & Street Props Rebuild (Blender 5.3.1).

Replaces V4 cube+prism houses and primitive props with rich architectural geometry
using Poly Haven CC0 2K PBR maps (clay_roof_tiles_02, clay_roof_tiles_03, reed_roof_03,
clay_plaster, beige_wall_002, brown_planks_04, dark_wooden_planks, eucalyptus_bark,
granite_tile_04, mossy_sandstone, old_sandstone_02) + LOD0 & LOD1 glTF exports:
- chola_house_thinnai.glb : coursed ashlar plinth, weathered lime plaster walls, recessed porch thinnai,
                            fluted wooden veranda pillars w/ carved potika brackets, exposed bamboo/teak rafters,
                            individual 3D arched terracotta hip/ridge tile courses & ornamental clay finials
- chola_house_b.glb       : layered thatched rural cottage w/ overhanging timber eaves, thick bundled reed skirts,
                            bamboo ridge cap, stone veranda & shuttered jali windows
- chola_house_c.glb       : two-part Chola merchant complex w/ colonnaded porch, carved timber awning,
                            terracotta barrel-tile roof rows & coursed stone base
- market_stall.glb, village_well.glb, bullock_cart.glb, grain_storage.glb,
  wood_bench.glb, chola_inscription_stele.glb, ghat_steps.glb, coconut_palm.glb, coconut_palm_b.glb
"""
import math
import os
import random
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bpy
import bmesh
from mathutils import Vector
from pbr_utils import (
    clear_scene,
    ensure_dir,
    make_pbr_tex_mat,
    add_box_pbr,
    add_cyl_pbr,
    add_sphere_pbr,
    add_lathed_profile,
    add_lofted_tube,
    assign_box_uvs,
    apply_and_join,
    export_glb_clean,
)

PROJ = SCRIPT_DIR.parent.parent
TEX_2K = PROJ / "godot" / "assets" / "textures" / "cc0_2k"
MODELS_OUT = PROJ / "godot" / "assets" / "models"
BLEND_OUT = PROJ / "blender" / "environments"


def _mat_2k(name, pack_name, roughness_default=0.78, normal_str=1.35, uv_scale=(1.0, 1.0), tint=None, max_dim=1024):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness_default
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if not pack_name:
        if tint:
            bsdf.inputs["Base Color"].default_value = tint
        return mat
    pdir = TEX_2K / pack_name
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def _find(sufs):
        if not pdir.exists():
            return None
        for s in sufs:
            for f in pdir.iterdir():
                if f.name.endswith(s):
                    return f
        return None

    def _load_cap(fp, cs="sRGB"):
        img = bpy.data.images.load(str(fp), check_existing=False)
        img.colorspace_settings.name = cs
        if img.size[0] > max_dim:
            img.scale(max_dim, int(img.size[1] * max_dim / max(1, img.size[0])))
        return img

    dp = _find(["_diff.jpg", "_Diffuse.jpg", "_diff.png", "_Diffuse.png"])
    rp = _find(["_Rough.png", "_rough.jpg", "_Rough.jpg", "_roughness.png"])
    np = _find(["_nor_gl.jpg", "_nor_gl.png", "_Normal.png"])
    if dp:
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = _load_cap(dp, "sRGB")
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    elif tint:
        bsdf.inputs["Base Color"].default_value = tint
    if rp:
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = _load_cap(rp, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    if np:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _load_cap(np, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _save_and_export(objs, out_glb, blend_name, lod1_ratio=0.45):
    ensure_dir(str(BLEND_OUT))
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT / blend_name))
    res0 = export_glb_clean(str(out_glb), objs)
    for o in objs:
        dm = o.modifiers.new("DeciLOD1", "DECIMATE")
        dm.ratio = lod1_ratio
    export_glb_clean(str(out_glb).replace(".glb", "_lod1.glb"), objs)
    return res0


def _recessed_door(prefix, x, y, z0, w, h, m_wood, m_dark, m_gold):
    """Deeply hollowed carved teak double doorway with threshold, lintel corbel & brass bosses."""
    return [
        add_box_pbr(f"{prefix}_Void", (w * 0.92, 0.34, h * 0.94), (x, y + 0.14, z0 + h * 0.47), material=m_dark),
        add_box_pbr(f"{prefix}_DoorLeafL", (w * 0.42, 0.08, h * 0.90), (x - w * 0.22, y + 0.04, z0 + h * 0.46), material=m_wood, bevel=0.015),
        add_box_pbr(f"{prefix}_DoorLeafR", (w * 0.42, 0.08, h * 0.90), (x + w * 0.22, y + 0.04, z0 + h * 0.46), material=m_wood, bevel=0.015),
        add_box_pbr(f"{prefix}_JambL", (0.16, 0.26, h), (x - w * 0.50, y - 0.02, z0 + h * 0.50), material=m_wood, bevel=0.02),
        add_box_pbr(f"{prefix}_JambR", (0.16, 0.26, h), (x + w * 0.50, y - 0.02, z0 + h * 0.50), material=m_wood, bevel=0.02),
        add_box_pbr(f"{prefix}_Lintel", (w + 0.46, 0.32, 0.22), (x, y - 0.04, z0 + h + 0.06), material=m_wood, bevel=0.04),
        add_sphere_pbr(f"{prefix}_BossL", 0.04, 8, 6, (x - 0.14, y - 0.02, z0 + h * 0.48), material=m_gold),
        add_sphere_pbr(f"{prefix}_BossR", 0.04, 8, 6, (x + 0.14, y - 0.02, z0 + h * 0.48), material=m_gold),
    ]


def _wood_lattice_window(prefix, x, y, z, m_wood, m_dark):
    p = [
        add_box_pbr(f"{prefix}_Back", (0.88, 0.20, 0.86), (x, y + 0.06, z), material=m_dark),
        add_box_pbr(f"{prefix}_Sill", (1.16, 0.28, 0.10), (x, y - 0.04, z - 0.46), material=m_wood, bevel=0.02),
        add_box_pbr(f"{prefix}_Top", (1.14, 0.26, 0.10), (x, y - 0.04, z + 0.46), material=m_wood, bevel=0.02),
        add_box_pbr(f"{prefix}_JL", (0.11, 0.22, 0.90), (x - 0.48, y - 0.02, z), material=m_wood),
        add_box_pbr(f"{prefix}_JR", (0.11, 0.22, 0.90), (x + 0.48, y - 0.02, z), material=m_wood),
    ]
    for bx in (-0.24, 0.0, 0.24):
        p.append(add_cyl_pbr(f"{prefix}_Bar_{bx}", 0.026, 0.026, 0.84, 8, (x + bx, y - 0.02, z), material=m_wood))
    return p


def _carved_veranda_pillar(prefix, x, y, z0, h, m_stone, m_wood):
    """Turned teak Chola veranda pillar resting on dressed stone cushion pedestal with carved potika bracket."""
    return [
        add_box_pbr(f"{prefix}_SBase", (0.42, 0.42, 0.34), (x, y, z0 + 0.17), material=m_stone, bevel=0.04),
        add_cyl_pbr(f"{prefix}_Shaft", 0.125, 0.105, h - 0.62, 12, (x, y, z0 + 0.34 + (h - 0.62) * 0.5), material=m_wood),
        add_cyl_pbr(f"{prefix}_Ring", 0.15, 0.15, 0.10, 12, (x, y, z0 + h - 0.32), material=m_wood),
        add_box_pbr(f"{prefix}_Potika", (0.68, 0.24, 0.18), (x, y, z0 + h - 0.12), material=m_wood, bevel=0.05),
    ]


def _tiled_gable_roof(prefix, rx, ry0, ry1, z_eave_f, z_eave_b, z_ridge, y_ridge, m_tile, m_wood, n_tile_cols=16):
    """Sculpted Chola sloped roof slab + overhanging rafters + real 3D curved terracotta barrel tile ribs!"""
    mesh = bpy.data.meshes.new(f"{prefix}_SlabMesh")
    rf = bpy.data.objects.new(f"{prefix}_Slab", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    v0 = bm.verts.new((-rx, ry0, z_eave_f)); v1 = bm.verts.new((rx, ry0, z_eave_f))
    v2 = bm.verts.new((rx, ry1, z_eave_b)); v3 = bm.verts.new((-rx, ry1, z_eave_b))
    v4 = bm.verts.new((-rx, y_ridge, z_ridge)); v5 = bm.verts.new((rx, y_ridge, z_ridge))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.48); rf.data.materials.append(m_tile)
    p = [rf]

    # Individual 3D half-cylinder terracotta pantile barrel ribs aligned EXACTLY flat along front & back slopes!
    pf0 = Vector((0.0, ry0, z_eave_f + 0.05))
    pf1 = Vector((0.0, y_ridge, z_ridge + 0.05))
    vf = pf1 - pf0
    len_f = vf.length + 0.06
    rot_f = Vector((0.0, 0.0, 1.0)).rotation_difference(vf.normalized()).to_euler()
    pb0 = Vector((0.0, ry1, z_eave_b + 0.05))
    pb1 = Vector((0.0, y_ridge, z_ridge + 0.05))
    vb = pb1 - pb0
    len_b = vb.length + 0.06
    rot_b = Vector((0.0, 0.0, 1.0)).rotation_difference(vb.normalized()).to_euler()
    for i in range(n_tile_cols):
        tx = -rx + 0.25 + (i / max(1, n_tile_cols - 1)) * (2.0 * rx - 0.50)
        p.append(add_cyl_pbr(f"{prefix}_TileF_{i}", 0.075, 0.068, len_f, 7, (tx, (pf0.y + pf1.y) * 0.5, (pf0.z + pf1.z) * 0.5), rot_f, material=m_tile))
        p.append(add_cyl_pbr(f"{prefix}_TileB_{i}", 0.075, 0.068, len_b, 7, (tx, (pb0.y + pb1.y) * 0.5, (pb0.z + pb1.z) * 0.5), rot_b, material=m_tile))
    # Clay half-round ridge coping + terracotta kalasha finials
    p.append(add_cyl_pbr(f"{prefix}_RidgeCap", 0.18, 0.18, rx * 2.04, 10, (0, y_ridge, z_ridge + 0.09), (0, math.pi / 2, 0), material=m_tile))
    for fx in (-rx * 0.65, 0.0, rx * 0.65):
        p.append(add_lathed_profile(f"{prefix}_Finial_{fx:.1f}", [(0.11, 0), (0.06, 0.12), (0.08, 0.22), (0.02, 0.38)], 10, (fx, y_ridge, z_ridge + 0.18), material=m_tile))
    # Fascia timber bargeboards locked cleanly under roof slope
    rot_g = Vector((0.0, 1.0, 0.0)).rotation_difference(vf.normalized()).to_euler()
    for sx in (-rx + 0.06, rx - 0.06):
        p.append(add_box_pbr(f"{prefix}_FascF_{sx:.1f}", (0.10, len_f, 0.16), (sx, (ry0 + y_ridge) * 0.5, (z_eave_f + z_ridge) * 0.5 - 0.05), rot_g, material=m_wood))
    return p


def build_house_a_v5():
    clear_scene()
    m_plaster = _mat_2k("Mat_HAV5_Plaster", "beige_wall_002", roughness_default=0.86, normal_str=1.25, uv_scale=(1.2, 1.2))
    m_plinth = _mat_2k("Mat_HAV5_Granite", "granite_tile_04", roughness_default=0.82, normal_str=1.50, uv_scale=(1.0, 1.0))
    m_tile = _mat_2k("Mat_HAV5_Tiles", "clay_roof_tiles_02", roughness_default=0.76, normal_str=1.55, uv_scale=(1.3, 1.3))
    m_wood = _mat_2k("Mat_HAV5_Teak", "dark_wooden_planks", roughness_default=0.62, normal_str=1.20, uv_scale=(1.2, 1.2))
    m_dark = _mat_2k("Mat_HAV5_Dark", None, tint=(0.04, 0.032, 0.025, 1.0))
    m_gold = make_pbr_tex_mat("Mat_HAV5_Brass", "chola_gold", metallic=0.86, roughness=0.28)

    p = [
        add_box_pbr("Plinth", (8.8, 7.8, 0.76), (0, 0, 0.38), material=m_plinth, uv_scale=0.45, bevel=0.06),
        add_box_pbr("Walls", (8.2, 6.2, 3.35), (0, 0.4, 2.43), material=m_plaster, uv_scale=0.42),
        add_box_pbr("DadoStone", (8.30, 6.30, 0.56), (0, 0.4, 1.04), material=m_plinth, uv_scale=0.5),
        add_box_pbr("TopBeam", (8.52, 6.52, 0.24), (0, 0.4, 4.10), material=m_wood, uv_scale=0.5),
        add_box_pbr("ThinnaiBench", (8.8, 2.25, 0.72), (0, -3.55, 0.36), material=m_plinth, uv_scale=0.45, bevel=0.05),
        add_box_pbr("Step1", (2.6, 0.75, 0.38), (0, -4.90, 0.19), material=m_plinth, bevel=0.04),
    ]
    p += _recessed_door("DoorA", 0, -2.72, 0.76, 1.38, 2.28, m_wood, m_dark, m_gold)
    p += _wood_lattice_window("WinAL", -2.55, -2.72, 2.38, m_wood, m_dark)
    p += _wood_lattice_window("WinAR", 2.55, -2.72, 2.38, m_wood, m_dark)
    for sx in (-3.8, -1.5, 1.5, 3.8):
        p += _carved_veranda_pillar(f"VPil_{sx}", sx, -4.28, 0.72, 2.75, m_plinth, m_wood)
    p.append(add_box_pbr("VerandaBeam", (8.5, 0.24, 0.20), (0, -4.28, 3.42), material=m_wood))
    for rx in range(-4, 5):
        p.append(add_box_pbr(f"RafterA_{rx}", (0.10, 2.7, 0.12), (rx * 0.96, -3.50, 3.68), (0.30, 0, 0), material=m_wood))
    p += _tiled_gable_roof("RoofA", 4.72, -4.95, 3.92, 3.38, 3.98, 6.28, 0.12, m_tile, m_wood, n_tile_cols=16)

    merged = apply_and_join(p, "CholaHouseAV5")
    res = _save_and_export([merged], MODELS_OUT / "chola_house_thinnai.glb", "chola_house_thinnai_v5.blend")
    print(f"  [{'OK' if res['valid'] else 'FAIL'}] chola_house_thinnai.glb (V5 LOD0): {res['triangles']} tris")


def build_house_b_v5():
    clear_scene()
    m_mud = _mat_2k("Mat_HBV5_Plaster", "clay_plaster", roughness_default=0.88, normal_str=1.35, uv_scale=(1.2, 1.2))
    m_base = _mat_2k("Mat_HBV5_Base", "medieval_blocks_02", roughness_default=0.86, normal_str=1.40, uv_scale=(1.0, 1.0))
    m_thatch = _mat_2k("Mat_HBV5_Reed", "reed_roof_03", roughness_default=0.90, normal_str=1.60, uv_scale=(1.4, 1.4))
    m_wood = _mat_2k("Mat_HBV5_Wood", "brown_planks_04", roughness_default=0.68, normal_str=1.15, uv_scale=(1.2, 1.2))
    m_dark = _mat_2k("Mat_HBV5_Dark", None, tint=(0.04, 0.032, 0.025, 1.0))
    m_gold = make_pbr_tex_mat("Mat_HBV5_Brass", "chola_gold", metallic=0.84, roughness=0.30)

    p = [
        add_box_pbr("PlinthB", (6.5, 6.4, 0.58), (0, 0, 0.29), material=m_base, uv_scale=0.5, bevel=0.05),
        add_box_pbr("WallsB", (5.8, 5.4, 2.75), (0, 0, 1.94), material=m_mud, uv_scale=0.45),
        add_box_pbr("VerandaB", (6.5, 1.95, 0.46), (0, -3.72, 0.23), material=m_base, bevel=0.04),
        add_box_pbr("VerBeamB", (6.2, 0.20, 0.16), (0, -4.42, 2.72), material=m_wood),
    ]
    p += _recessed_door("DoorB", 0, -2.72, 0.58, 1.15, 2.02, m_wood, m_dark, m_gold)
    p += _wood_lattice_window("WinB", -1.85, -2.72, 2.05, m_wood, m_dark)
    for px in (-2.8, 0.9, 2.8):
        p += _carved_veranda_pillar(f"PilB_{px}", px, -4.42, 0.46, 2.26, m_base, m_wood)
    for rx in (-2.6, -1.3, 0.0, 1.3, 2.6):
        p.append(add_box_pbr(f"RafB_{rx}", (0.09, 2.2, 0.10), (rx, -3.6, 2.95), (0.30, 0, 0), material=m_wood))

    # Bundled thick thatched roof prism with stepped reed-bundle trim overhangs
    mesh = bpy.data.meshes.new("HB_ThatchMesh")
    rf = bpy.data.objects.new("HB_Thatch", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry, z0, z1 = 3.92, 4.25, 3.12, 5.45
    v0 = bm.verts.new((-rx, -ry - 0.90, z0 - 0.40)); v1 = bm.verts.new((rx, -ry - 0.90, z0 - 0.40))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx * 0.90, 0, z1)); v5 = bm.verts.new((rx * 0.90, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.55); rf.data.materials.append(m_thatch)
    p.append(rf)
    # Layered reed eave bundles & bamboo ridge pole
    for bz, by, bw in [(2.66, -ry - 0.92, rx * 2.02), (3.08, ry + 0.04, rx * 2.02)]:
        p.append(add_cyl_pbr(f"ReedSkirt_{by:.1f}", 0.22, 0.22, bw, 10, (0, by, bz), (0, math.pi / 2, 0), material=m_thatch))
    p.append(add_cyl_pbr("BambooRidgeB", 0.14, 0.14, rx * 1.90, 10, (0, 0, z1 + 0.08), (0, math.pi / 2, 0), material=m_wood))

    merged = apply_and_join(p, "CholaHouseBV5")
    res = _save_and_export([merged], MODELS_OUT / "chola_house_b.glb", "chola_house_b_v5.blend")
    print(f"  [{'OK' if res['valid'] else 'FAIL'}] chola_house_b.glb (V5 LOD0): {res['triangles']} tris")


def build_house_c_v5():
    clear_scene()
    m_plaster = _mat_2k("Mat_HCV5_Pl", "beige_wall_002", roughness_default=0.84, normal_str=1.25, uv_scale=(1.2, 1.2))
    m_stone = _mat_2k("Mat_HCV5_St", "granite_tile_04", roughness_default=0.80, normal_str=1.5, uv_scale=(1.0, 1.0))
    m_tile = _mat_2k("Mat_HCV5_Ti", "clay_roof_tiles_03", roughness_default=0.76, normal_str=1.55, uv_scale=(1.3, 1.3))
    m_wood = _mat_2k("Mat_HCV5_Wd", "dark_wooden_planks", roughness_default=0.62, normal_str=1.2, uv_scale=(1.2, 1.2))
    m_cloth = _mat_2k("Mat_HCV5_Cl", "rough_linen", roughness_default=0.84, uv_scale=(1.5, 1.5))
    m_dark = _mat_2k("Mat_HCV5_Dk", None, tint=(0.04, 0.032, 0.025, 1.0))
    m_gold = make_pbr_tex_mat("Mat_HCV5_Brass", "chola_gold", metallic=0.86, roughness=0.28)

    p = [
        add_box_pbr("PlinthC", (10.6, 8.6, 0.86), (0, 0, 0.43), material=m_stone, uv_scale=0.45, bevel=0.06),
        add_box_pbr("MainHallC", (10.0, 7.6, 4.15), (0, 0, 2.93), material=m_plaster, uv_scale=0.42),
        add_box_pbr("WingC", (4.6, 4.2, 2.75), (3.6, -5.2, 2.21), material=m_plaster, uv_scale=0.45),
        add_box_pbr("WingPlinthC", (5.0, 4.6, 0.84), (3.6, -5.2, 0.42), material=m_stone, bevel=0.05),
        add_box_pbr("FriezeC", (10.4, 8.1, 0.28), (0, 0, 5.02), material=m_wood),
        add_box_pbr("AwningC", (6.2, 2.3, 0.14), (-2.0, -4.95, 3.55), (0.24, 0, 0), material=m_cloth),
    ]
    p += _recessed_door("DoorC", -1.4, -3.82, 0.86, 1.52, 2.42, m_wood, m_dark, m_gold)
    p += _wood_lattice_window("WinC1", -3.4, -3.82, 2.7, m_wood, m_dark)
    p += _wood_lattice_window("WinC2", 3.6, -7.32, 2.4, m_wood, m_dark)
    for px in (-4.4, -1.8, 0.8):
        p += _carved_veranda_pillar(f"APC_{px}", px, -5.85, 0.0, 3.35, m_stone, m_wood)
    p += _tiled_gable_roof("RoofC", 5.78, -4.65, 4.65, 5.08, 5.08, 7.65, 0.0, m_tile, m_wood, n_tile_cols=20)
    p += _tiled_gable_roof("RoofWingC", 2.85, -7.85, -2.95, 3.58, 4.35, 4.45, -2.95, m_tile, m_wood, n_tile_cols=10)

    merged = apply_and_join(p, "CholaHouseCV5")
    res = _save_and_export([merged], MODELS_OUT / "chola_house_c.glb", "chola_house_c_v5.blend")
    print(f"  [{'OK' if res['valid'] else 'FAIL'}] chola_house_c.glb (V5 LOD0): {res['triangles']} tris")


def build_palms_v5():
    """Creates two distinct curved multi-frond coastal coconut palms with 2K CC0 eucalyptus bark & arched leaflets."""
    for glb_nm, blend_nm, seed, lean, h_sc in [
        ("coconut_palm.glb", "coconut_palm_v5.blend", 11, 0.45, 1.0),
        ("coconut_palm_b.glb", "coconut_palm_b_v5.blend", 29, -0.62, 0.88),
    ]:
        clear_scene()
        rng = random.Random(seed)
        m_bark = _mat_2k(f"Mat_Bark_{seed}", "eucalyptus_bark", roughness_default=0.88, normal_str=1.55, uv_scale=(2.0, 4.0))
        m_frond = _mat_2k(f"Mat_Frond_{seed}", "leafy_grass", roughness_default=0.66, normal_str=1.1, uv_scale=(1.5, 1.5))
        m_nut = _mat_2k(f"Mat_Nut_{seed}", None, roughness_default=0.60, tint=(0.24, 0.16, 0.07, 1.0))

        p = []
        rings = []
        n_seg = 16
        top_pos = (0, 0, 8.2 * h_sc)
        for i in range(n_seg):
            t = i / float(n_seg - 1)
            z = t * 8.4 * h_sc
            x = lean * (t ** 1.65) * 1.45
            y = math.sin(t * 2.2) * 0.22 * lean
            r = (0.30 - 0.16 * t) * (1.0 + 0.045 * math.sin(t * 36.0))
            rings.append(((x, y, z), r, r))
            top_pos = (x, y, z)
        p.append(add_lofted_tube("PalmTrunk", rings, segments=12, cap_ends=True, material=m_bark, uv_scale_v=6.0))

        # Cluster of 6 green-brown coconuts under crownshot
        for ci in range(6):
            ca = ci * math.tau / 6.0
            p.append(add_sphere_pbr(f"Nut_{ci}", 0.13, 8, 6, (top_pos[0] + math.cos(ca) * 0.20, top_pos[1] + math.sin(ca) * 0.20, top_pos[2] - 0.18), (1.0, 1.0, 1.25), material=m_nut))

        # 14 radiating arched coconut fronds with ribbed feather leaflet strips!
        for fi in range(14):
            az = (fi / 14.0) * math.tau + rng.uniform(-0.14, 0.14)
            pitch = 0.28 + (fi % 3) * 0.22
            flen = rng.uniform(2.8, 3.6) * h_sc
            dx, dy = math.cos(az), math.sin(az)
            f_rings = []
            for k in range(7):
                u = k / 6.0
                r_dist = u * flen
                drop = -1.25 * (u ** 1.9) + math.sin(pitch) * u * 1.15
                fw = 0.36 * math.sin(math.pi * max(0.08, u))
                f_rings.append(((top_pos[0] + dx * r_dist, top_pos[1] + dy * r_dist, top_pos[2] + drop), fw, 0.025))
            p.append(add_lofted_tube(f"Frond_{fi}", f_rings, segments=8, cap_ends=True, material=m_frond, uv_scale_v=2.0))

        merged = apply_and_join(p, f"CoconutPalmV5_{seed}")
        res = _save_and_export([merged], MODELS_OUT / glb_nm, blend_nm, lod1_ratio=0.45)
        print(f"  [{'OK' if res['valid'] else 'FAIL'}] {glb_nm} (V5 LOD0): {res['triangles']} tris")


def build_props_v5():
    """Upgraded Chola market stall (open timber trestle w/ goods on counter), well, bullock cart, ghat & stele."""
    # 1. Market Stall — open teak trestle table (NO pale closed drywall cube!) stocked with bowls & woven cloth bolts!
    clear_scene()
    m_wd = _mat_2k("Mat_MS_Wood", "brown_planks_04", roughness_default=0.70, normal_str=1.2, max_dim=512)
    m_dw = _mat_2k("Mat_MS_Dark", "dark_wooden_planks", roughness_default=0.68, normal_str=1.3, max_dim=512)
    m_th = _mat_2k("Mat_MS_Reed", "reed_roof_03", roughness_default=0.88, normal_str=1.5, max_dim=512)
    m_cl = _mat_2k("Mat_MS_Cloth", "rough_linen", roughness_default=0.86, max_dim=512)
    m_clay = _mat_2k("Mat_MS_Clay", "clay_plaster", roughness_default=0.78, max_dim=512)
    m_brass = make_pbr_tex_mat("Mat_MS_Brass", "chola_gold", metallic=0.86, roughness=0.28)
    p = [
        add_box_pbr("CounterPlank", (3.28, 1.16, 0.10), (0, 0, 0.88), material=m_wd, bevel=0.025),
        add_box_pbr("LowerShelf", (3.08, 0.98, 0.06), (0, 0, 0.34), material=m_dw, bevel=0.015),
        add_box_pbr("ClothRunner", (2.10, 1.18, 0.04), (0, 0, 0.94), material=m_cl),
        add_box_pbr("Canopy", (3.65, 1.95, 0.12), (0, -0.08, 2.45), (0.22, 0, 0), material=m_th, bevel=0.03),
    ]
    for sx in (-1.45, 1.45):
        for sy in (-0.45, 0.45):
            p.append(add_cyl_pbr(f"Post_{sx}_{sy}", 0.068, 0.060, 2.45, 10, (sx, sy, 1.22), material=m_dw))
    # Stocked goods ON TOP of counter & lower shelf!
    for ox in (-0.95, -0.35):
        p.append(add_lathed_profile(f"SpiceBowl_{ox}", [(0.12, 0), (0.24, 0.09), (0.26, 0.16), (0.22, 0.16), (0.14, 0.05)], 14, (ox, 0.05, 0.95), material=m_brass))
    p.append(add_lathed_profile("CounterJar", [(0.11, 0), (0.22, 0.14), (0.18, 0.28), (0.10, 0.36), (0.13, 0.40)], 14, (0.38, -0.06, 0.95), material=m_clay))
    for bz in (1.01, 1.13):
        p.append(add_cyl_pbr(f"ClothRoll_{bz}", 0.085, 0.085, 0.56, 12, (1.05, 0.02, bz), (0, math.pi / 2, 0.15), material=m_cl))
    p.append(add_lathed_profile("UnderPot", [(0.14, 0), (0.26, 0.16), (0.22, 0.34), (0.12, 0.42)], 12, (-0.5, 0, 0.37), material=m_clay))
    r = _save_and_export([apply_and_join(p, "MarketStallV5")], MODELS_OUT / "market_stall.glb", "market_stall_v5.blend")
    print(f"  [{'OK' if r['valid'] else 'FAIL'}] market_stall.glb (V5): {r['triangles']} tris")

    # 2. Village Well (2K ashlar & moss stone)
    clear_scene()
    m_st = _mat_2k("Mat_VW_St", "granite_tile_04", roughness_default=0.82, normal_str=1.5)
    m_ms = _mat_2k("Mat_VW_Ms", "mossy_sandstone", roughness_default=0.86, normal_str=1.5)
    m_wd = _mat_2k("Mat_VW_Wd", "brown_planks_04", roughness_default=0.70)
    m_rp = _mat_2k("Mat_VW_Rp", "crepe_satin", roughness_default=0.88)
    p = [
        add_cyl_pbr("WellApron", 2.05, 1.95, 0.24, 24, (0, 0, 0.12), material=m_ms, uv_scale=0.6),
        add_lathed_profile("WellRim", [(0.82, 0), (1.18, 0), (1.22, 0.42), (1.28, 0.85), (1.10, 0.98), (0.85, 0.96), (0.82, 0.12)], 24, (0, 0, 0.20), material=m_st),
        add_cyl_pbr("PostL", 0.08, 0.07, 1.65, 10, (-0.98, 0, 1.55), material=m_wd),
        add_cyl_pbr("PostR", 0.08, 0.07, 1.65, 10, (0.98, 0, 1.55), material=m_wd),
        add_cyl_pbr("CrossBeam", 0.07, 0.07, 2.2, 10, (0, 0, 2.32), (0, math.pi / 2, 0), material=m_wd),
        add_cyl_pbr("Pulley", 0.18, 0.18, 0.14, 14, (0, 0, 2.32), (0, math.pi / 2, 0), material=m_wd),
        add_cyl_pbr("Rope", 0.025, 0.025, 1.15, 8, (0, 0, 1.74), material=m_rp),
    ]
    r = _save_and_export([apply_and_join(p, "VillageWellV5")], MODELS_OUT / "village_well.glb", "village_well_v5.blend")
    print(f"  [{'OK' if r['valid'] else 'FAIL'}] village_well.glb (V5): {r['triangles']} tris")

    # 3. Spoked Bullock Cart (V7 Upgraded Chola Timber Cart + Cargo + Iron Rims + Exact Ground Origin)
    def _add_cart_wheel_parts(dst, cx, cy, cz):
        m_iron = make_pbr_tex_mat("Mat_BC_Iron", "bronze_dark", metallic=0.82, roughness=0.46)
        dst.append(add_cyl_pbr(f"Hub_{cx}", 0.145, 0.145, 0.18, 14, (cx, cy, cz), (0, math.pi / 2, 0), material=m_dw, smooth=False))
        dst.append(add_cyl_pbr(f"HubIron_{cx}", 0.155, 0.155, 0.05, 14, (cx, cy, cz), (0, math.pi / 2, 0), material=m_iron, smooth=False))
        dst.append(add_cyl_pbr(f"LinchPin_{cx}", 0.022, 0.022, 0.24, 8, (cx + (0.11 if cx > 0 else -0.11), cy, cz), material=m_iron))
        for si in range(12):
            a = si * math.tau / 12.0
            a2 = (si + 0.5) * math.tau / 12.0
            # Spokes lie radially along Z when a=0 rotated about X by a; tangent rim chords keep rotation=(a2, 0, 0) (Y=chord, Z=radial)
            dst.append(add_box_pbr(f"Spk_{cx}_{si}", (0.048, 0.056, 0.56), (cx, cy - math.sin(a) * 0.34, cz + math.cos(a) * 0.34), (a, 0, 0), material=m_wd, bevel=0.008))
            dst.append(add_box_pbr(f"Rim_{cx}_{si}", (0.095, 0.345, 0.072), (cx, cy - math.sin(a2) * 0.628, cz + math.cos(a2) * 0.628), (a2, 0, 0), material=m_dw))
            dst.append(add_box_pbr(f"IronRim_{cx}_{si}", (0.088, 0.362, 0.018), (cx, cy - math.sin(a2) * 0.671, cz + math.cos(a2) * 0.671), (a2, 0, 0), material=m_iron))

    def _add_arched_canopy_shell(dst, y_front, y_back, z_base, rad_out, thick, m_roof, m_rib):
        # Continuous double-sided arched reed canopy shell (zero sawtooth gaps!)
        n_arc = 18
        mesh = bpy.data.meshes.new("CartCanopyShell_Mesh")
        obj = bpy.data.objects.new("CartCanopyShell", mesh)
        bpy.context.collection.objects.link(obj)
        bm = bmesh.new()
        arc_verts = []
        for ai in range(n_arc + 1):
            a = -math.pi * 0.48 + (ai / float(n_arc)) * (math.pi * 0.96)
            sx = math.sin(a)
            cz = math.cos(a)
            v_fo = bm.verts.new((sx * rad_out, y_front, z_base + cz * rad_out))
            v_bo = bm.verts.new((sx * rad_out, y_back, z_base + cz * rad_out))
            v_fi = bm.verts.new((sx * (rad_out - thick), y_front, z_base + cz * (rad_out - thick)))
            v_bi = bm.verts.new((sx * (rad_out - thick), y_back, z_base + cz * (rad_out - thick)))
            arc_verts.append((v_fo, v_bo, v_fi, v_bi))
        for ai in range(n_arc):
            fo0, bo0, fi0, bi0 = arc_verts[ai]
            fo1, bo1, fi1, bi1 = arc_verts[ai + 1]
            bm.faces.new((fo0, fo1, bo1, bo0))  # outer thatch
            bm.faces.new((fi1, fi0, bi0, bi1))  # inner weave
            bm.faces.new((fi0, fi1, fo1, fo0))  # front lip
            bm.faces.new((bo0, bo1, bi1, bi0))  # back lip
        fo0, bo0, fi0, bi0 = arc_verts[0]
        foN, boN, fiN, biN = arc_verts[-1]
        bm.faces.new((fo0, bo0, bi0, fi0))
        bm.faces.new((fiN, biN, boN, foN))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh); bm.free()
        assign_box_uvs(obj, 0.55)
        obj.data.materials.append(m_roof)
        dst.append(obj)
        # Curved bamboo arch ribs flush underneath canopy
        for hy in (y_front + 0.08, 0.0, y_back - 0.08):
            r_pts = []
            for ai in range(11):
                a = -math.pi * 0.46 + (ai / 10.0) * (math.pi * 0.92)
                r_pts.append(((math.sin(a) * (rad_out - thick - 0.01), hy, z_base + math.cos(a) * (rad_out - thick - 0.01)), 0.024, 0.024))
            dst.append(add_lofted_tube(f"CanopyRib_{hy}", r_pts, segments=8, cap_ends=True, material=m_rib))

    def _build_cart_frame_parts(include_kickstand=True):
        m_rope = _mat_2k("Mat_BC_Rope", "clay_plaster", tint=(0.64, 0.48, 0.28, 1.0), roughness_default=0.92, max_dim=512)
        m_sack = _mat_2k("Mat_BC_Sack", "clay_plaster", tint=(0.56, 0.41, 0.24, 1.0), roughness_default=0.90, max_dim=512)
        m_brass = make_pbr_tex_mat("Mat_BC_Brass", "chola_gold", metallic=0.84, roughness=0.30)
        m_iron = make_pbr_tex_mat("Mat_BC_FrameIron", "bronze_dark", metallic=0.82, roughness=0.46)
        fp = [
            add_box_pbr("CartBed", (1.44, 2.68, 0.14), (0, 0, 0.80), material=m_wd, bevel=0.025),
            add_box_pbr("LongBeamL", (0.11, 2.90, 0.12), (-0.54, -0.05, 0.68), material=m_dw, bevel=0.015),
            add_box_pbr("LongBeamR", (0.11, 2.90, 0.12), (0.54, -0.05, 0.68), material=m_dw, bevel=0.015),
            add_cyl_pbr("Axle", 0.062, 0.062, 1.94, 12, (0, 0.15, 0.68), (0, math.pi / 2, 0), material=m_dw, smooth=False),
            add_cyl_pbr("DraftPole", 0.058, 0.044, 2.15, 10, (0, -2.02, 0.64), (math.pi / 2 + 0.09, 0, 0), material=m_wd, smooth=False),
            add_box_pbr("YokeCrossbeam", (1.48, 0.12, 0.11), (0, -2.96, 0.54), material=m_dw, bevel=0.02),
            add_cyl_pbr("RearPushHandle", 0.038, 0.038, 1.38, 12, (0, 1.36, 1.06), (0, math.pi / 2, 0), material=m_wd),
        ]
        for sx in (-0.67, 0.67):
            for sz in (1.02, 1.24):
                fp.append(add_box_pbr(f"Rail_{sx}_{sz}", (0.065, 2.64, 0.075), (sx, 0.0, sz), material=m_dw, bevel=0.01))
            for sy in (-1.18, -0.42, 0.38, 1.22):
                fp.append(add_box_pbr(f"Stake_{sx}_{sy}", (0.075, 0.075, 0.54), (sx, sy, 1.04), material=m_wd, bevel=0.01))
        for ypx in (-0.54, -0.34, 0.34, 0.54):
            fp.append(add_cyl_pbr(f"YokePin_{ypx}", 0.020, 0.016, 0.34, 8, (ypx, -2.96, 0.42), material=m_dw))
        fp.append(add_cyl_pbr("YokeLashing", 0.072, 0.072, 0.18, 10, (0, -2.96, 0.54), material=m_rope))
        fp.append(add_cyl_pbr("FrontClamp", 0.072, 0.072, 0.14, 10, (0, -1.42, 0.70), (math.pi / 2, 0, 0), material=m_iron))
        _add_arched_canopy_shell(fp, -0.82, 1.06, 1.24, 0.72, 0.042, m_th, m_dw)
        # Earthy gunny/jute paddy sacks & brass water pot inside bed
        for idx_s, (sx, sy, sz, rot_z) in enumerate([(-0.24, 0.25, 1.01, 0.12), (0.22, 0.10, 1.02, -0.18), (0.0, 0.72, 1.01, 0.85)]):
            fp.append(add_sphere_pbr(f"PaddySack_{idx_s}", 0.26, 12, 8, (sx, sy, sz), (1.05, 1.48, 0.66), material=m_sack))
            fp.append(add_cyl_pbr(f"SackRope_{idx_s}", 0.22, 0.22, 0.04, 10, (sx, sy, sz + 0.02), (math.pi / 2, 0, rot_z), material=m_rope))
        fp.append(add_lathed_profile("CartBrassPot", [(0.08, 0), (0.19, 0.12), (0.16, 0.24), (0.09, 0.30), (0.12, 0.34)], 14, (-0.34, -0.52, 0.87), material=m_brass))
        if include_kickstand:
            fp.append(add_cyl_pbr("FrontRestProp", 0.032, 0.028, 0.58, 8, (0, -2.55, 0.29), (-0.18, 0, 0), material=m_dw))
        return fp

    def _join_at_world_origin(objs, name):
        joined = apply_and_join(objs, name)
        bpy.ops.object.select_all(action='DESELECT')
        joined.select_set(True)
        bpy.context.view_layer.objects.active = joined
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        return joined

    clear_scene()
    m_wd = _mat_2k("Mat_BC_Wd", "brown_planks_04", roughness_default=0.72, normal_str=1.3, max_dim=512)
    m_dw = _mat_2k("Mat_BC_DW", "dark_wooden_planks", roughness_default=0.74, normal_str=1.4, max_dim=512)
    m_th = _mat_2k("Mat_BC_Th", "reed_roof_03", roughness_default=0.90, max_dim=512)
    p = _build_cart_frame_parts(include_kickstand=True)
    for wx in (-0.90, 0.90):
        _add_cart_wheel_parts(p, wx, 0.15, 0.68)
    r = _save_and_export([_join_at_world_origin(p, "BullockCartV5")], MODELS_OUT / "bullock_cart.glb", "bullock_cart_v5.blend")
    print(f"  [{'OK' if r['valid'] else 'FAIL'}] bullock_cart.glb (V7): {r['triangles']} tris")

    # Separate moving-cart frame & origin-centered wheel so MovingCart.gd matches visually & physically!
    clear_scene()
    m_wd = _mat_2k("Mat_BCF_Wd", "brown_planks_04", roughness_default=0.72, normal_str=1.3, max_dim=512)
    m_dw = _mat_2k("Mat_BCF_DW", "dark_wooden_planks", roughness_default=0.74, normal_str=1.4, max_dim=512)
    m_th = _mat_2k("Mat_BCF_Th", "reed_roof_03", roughness_default=0.90, max_dim=512)
    rf = _save_and_export([_join_at_world_origin(_build_cart_frame_parts(include_kickstand=False), "BullockCartFrameV7")], MODELS_OUT / "bullock_cart_frame.glb", "bullock_cart_frame_v7.blend")
    print(f"  [{'OK' if rf['valid'] else 'FAIL'}] bullock_cart_frame.glb (V7): {rf['triangles']} tris")

    clear_scene()
    m_wd = _mat_2k("Mat_BCW_Wd", "brown_planks_04", roughness_default=0.72, normal_str=1.3, max_dim=512)
    m_dw = _mat_2k("Mat_BCW_DW", "dark_wooden_planks", roughness_default=0.74, normal_str=1.4, max_dim=512)
    m_th = _mat_2k("Mat_BCW_Th", "reed_roof_03", roughness_default=0.90, max_dim=512)
    wp_parts = []
    _add_cart_wheel_parts(wp_parts, 0.0, 0.0, 0.0)
    rw = _save_and_export([_join_at_world_origin(wp_parts, "BullockCartWheelV7")], MODELS_OUT / "bullock_cart_wheel.glb", "bullock_cart_wheel_v7.blend")
    print(f"  [{'OK' if rw['valid'] else 'FAIL'}] bullock_cart_wheel.glb (V7): {rw['triangles']} tris")

    # 3b. Handheld single woven grain basket for carrying villagers
    clear_scene()
    m_bsk = _mat_2k("Mat_CB_Reed", "reed_roof_03", roughness_default=0.88, max_dim=512)
    m_rim = _mat_2k("Mat_CB_Rim", "brown_planks_04", roughness_default=0.75, max_dim=512)
    m_gr = _mat_2k("Mat_CB_Grain", "clay_plaster", tint=(0.66, 0.50, 0.24, 1.0), roughness_default=0.90, max_dim=512)
    bsk = [
        add_lathed_profile("CarryBasketBody", [(0.14, -0.09), (0.21, 0.0), (0.23, 0.10), (0.20, 0.11), (0.12, -0.06)], 18, (0, 0, 0), material=m_bsk),
        add_lathed_profile("CarryBasketRim", [(0.215, 0.08), (0.245, 0.095), (0.22, 0.115), (0.195, 0.095)], 18, (0, 0, 0), material=m_rim),
        add_sphere_pbr("CarryGrainMound", 0.18, 12, 8, (0, 0, 0.05), (1.0, 1.0, 0.52), material=m_gr),
    ]
    rb = _save_and_export([apply_and_join(bsk, "CarryBasketV7")], MODELS_OUT / "carry_basket.glb", "carry_basket_v7.blend")
    print(f"  [{'OK' if rb['valid'] else 'FAIL'}] carry_basket.glb (V7): {rb['triangles']} tris")

    # 4. Inscription Stele (granite_tile_04 + carved relief finial)
    clear_scene()
    m_st = _mat_2k("Mat_IS_St", "granite_tile_04", roughness_default=0.78, normal_str=1.6)
    m_ms = _mat_2k("Mat_IS_Ms", "mossy_sandstone", roughness_default=0.84, normal_str=1.5)
    p = [
        add_box_pbr("StelePlinth", (1.65, 1.35, 0.42), (0, 0, 0.21), material=m_ms, bevel=0.06),
        add_box_pbr("SteleSlab", (1.16, 0.44, 2.20), (0, 0, 1.48), material=m_st, bevel=0.06),
        add_cyl_pbr("SteleArch", 0.56, 0.56, 0.44, 16, (0, 0, 2.55), (math.pi / 2, 0, 0), material=m_ms),
    ]
    r = _save_and_export([apply_and_join(p, "InscriptionSteleV5")], MODELS_OUT / "chola_inscription_stele.glb", "stele_v5.blend")
    print(f"  [{'OK' if r['valid'] else 'FAIL'}] chola_inscription_stele.glb (V5): {r['triangles']} tris")

    # 5. Ghat Steps (mossy sandstone steps descending into Kaveri river)
    clear_scene()
    m_ms = _mat_2k("Mat_GH_Ms", "mossy_sandstone", roughness_default=0.72, normal_str=1.55)
    m_st = _mat_2k("Mat_GH_St", "old_sandstone_02", roughness_default=0.78, normal_str=1.45)
    p = []
    for i in range(7):
        p.append(add_box_pbr(f"Step_{i}", (6.8, 0.96, 0.34), (0, -i * 0.92, 0.24 - i * 0.26), material=m_ms if i > 3 else m_st, bevel=0.04))
    for sx in (-3.6, 3.6):
        p.append(add_box_pbr(f"Wing_{sx}", (0.65, 6.8, 1.25), (sx, -2.7, -0.25), (0.28, 0, 0), material=m_ms, bevel=0.06))
    r = _save_and_export([apply_and_join(p, "GhatStepsV5")], MODELS_OUT / "ghat_steps.glb", "ghat_steps_v5.blend")
    print(f"  [{'OK' if r['valid'] else 'FAIL'}] ghat_steps.glb (V5): {r['triangles']} tris")


def build_grass_v5():
    """Organic 22-blade tapered curved grass cluster with vertex-color root-to-tip botanical shading."""
    clear_scene()
    mat = bpy.data.materials.new("Mat_GrassV5")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.74
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])

    rng = random.Random(5150)
    mesh = bpy.data.meshes.new("GrassV5_Mesh")
    obj = bpy.data.objects.new("GrassTuftV5", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    col_layer = bm.loops.layers.color.new("Col")
    c_root = (0.11, 0.19, 0.04, 1.0)
    c_mid  = (0.22, 0.37, 0.09, 1.0)
    c_tip  = (0.42, 0.56, 0.16, 1.0)

    def _set_col(face, vert_colors):
        for loop in face.loops:
            loop[col_layer] = vert_colors.get(loop.vert, c_mid)

    for i in range(22):
        ang = (i / 22.0) * math.tau + rng.uniform(-0.24, 0.24)
        rad = rng.uniform(0.01, 0.26)
        cx, cy = math.cos(ang) * rad, math.sin(ang) * rad
        h = rng.uniform(0.20, 0.52)
        w = rng.uniform(0.018, 0.030)
        lean = rng.uniform(0.10, 0.28)
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy * w, dx * w
        v0 = bm.verts.new((cx - px, cy - py, 0.0))
        v1 = bm.verts.new((cx + px, cy + py, 0.0))
        v2 = bm.verts.new((cx + dx * lean * 0.45 + px * 0.65, cy + dy * lean * 0.45 + py * 0.65, h * 0.52))
        v3 = bm.verts.new((cx + dx * lean * 0.45 - px * 0.65, cy + dy * lean * 0.45 - py * 0.65, h * 0.52))
        v4 = bm.verts.new((cx + dx * lean, cy + dy * lean, h))
        cmap = {v0: c_root, v1: c_root, v2: c_mid, v3: c_mid, v4: c_tip}
        f1 = bm.faces.new((v0, v1, v2, v3))
        f2 = bm.faces.new((v3, v2, v4))
        _set_col(f1, cmap)
        _set_col(f2, cmap)
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(obj, 1.0); obj.data.materials.append(mat)
    res = export_glb_clean(str(MODELS_OUT / "grass_tuft.glb"), [obj])
    print(f"  [{'OK' if res['valid'] else 'FAIL'}] grass_tuft.glb (V5): {res['triangles']} tris")


def main():
    ensure_dir(str(MODELS_OUT))
    if "--only-props" in sys.argv:
        build_props_v5()
        return
    build_house_a_v5()
    build_house_b_v5()
    build_house_c_v5()
    build_palms_v5()
    build_props_v5()
    build_grass_v5()


if __name__ == "__main__":
    main()
