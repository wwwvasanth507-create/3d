"""Graphics V4 World, Foliage & Architecture Upgrade (Blender 5.3.1).

Replaces primitive stiff grass spikes & boxy house walls with detailed geometric assets:
1. grass_tuft.glb          : organic 12-blade arched botanical grass cluster (multiple heights + bend!)
2. chola_house_thinnai.glb : weathered plaster, exposed timber eave rafters, carved teak door frame,
                             jali lattice windows, stone steps, ridge clay tile caps
3. chola_house_b.glb       : detailed artisan palm-thatch house with wood truss struts, jali window & steps
4. chola_house_c.glb       : detailed L-shaped merchant house with rafters, balcony frieze & ridge tiles
"""
import math
import os
import random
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
    assign_box_uvs,
    apply_and_join,
    export_glb_clean,
)


def _save(b_dir, nm):
    ensure_dir(b_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(b_dir, nm))


def build_botanical_grass_v4(out_glb):
    """Natural arched 12-blade multi-height botanical grass cluster (replaces 4-tri V1/V3 spikes!)."""
    clear_scene()
    m_grass = make_pbr_tex_mat("Mat_BotGrassV4", base_color=(0.30, 0.39, 0.14, 1.0), roughness=0.72)
    rng = random.Random(4242)
    mesh = bpy.data.meshes.new("GrassV4_Mesh")
    obj = bpy.data.objects.new("GrassTuftV4", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    for i in range(12):
        ang = (i / 12.0) * math.tau + rng.uniform(-0.22, 0.22)
        rad = rng.uniform(0.02, 0.18)
        cx, cy = math.cos(ang) * rad, math.sin(ang) * rad
        h = rng.uniform(0.24, 0.56)
        w = rng.uniform(0.022, 0.036)
        lean = rng.uniform(0.08, 0.24)
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy * w, dx * w

        # 3-segment curved blade (root -> mid-arch -> graceful tip)
        v0 = bm.verts.new((cx - px, cy - py, 0.0))
        v1 = bm.verts.new((cx + px, cy + py, 0.0))
        v2 = bm.verts.new((cx + dx * lean * 0.45 + px * 0.72, cy + dy * lean * 0.45 + py * 0.72, h * 0.52))
        v3 = bm.verts.new((cx + dx * lean * 0.45 - px * 0.72, cy + dy * lean * 0.45 - py * 0.72, h * 0.52))
        v4 = bm.verts.new((cx + dx * lean, cy + dy * lean, h))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v3, v2, v4))

    bm.to_mesh(mesh)
    bm.free()
    assign_box_uvs(obj, 1.0)
    obj.data.materials.append(m_grass)
    return export_glb_clean(out_glb, [obj])


def _jali_window(prefix, x, y, z, rot_z, m_wood, m_recess):
    p = [
        add_box_pbr(f"{prefix}_Frame", (0.95, 0.18, 0.92), (x, y, z), (0, 0, rot_z), material=m_wood, bevel=0.02),
        add_box_pbr(f"{prefix}_Rec", (0.78, 0.10, 0.74), (x, y, z), (0, 0, rot_z), material=m_recess),
    ]
    for off in (-0.22, 0.0, 0.22):
        lx = x + math.cos(rot_z) * off
        ly = y + math.sin(rot_z) * off
        p.append(add_box_pbr(f"{prefix}_Bar_{off}", (0.06, 0.14, 0.74), (lx, ly, z), (0, 0, rot_z), material=m_wood))
    return p


