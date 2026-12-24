"""Graphics V2 World Assets:
- Modest faithful 3-tier Rajarajan Tiruvasal entrance Gopuram (distinct from soaring Vimana!)
- 3 varied Chola house architectures (A: wide tiled thinnai, B: narrow palm-thatch artisan, C: L-shaped merchant)
- Market & living-world props: weighing_scale, cloth_bundles, produce_baskets, wood_bench, drain_stone,
  bullock_cart_frame + bullock_cart_wheel (for moving rolling cart!)
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from pbr_utils import (
    clear_scene,
    ensure_dir,
    make_pbr_tex_mat,
    add_box_pbr,
    add_cyl_pbr,
    add_sphere_pbr,
    add_lathed_profile,
    assign_box_uvs,
    apply_and_join,
    export_glb_clean,
)


def _save(b_dir, nm):
    ensure_dir(b_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(b_dir, nm))


def build_gopuram_rajarajan(out_glb, b_dir):
    """Faithful modest 3-tier Rajarajan Tiruvasal entrance gateway (intentionally shorter than the 66m Sri Vimana!)."""
    clear_scene()
    m_gran = make_pbr_tex_mat("Mat_GopG", "granite_chola", roughness=0.82, normal_strength=1.3, uv_scale=(0.6, 0.6))
    m_moss = make_pbr_tex_mat("Mat_GopM", "granite_moss", roughness=0.85, normal_strength=1.25, uv_scale=(0.6, 0.6))
    m_wood = make_pbr_tex_mat("Mat_GopW", "teak_wood", roughness=0.68)
    m_bronze = make_pbr_tex_mat("Mat_GopB", "bronze_dark", metallic=0.84, roughness=0.34)

    p = []
    # Lower granite gateway piers with recessed Dvarapala niches & open carved teak doors
    for sx in (-6.2, 6.2):
        p.append(add_box_pbr(f"Pier_{sx}", (6.4, 8.6, 7.6), (sx, 0, 3.8), material=m_gran, uv_scale=0.18))
        p.append(add_box_pbr(f"Base_{sx}", (7.0, 9.2, 1.1), (sx, 0, 0.55), material=m_moss, uv_scale=0.22))
        # Dvarapala niche pilasters on outer face
        p.append(add_box_pbr(f"NicheL_{sx}", (0.7, 0.7, 5.2), (sx - 1.4, -4.5, 3.6), material=m_moss))
        p.append(add_box_pbr(f"NicheR_{sx}", (0.7, 0.7, 5.2), (sx + 1.4, -4.5, 3.6), material=m_moss))
        p.append(add_box_pbr(f"NicheCap_{sx}", (3.5, 0.9, 0.65), (sx, -4.55, 6.3), material=m_moss))
    p.append(add_box_pbr("GateDoorL", (0.28, 2.1, 5.8), (-2.85, 0, 2.9), material=m_wood))
    p.append(add_box_pbr("GateDoorR", (0.28, 2.1, 5.8), (2.85, 0, 2.9), material=m_wood))
    p.append(add_box_pbr("Lintel", (19.6, 9.6, 1.9), (0, 0, 8.4), material=m_moss, uv_scale=0.2))

    # ONLY 3 historic receding tiers (Rajarajan Tiruvasal proportions — lets the towering 13-tier Sri Vimana soar behind!)
    z_cur = 9.4
    wx, wy = 17.6, 8.8
    for t in range(3):
        h = 2.3 - t * 0.22
        p.append(add_box_pbr(f"T_{t}", (wx, wy, h), (0, 0, z_cur + h * 0.5), material=m_gran, uv_scale=0.24))
        p.append(add_box_pbr(f"B_{t}", (wx + 0.8, wy + 0.8, 0.38), (0, 0, z_cur + h), material=m_moss))
        for k in range(-2, 3):
            ox = k * wx * 0.18
            p.append(add_box_pbr(f"K_{t}_{k}", (wx * 0.10, 0.5, h * 0.66), (ox, -wy * 0.52, z_cur + h * 0.44), material=m_moss))
        z_cur += h
        wx *= 0.83
        wy *= 0.82

    # Barrel-vaulted Sala roof + modest aged bronze kalasams
    p.append(add_cyl_pbr("Sala", wy * 0.62, wy * 0.62, wx * 1.06, 14, (0, 0, z_cur + 0.8), (0, math.pi / 2, 0), material=m_moss))
    for i in range(-2, 3):
        kp = [(0.22, 0), (0.12, 0.35), (0.16, 0.68), (0.04, 1.15)]
        p.append(add_lathed_profile(f"Kal_{i}", kp, 10, (i * wx * 0.16, 0, z_cur + wy * 0.60), material=m_bronze))

    merged = apply_and_join(p, "GopuramRajarajan")
    _save(b_dir, "gopuram_rajarajan.blend")
    return export_glb_clean(out_glb, [merged])


def build_house_b_thatch(out_glb, b_dir):
    """Narrow artisan Chola house with woven palm-leaf thatch roof, mud plinth & lattice window."""
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_HB_Plaster", "lime_plaster", tint_color=(0.88, 0.82, 0.72, 1.0), roughness=0.88)
    m_mud = make_pbr_tex_mat("Mat_HB_Mud", "earth_road", roughness=0.92)
    m_thatch = make_pbr_tex_mat("Mat_HB_Thatch", "woven_thatch", roughness=0.90, normal_strength=1.45)
    m_wood = make_pbr_tex_mat("Mat_HB_Wood", "teak_wood", roughness=0.68)

    p = [
        add_box_pbr("Plinth", (6.4, 6.2, 0.55), (0, 0, 0.275), material=m_mud, uv_scale=0.4),
        add_box_pbr("Walls", (5.8, 5.4, 2.75), (0, 0, 1.92), material=m_plaster, uv_scale=0.35),
        add_box_pbr("Door", (1.1, 0.18, 2.0), (0, -2.74, 1.55), material=m_wood),
        add_box_pbr("VerandaBase", (6.4, 1.9, 0.45), (0, -3.7, 0.225), material=m_mud),
    ]
    for px in (-2.8, 2.8):
        p.append(add_cyl_pbr(f"P_{px}", 0.10, 0.09, 2.35, 8, (px, -4.4, 1.62), material=m_wood))
    mesh = bpy.data.meshes.new("Thatch_Mesh")
    rf = bpy.data.objects.new("ThatchRoof", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry, z0, z1 = 3.8, 4.1, 3.15, 5.35
    v0 = bm.verts.new((-rx, -ry - 0.8, z0 - 0.35)); v1 = bm.verts.new((rx, -ry - 0.8, z0 - 0.35))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.36); rf.data.materials.append(m_thatch)
    p.append(rf)
    merged = apply_and_join(p, "CholaHouseB_Thatch")
    _save(b_dir, "chola_house_b.blend")
    return export_glb_clean(out_glb, [merged])


def build_house_c_merchant(out_glb, b_dir):
    """L-shaped wealthy Chola merchant house with taller terracotta roof, timber balcony band & awning."""
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_HC_Plaster", "lime_plaster", tint_color=(0.94, 0.88, 0.78, 1.0), roughness=0.86)
    m_stone = make_pbr_tex_mat("Mat_HC_Stone", "granite_moss", roughness=0.84)
    m_tile = make_pbr_tex_mat("Mat_HC_Tile", "terracotta_tiles", tint_color=(0.76, 0.66, 0.60, 1.0), roughness=0.80, normal_strength=1.55)
    m_wood = make_pbr_tex_mat("Mat_HC_Wood", "teak_wood", roughness=0.64)
    m_cloth = make_pbr_tex_mat("Mat_HC_Cloth", "royal_silk", tint_color=(0.90, 0.78, 0.68, 1.0), roughness=0.72)

    p = [
        add_box_pbr("Plinth", (10.6, 8.6, 0.85), (0, 0, 0.425), material=m_stone),
        add_box_pbr("MainHall", (10.0, 7.6, 4.15), (0, 0, 2.92), material=m_plaster),
        add_box_pbr("Wing", (4.6, 4.2, 2.75), (3.6, -5.2, 2.20), material=m_plaster),
        add_box_pbr("WingPlinth", (5.0, 4.6, 0.82), (3.6, -5.2, 0.41), material=m_stone),
        add_box_pbr("Door", (1.6, 0.22, 2.55), (-1.4, -3.84, 2.12), material=m_wood),
        add_box_pbr("Frieze", (10.3, 8.0, 0.24), (0, 0, 5.0), material=m_wood),
        add_box_pbr("Awning", (6.2, 2.3, 0.14), (-2.0, -4.9, 3.5), (0.24, 0, 0), material=m_cloth),
    ]
    for px in (-4.4, -1.8, 0.8):
        p.append(add_cyl_pbr(f"AP_{px}", 0.10, 0.09, 2.75, 8, (px, -5.8, 2.2), material=m_wood))
    mesh = bpy.data.meshes.new("TileRoofC_Mesh")
    rf = bpy.data.objects.new("TileRoofC", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry, z0, z1 = 5.7, 4.6, 5.08, 7.55
    v0 = bm.verts.new((-rx, -ry, z0)); v1 = bm.verts.new((rx, -ry, z0))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.34); rf.data.materials.append(m_tile)
    p.append(rf)
    p.append(add_box_pbr("WingFrieze", (4.9, 4.4, 0.18), (3.6, -5.2, 3.66), material=m_wood))
    p.append(add_box_pbr("WingRoof", (5.5, 5.2, 0.24), (3.6, -5.2, 4.26), (0.18, 0, 0), material=m_tile))
    merged = apply_and_join(p, "CholaHouseC_Merchant")
    _save(b_dir, "chola_house_c.blend")
    return export_glb_clean(out_glb, [merged])


def build_market_props(m_dir, b_dir):
    results = []
    # Weighing balance scale (copper + wood)
    clear_scene()
    m_cu = make_pbr_tex_mat("Mat_ScaleCopper", "copper_aged", metallic=0.88, roughness=0.32)
    m_wd = make_pbr_tex_mat("Mat_ScaleWood", "teak_wood", roughness=0.66)
    p = [
        add_box_pbr("Base", (0.42, 0.28, 0.06), (0, 0, 0.03), material=m_wd),
        add_cyl_pbr("Post", 0.025, 0.02, 0.65, 8, (0, 0, 0.36), material=m_cu),
        add_box_pbr("Beam", (0.68, 0.03, 0.03), (0, 0, 0.66), material=m_cu),
        add_cyl_pbr("PanL", 0.14, 0.09, 0.05, 12, (-0.30, 0, 0.36), material=m_cu),
        add_cyl_pbr("PanR", 0.14, 0.09, 0.05, 12, (0.30, 0, 0.36), material=m_cu),
        add_cyl_pbr("StrL", 0.008, 0.008, 0.30, 6, (-0.30, 0, 0.51), material=m_cu),
        add_cyl_pbr("StrR", 0.008, 0.008, 0.30, 6, (0.30, 0, 0.51), material=m_cu),
    ]
    results.append(export_glb_clean(os.path.join(m_dir, "weighing_scale.glb"), [apply_and_join(p, "WeighingScale")]))

    # Rolled cloth bundles (cotton + royal silk)
    clear_scene()
    m_ct = make_pbr_tex_mat("Mat_BundleCt", "cotton_cloth", roughness=0.84)
    m_sk = make_pbr_tex_mat("Mat_BundleSk", "royal_silk", roughness=0.62)
    m_oc = make_pbr_tex_mat("Mat_BundleOc", "cotton_cloth", tint_color=(0.82, 0.62, 0.34, 1.0), roughness=0.82)
    p = [
        add_cyl_pbr("R1", 0.16, 0.16, 0.95, 14, (0, 0, 0.16), (0, math.pi / 2, 0), material=m_ct),
        add_cyl_pbr("R2", 0.15, 0.15, 0.92, 14, (0, 0.28, 0.15), (0, math.pi / 2, 0), material=m_sk),
        add_cyl_pbr("R3", 0.14, 0.14, 0.88, 14, (0.04, 0.14, 0.38), (0, math.pi / 2, 0.12), material=m_oc),
    ]
    results.append(export_glb_clean(os.path.join(m_dir, "cloth_bundles.glb"), [apply_and_join(p, "ClothBundles")]))

    # Woven produce baskets
    clear_scene()
    m_th = make_pbr_tex_mat("Mat_BaskTh", "woven_thatch", roughness=0.90)
    m_gr = make_pbr_tex_mat("Mat_BaskGrain", "earth_road", tint_color=(0.95, 0.88, 0.62, 1.0), roughness=0.92)
    m_sp = make_pbr_tex_mat("Mat_BaskSpice", "terracotta_tiles", tint_color=(0.95, 0.72, 0.32, 1.0), roughness=0.86)
    p = []
    for ox, oy, sc, mf in ((0, 0, 1.0, m_gr), (0.72, 0.22, 0.82, m_sp), (-0.62, 0.30, 0.76, m_gr)):
        p.append(add_cyl_pbr(f"B_{ox}", 0.26 * sc, 0.36 * sc, 0.34 * sc, 14, (ox, oy, 0.17 * sc), material=m_th))
        p.append(add_sphere_pbr(f"F_{ox}", 0.30 * sc, 12, 8, (ox, oy, 0.31 * sc), (1.0, 1.0, 0.35), material=mf))
    results.append(export_glb_clean(os.path.join(m_dir, "produce_baskets.glb"), [apply_and_join(p, "ProduceBaskets")]))

    # Wooden village bench
    clear_scene()
    m_wd = make_pbr_tex_mat("Mat_BenchWood", "teak_wood", roughness=0.68)
    p = [
        add_box_pbr("Seat", (1.65, 0.44, 0.08), (0, 0, 0.46), material=m_wd, bevel=0.015),
        add_box_pbr("LegL", (0.10, 0.38, 0.46), (-0.68, 0, 0.23), material=m_wd),
        add_box_pbr("LegR", (0.10, 0.38, 0.46), (0.68, 0, 0.23), material=m_wd),
    ]
    results.append(export_glb_clean(os.path.join(m_dir, "wood_bench.glb"), [apply_and_join(p, "WoodBench")]))

    # Separate moving bullock cart frame + wheel for animated rolling village cart!
    clear_scene()
    m_wd = make_pbr_tex_mat("Mat_MC_Wood", "teak_wood", roughness=0.72)
    m_th = make_pbr_tex_mat("Mat_MC_Thatch", "woven_thatch", roughness=0.90)
    p = [
        add_box_pbr("Bed", (1.52, 2.95, 0.16), (0, 0, 0.72), material=m_wd),
        add_box_pbr("SideL", (0.10, 2.85, 0.54), (-0.74, 0, 1.01), material=m_wd),
        add_box_pbr("SideR", (0.10, 2.85, 0.54), (0.74, 0, 1.01), material=m_wd),
        add_box_pbr("Axle", (2.06, 0.12, 0.12), (0, 0.1, 0.62), material=m_wd),
        add_cyl_pbr("Canopy", 0.80, 0.80, 2.48, 14, (0, 0.25, 1.36), (math.pi / 2, 0, 0), material=m_th),
        add_cyl_pbr("ShaftL", 0.048, 0.038, 2.1, 8, (-0.42, -2.3, 0.76), (math.pi / 2 + 0.06, 0, 0), material=m_wd),
        add_cyl_pbr("ShaftR", 0.048, 0.038, 2.1, 8, (0.42, -2.3, 0.76), (math.pi / 2 + 0.06, 0, 0), material=m_wd),
        add_box_pbr("Yoke", (1.52, 0.10, 0.10), (0, -3.28, 0.84), material=m_wd),
    ]
    results.append(export_glb_clean(os.path.join(m_dir, "bullock_cart_frame.glb"), [apply_and_join(p, "BullockCartFrame")]))

    clear_scene()
    m_ir = make_pbr_tex_mat("Mat_MCW_Iron", base_color=(0.15, 0.14, 0.13, 1.0), metallic=0.80, roughness=0.48)
    m_wd = make_pbr_tex_mat("Mat_MCW_Wood", "teak_wood", roughness=0.72)
    pw = [
        add_cyl_pbr("Rim", 0.62, 0.62, 0.12, 20, (0, 0, 0), (0, math.pi / 2, 0), material=m_ir),
        add_cyl_pbr("Hub", 0.13, 0.13, 0.20, 12, (0, 0, 0), (0, math.pi / 2, 0), material=m_wd),
    ]
    for i in range(8):
        pw.append(add_box_pbr(f"Sp_{i}", (0.10, 0.06, 1.15), (0, 0, 0), (i * math.pi / 4.0, 0, 0), material=m_wd))
    results.append(export_glb_clean(os.path.join(m_dir, "bullock_cart_wheel.glb"), [apply_and_join(pw, "BullockCartWheel")]))

    return results


def main():
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj_root, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj_root, "blender", "environments"))

    res = []
    res.append(build_gopuram_rajarajan(os.path.join(m_dir, "gopuram_rajarajan.glb"), b_dir))
    res.append(build_house_b_thatch(os.path.join(m_dir, "chola_house_b.glb"), b_dir))
    res.append(build_house_c_merchant(os.path.join(m_dir, "chola_house_c.glb"), b_dir))
    res.extend(build_market_props(m_dir, b_dir))
    for r in res:
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {r['file']}: {r['triangles']} tris, {r['bytes']} bytes")


if __name__ == "__main__":
    main()