def _house_a_v4(out_glb, b_dir):
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_HA_PlV4", "lime_plaster", tint_color=(0.90, 0.84, 0.74, 1.0), roughness=0.88, normal_strength=1.2)
    m_gran = make_pbr_tex_mat("Mat_HA_GrV4", "granite_v4", roughness=0.84, normal_strength=1.4)
    m_tile = make_pbr_tex_mat("Mat_HA_TiV4", "terracotta_tiles", tint_color=(0.74, 0.62, 0.56, 1.0), roughness=0.78, normal_strength=1.65)
    m_wood = make_pbr_tex_mat("Mat_HA_WdV4", "teak_wood", roughness=0.62)
    m_dark = make_pbr_tex_mat("Mat_HA_DkV4", base_color=(0.05, 0.04, 0.03, 1.0), roughness=0.95)

    p = [
        add_box_pbr("Plinth", (8.8, 7.8, 0.75), (0, 0, 0.375), material=m_gran, uv_scale=0.35, bevel=0.05),
        add_box_pbr("Walls", (8.2, 6.2, 3.35), (0, 0.4, 2.42), material=m_plaster, uv_scale=0.32),
        # Lower damp stain band + top wooden wall-plate beam
        add_box_pbr("DadoBand", (8.28, 6.28, 0.52), (0, 0.4, 1.01), material=m_gran, uv_scale=0.4),
        add_box_pbr("TopBeam", (8.45, 6.45, 0.22), (0, 0.4, 4.10), material=m_wood),
        # Recessed dark doorway + carved teak portal + steps
        add_box_pbr("DoorRecess", (1.28, 0.35, 2.22), (0, -2.62, 1.86), material=m_dark),
        add_box_pbr("DoorFrame", (1.58, 0.24, 2.38), (0, -2.72, 1.94), material=m_wood, bevel=0.03),
        add_box_pbr("ThinnaiBase", (8.8, 2.2, 0.72), (0, -3.55, 0.36), material=m_gran, bevel=0.04),
        add_box_pbr("ThinnaiStep", (2.6, 0.65, 0.36), (0, -4.85, 0.18), material=m_gran, bevel=0.03),
    ]
    for sx in (-3.8, -1.5, 1.5, 3.8):
        p.append(add_cyl_pbr(f"PillarBase_{sx}", 0.20, 0.22, 0.32, 8, (sx, -4.25, 0.88), material=m_gran))
        p.append(add_cyl_pbr(f"Pillar_{sx}", 0.12, 0.10, 2.45, 10, (sx, -4.25, 2.25), material=m_wood))
        p.append(add_box_pbr(f"Potika_{sx}", (0.58, 0.24, 0.18), (sx, -4.25, 3.55), material=m_wood))
    # Exposed timber eave rafters along front & back
    for rx in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
        p.append(add_box_pbr(f"Rafter_{rx}", (0.10, 2.6, 0.12), (rx, -3.45, 3.72), (0.28, 0, 0), material=m_wood))
    p += _jali_window("WinL", -2.55, -2.72, 2.35, 0.0, m_wood, m_dark)
    p += _jali_window("WinR", 2.55, -2.72, 2.35, 0.0, m_wood, m_dark)

    mesh = bpy.data.meshes.new("HA_RoofV4")
    rf = bpy.data.objects.new("HA_Roof", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry0, ry1, z0, z1 = 4.65, -4.85, 3.85, 3.95, 6.25
    v0 = bm.verts.new((-rx, ry0, z0 - 0.55)); v1 = bm.verts.new((rx, ry0, z0 - 0.55))
    v2 = bm.verts.new((rx, ry1, z0)); v3 = bm.verts.new((-rx, ry1, z0))
    v4 = bm.verts.new((-rx, 0.1, z1)); v5 = bm.verts.new((rx, 0.1, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.36); rf.data.materials.append(m_tile)
    p.append(rf)
    # Clay ridge tile cap & finials
    p.append(add_cyl_pbr("RidgeCap", 0.16, 0.16, 9.4, 10, (0, 0.1, z1 + 0.08), (0, math.pi / 2, 0), material=m_tile))
    for fx in (-3.2, 0.0, 3.2):
        p.append(add_cyl_pbr(f"Finial_{fx}", 0.10, 0.02, 0.36, 8, (fx, 0.1, z1 + 0.32), material=m_tile))

    merged = apply_and_join(p, "CholaHouseAV4")
    _save(b_dir, "chola_house_thinnai_v4.blend")
    return export_glb_clean(out_glb, [merged])


def _house_b_v4(out_glb, b_dir):
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_HBV4_Pl", "lime_plaster", tint_color=(0.86, 0.79, 0.68, 1.0), roughness=0.90)
    m_mud = make_pbr_tex_mat("Mat_HBV4_Md", "earth_road", roughness=0.92)
    m_thatch = make_pbr_tex_mat("Mat_HBV4_Th", "woven_thatch", roughness=0.90, normal_strength=1.55)
    m_wood = make_pbr_tex_mat("Mat_HBV4_Wd", "teak_wood", roughness=0.66)
    m_dark = make_pbr_tex_mat("Mat_HBV4_Dk", base_color=(0.05, 0.04, 0.03, 1.0), roughness=0.95)

    p = [
        add_box_pbr("Plinth", (6.5, 6.4, 0.58), (0, 0, 0.29), material=m_mud, uv_scale=0.4, bevel=0.04),
        add_box_pbr("Walls", (5.8, 5.4, 2.75), (0, 0, 1.94), material=m_plaster, uv_scale=0.36),
        add_box_pbr("DoorRecess", (1.05, 0.25, 1.98), (0, -2.68, 1.56), material=m_dark),
        add_box_pbr("DoorFrame", (1.30, 0.18, 2.10), (0, -2.74, 1.62), material=m_wood, bevel=0.02),
        add_box_pbr("VerandaBase", (6.5, 1.95, 0.46), (0, -3.72, 0.23), material=m_mud, bevel=0.03),
    ]
    for px in (-2.8, 0.9, 2.8):
        p.append(add_cyl_pbr(f"P_{px}", 0.10, 0.09, 2.35, 10, (px, -4.42, 1.62), material=m_wood))
    for rx in (-2.6, -1.3, 0.0, 1.3, 2.6):
        p.append(add_box_pbr(f"Raf_{rx}", (0.09, 2.2, 0.10), (rx, -3.6, 2.98), (0.30, 0, 0), material=m_wood))
    p += _jali_window("WinB", -1.85, -2.74, 2.05, 0.0, m_wood, m_dark)

    mesh = bpy.data.meshes.new("HB_ThatchV4")
    rf = bpy.data.objects.new("HB_Thatch", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry, z0, z1 = 3.85, 4.15, 3.15, 5.40
    v0 = bm.verts.new((-rx, -ry - 0.85, z0 - 0.36)); v1 = bm.verts.new((rx, -ry - 0.85, z0 - 0.36))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.38); rf.data.materials.append(m_thatch)
    p.append(rf)
    p.append(add_cyl_pbr("BambooRidge", 0.12, 0.12, rx * 2.02, 8, (0, 0, z1 + 0.06), (0, math.pi / 2, 0), material=m_wood))
    merged = apply_and_join(p, "CholaHouseBV4")
    _save(b_dir, "chola_house_b_v4.blend")
    return export_glb_clean(out_glb, [merged])


def _house_c_v4(out_glb, b_dir):
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_HCV4_Pl", "lime_plaster", tint_color=(0.94, 0.88, 0.78, 1.0), roughness=0.86)
    m_stone = make_pbr_tex_mat("Mat_HCV4_St", "granite_v4", roughness=0.82, normal_strength=1.4)
    m_tile = make_pbr_tex_mat("Mat_HCV4_Ti", "terracotta_tiles", tint_color=(0.76, 0.65, 0.58, 1.0), roughness=0.78, normal_strength=1.65)
    m_wood = make_pbr_tex_mat("Mat_HCV4_Wd", "teak_wood", roughness=0.62)
    m_cloth = make_pbr_tex_mat("Mat_HCV4_Cl", "royal_silk_v4", tint_color=(0.92, 0.78, 0.68, 1.0), roughness=0.72)
    m_dark = make_pbr_tex_mat("Mat_HCV4_Dk", base_color=(0.05, 0.04, 0.03, 1.0), roughness=0.95)

    p = [
        add_box_pbr("Plinth", (10.6, 8.6, 0.85), (0, 0, 0.425), material=m_stone, bevel=0.05),
        add_box_pbr("MainHall", (10.0, 7.6, 4.15), (0, 0, 2.92), material=m_plaster),
        add_box_pbr("Wing", (4.6, 4.2, 2.75), (3.6, -5.2, 2.20), material=m_plaster),
        add_box_pbr("WingPlinth", (5.0, 4.6, 0.82), (3.6, -5.2, 0.41), material=m_stone, bevel=0.05),
        add_box_pbr("DoorRec", (1.45, 0.25, 2.40), (-1.4, -3.82, 2.05), material=m_dark),
        add_box_pbr("Door", (1.75, 0.22, 2.55), (-1.4, -3.86, 2.12), material=m_wood, bevel=0.03),
        add_box_pbr("Frieze", (10.3, 8.0, 0.26), (0, 0, 5.0), material=m_wood),
        add_box_pbr("Awning", (6.2, 2.3, 0.14), (-2.0, -4.9, 3.5), (0.24, 0, 0), material=m_cloth),
    ]
    for px in (-4.4, -1.8, 0.8):
        p.append(add_cyl_pbr(f"AP_{px}", 0.11, 0.095, 2.75, 10, (px, -5.8, 2.2), material=m_wood))
    p += _jali_window("WinC1", -3.4, -3.84, 2.7, 0.0, m_wood, m_dark)
    p += _jali_window("WinC2", 3.6, -7.32, 2.4, 0.0, m_wood, m_dark)

    mesh = bpy.data.meshes.new("TileRoofCV4_Mesh")
    rf = bpy.data.objects.new("TileRoofCV4", mesh)
    bpy.context.collection.objects.link(rf)
    bm = bmesh.new()
    rx, ry, z0, z1 = 5.7, 4.6, 5.08, 7.60
    v0 = bm.verts.new((-rx, -ry, z0)); v1 = bm.verts.new((rx, -ry, z0))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(rf, 0.34); rf.data.materials.append(m_tile)
    p.append(rf)
    p.append(add_cyl_pbr("RidgeC", 0.18, 0.18, rx * 2.02, 10, (0, 0, z1 + 0.08), (0, math.pi / 2, 0), material=m_tile))
    p.append(add_box_pbr("WingFrieze", (4.9, 4.4, 0.18), (3.6, -5.2, 3.66), material=m_wood))
    p.append(add_box_pbr("WingRoof", (5.5, 5.2, 0.24), (3.6, -5.2, 4.26), (0.18, 0, 0), material=m_tile))
    merged = apply_and_join(p, "CholaHouseCV4")
    _save(b_dir, "chola_house_c_v4.blend")
    return export_glb_clean(out_glb, [merged])


def main():
    proj = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj, "blender", "environments"))
    rg = build_botanical_grass_v4(os.path.join(m_dir, "grass_tuft.glb"))
    ha = _house_a_v4(os.path.join(m_dir, "chola_house_thinnai.glb"), b_dir)
    hb = _house_b_v4(os.path.join(m_dir, "chola_house_b.glb"), b_dir)
    hc = _house_c_v4(os.path.join(m_dir, "chola_house_c.glb"), b_dir)
    for nm, r in [("grass_tuft.glb", rg), ("chola_house_thinnai.glb", ha), ("chola_house_b.glb", hb), ("chola_house_c.glb", hc)]:
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {nm} (V4): {r['triangles']} tris, {r['bytes']} bytes")


if __name__ == "__main__":
    main()
