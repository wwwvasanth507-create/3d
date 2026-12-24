"""Build detailed PBR-textured Chola architecture, props, and natural vegetation (Blender 5.3.1).

Replaces all flat solid-color low-poly placeholders with 1024px normal/roughness/albedo PBR assets:
- brihadeeswarar_temple.glb, gopuram_chola.glb, chola_house_thinnai.glb
- chola_inscription_stele.glb, training_post.glb, oil_lamp_vilakku.glb
- New props: bullock_cart.glb, market_stall.glb, village_well.glb, clay_pots.glb,
  grain_storage.glb, stone_wall.glb, ghat_steps.glb
- New vegetation: coconut_palm.glb, coconut_palm_b.glb, tree_broadleaf.glb,
  tree_neem_b.glb, shrub_cluster.glb, grass_tuft.glb, canal_reed.glb, rock_boulder.glb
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
from mathutils import Vector, Matrix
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
    assign_planar_y_uvs,
    smooth_obj,
    apply_and_join,
    export_glb_clean,
)


def _save(b_dir, name):
    ensure_dir(b_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(b_dir, name))


def build_temple(out_glb, b_dir):
    clear_scene()
    m_granite = make_pbr_tex_mat("Mat_TempleGranite", "granite_chola", roughness=0.80, normal_strength=1.25, uv_scale=(0.55, 0.55))
    m_plinth = make_pbr_tex_mat("Mat_TemplePlinth", "granite_moss", roughness=0.84, normal_strength=1.2, uv_scale=(0.6, 0.6))
    m_gold = make_pbr_tex_mat("Mat_TempleGold", "chola_gold", metallic=0.92, roughness=0.22, normal_strength=0.7)
    m_nandi = make_pbr_tex_mat("Mat_NandiStone", "granite_chola", tint_color=(0.76, 0.72, 0.66, 1.0), roughness=0.72)
    m_dark = make_pbr_tex_mat("Mat_Sanctum", base_color=(0.04, 0.03, 0.02, 1.0), roughness=0.95)

    p = []
    # Stepped Adhishthana moldings
    p.append(add_box_pbr("Base1", (36.0, 58.0, 1.2), (0, 6.0, 0.6), material=m_plinth, uv_scale=0.14))
    p.append(add_box_pbr("Base2", (34.4, 56.4, 1.3), (0, 6.0, 1.85), material=m_granite, uv_scale=0.16))
    # Garbhagriha sanctum + deep pilasters & cornice bands
    p.append(add_box_pbr("Sanctum", (22.0, 22.0, 10.6), (0, -8.0, 7.8), material=m_granite, uv_scale=0.14))
    p.append(add_box_pbr("SanctumCornice", (24.0, 24.0, 1.1), (0, -8.0, 13.3), material=m_plinth, uv_scale=0.18))
    for off in (-9.2, -5.0, 0.0, 5.0, 9.2):
        for loc, sz in (
            ((off, -19.25, 7.8), (1.2, 0.9, 10.2)),
            ((off, 3.25, 7.8), (1.2, 0.9, 10.2)),
            ((11.25, -8.0 + off, 7.8), (0.9, 1.2, 10.2)),
            ((-11.25, -8.0 + off, 7.8), (0.9, 1.2, 10.2)),
        ):
            p.append(add_box_pbr(f"Pil_{loc}", sz, loc, material=m_plinth, uv_scale=0.25))

    # 13 soaring pyramidal Srivimana tiers with carved Kuta/Sala shrines
    z_cur = 13.9
    w_cur = 19.6
    for t in range(13):
        h = 2.05 if t < 5 else (1.75 if t < 10 else 1.45)
        p.append(add_box_pbr(f"Tier_{t}", (w_cur, w_cur, h), (0, -8.0, z_cur + h * 0.5), material=m_granite, uv_scale=0.18))
        p.append(add_box_pbr(f"Band_{t}", (w_cur + 1.0, w_cur + 1.0, 0.38), (0, -8.0, z_cur + h - 0.14), material=m_plinth, uv_scale=0.22))
        for k in (-1, 0, 1):
            o = k * w_cur * 0.33
            p.append(add_box_pbr(f"KF_{t}_{k}", (w_cur * 0.17, 0.72, h * 0.72), (o, -8.0 + w_cur * 0.52, z_cur + h * 0.45), material=m_granite, uv_scale=0.3))
            p.append(add_box_pbr(f"KB_{t}_{k}", (w_cur * 0.17, 0.72, h * 0.72), (o, -8.0 - w_cur * 0.52, z_cur + h * 0.45), material=m_granite, uv_scale=0.3))
            p.append(add_box_pbr(f"KE_{t}_{k}", (0.72, w_cur * 0.17, h * 0.72), (w_cur * 0.52, -8.0 + o, z_cur + h * 0.45), material=m_granite, uv_scale=0.3))
            p.append(add_box_pbr(f"KW_{t}_{k}", (0.72, w_cur * 0.17, h * 0.72), (-w_cur * 0.52, -8.0 + o, z_cur + h * 0.45), material=m_granite, uv_scale=0.3))
        z_cur += h
        w_cur = max(5.2, w_cur * 0.90)

    # Neck, monolithic octagonal Shikhara, lathed golden Kumbam/Kalasam
    p.append(add_cyl_pbr("Griva", 3.6, 3.3, 1.8, 8, (0, -8.0, z_cur + 0.9), material=m_plinth, smooth=False, uv_scale=0.2))
    p.append(add_sphere_pbr("Shikhara", 4.5, 8, 6, (0, -8.0, z_cur + 3.2), (1.0, 1.0, 0.74), material=m_granite, smooth=False))
    kal_prof = [(1.28, 0), (0.72, 0.9), (1.05, 1.8), (0.98, 2.5), (0.48, 3.2), (0.18, 4.1), (0.04, 4.8)]
    p.append(add_lathed_profile("Kalasam", kal_prof, 16, (0, -8.0, z_cur + 5.6), material=m_gold))

    # Forward Mahamandapa & recessed portal + entry stairs
    p.append(add_box_pbr("Mandapa", (18.4, 24.0, 8.8), (0, 14.5, 6.9), material=m_granite, uv_scale=0.14))
    p.append(add_box_pbr("MandapaRoof", (19.8, 25.4, 0.95), (0, 14.5, 11.5), material=m_plinth, uv_scale=0.18))
    p.append(add_box_pbr("Portal", (5.0, 1.2, 6.6), (0, 26.6, 5.7), material=m_dark))
    for i in range(6):
        p.append(add_box_pbr(f"Stair_{i}", (9.8, 1.15, 0.42), (0, 27.2 + i * 0.95, 2.3 - i * 0.36), material=m_plinth, uv_scale=0.25))

    # Nandi pavilion & seated monolithic granite Nandi bull (grounded properly on plinth, facing sanctum!)
    p.append(add_box_pbr("NandiBase", (10.6, 12.2, 1.8), (0, 42.0, 0.9), material=m_plinth, uv_scale=0.2))
    for px in (-4.4, 4.4):
        for py in (37.2, 46.8):
            p.append(add_cyl_pbr(f"NP_{px}_{py}", 0.48, 0.42, 6.2, 10, (px, py, 4.9), material=m_granite))
    p.append(add_box_pbr("NandiRoof", (11.4, 12.8, 1.0), (0, 42.0, 8.3), material=m_plinth))
    p.append(add_box_pbr("NandiPedestal", (3.6, 5.4, 0.55), (0, 42.0, 2.05), material=m_plinth))
    p.append(add_box_pbr("NandiTorso", (2.1, 3.6, 1.35), (0, 42.2, 2.85), material=m_nandi, bevel=0.38))
    p.append(add_sphere_pbr("NandiHump", 0.76, 10, 8, (0, 40.9, 3.72), (0.82, 0.92, 0.78), material=m_nandi))
    p.append(add_box_pbr("NandiHead", (1.05, 1.45, 0.95), (0, 39.8, 3.45), (0.28, 0, 0), material=m_nandi, bevel=0.24))
    for hx in (-0.42, 0.42):
        p.append(add_cyl_pbr(f"NandiHorn_{hx}", 0.14, 0.04, 0.65, 8, (hx, 40.1, 4.10), (-0.35, hx * 0.6, 0), material=m_nandi))
    p.append(add_box_pbr("NandiLegF", (2.35, 1.1, 0.52), (0, 40.8, 2.38), material=m_nandi, bevel=0.14))
    p.append(add_box_pbr("NandiLegB", (2.45, 1.2, 0.56), (0, 43.4, 2.40), material=m_nandi, bevel=0.14))

    merged = apply_and_join(p, "BrihadeeswararV2")
    _save(b_dir, "brihadeeswarar_temple_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_gopuram(out_glb, b_dir):
    clear_scene()
    m_granite = make_pbr_tex_mat("Mat_GopGranite", "granite_chola", roughness=0.80, normal_strength=1.3, uv_scale=(0.65, 0.65))
    m_plinth = make_pbr_tex_mat("Mat_GopPlinth", "granite_moss", roughness=0.84, normal_strength=1.2, uv_scale=(0.65, 0.65))
    m_gold = make_pbr_tex_mat("Mat_GopGold", "chola_gold", metallic=0.92, roughness=0.22)
    m_wood = make_pbr_tex_mat("Mat_GopDoor", "teak_wood", roughness=0.66)

    p = []
    # Base granite piers with passable carved doorway archway + massive teak gate leaves
    for sx in (-6.4, 6.4):
        p.append(add_box_pbr(f"GatePier_{sx}", (6.8, 9.6, 8.2), (sx, 0, 4.1), material=m_granite, uv_scale=0.18))
        p.append(add_box_pbr(f"GateBase_{sx}", (7.4, 10.2, 1.2), (sx, 0, 0.6), material=m_plinth, uv_scale=0.2))
        p.append(add_box_pbr(f"PilF_{sx}", (1.0, 0.7, 7.8), (sx * 0.65, -5.0, 4.1), material=m_plinth))
        p.append(add_box_pbr(f"PilB_{sx}", (1.0, 0.7, 7.8), (sx * 0.65, 5.0, 4.1), material=m_plinth))
    # Open heavy carved teak door leaves inside the archway
    p.append(add_box_pbr("DoorLeafL", (0.28, 2.2, 6.2), (-2.85, 0, 3.1), material=m_wood, uv_scale=0.35))
    p.append(add_box_pbr("DoorLeafR", (0.28, 2.2, 6.2), (2.85, 0, 3.1), material=m_wood, uv_scale=0.35))
    p.append(add_box_pbr("Lintel", (20.2, 10.4, 2.2), (0, 0, 9.1), material=m_plinth, uv_scale=0.2))

    z_cur = 10.2
    wx, wy = 18.2, 9.4
    for t in range(7):
        h = 2.55 - t * 0.12
        p.append(add_box_pbr(f"GT_{t}", (wx, wy, h), (0, 0, z_cur + h * 0.5), material=m_granite, uv_scale=0.22))
        p.append(add_box_pbr(f"GB_{t}", (wx + 0.85, wy + 0.85, 0.42), (0, 0, z_cur + h), material=m_plinth, uv_scale=0.25))
        # Carved Kudu niche reliefs along front & back
        for k in range(-2, 3):
            ox = k * wx * 0.18
            p.append(add_box_pbr(f"KF_{t}_{k}", (wx * 0.10, 0.55, h * 0.68), (ox, -wy * 0.52, z_cur + h * 0.45), material=m_plinth))
            p.append(add_box_pbr(f"KB_{t}_{k}", (wx * 0.10, 0.55, h * 0.68), (ox, wy * 0.52, z_cur + h * 0.45), material=m_plinth))
        z_cur += h
        wx *= 0.85
        wy *= 0.84

    p.append(add_cyl_pbr("SalaRoof", wy * 0.62, wy * 0.62, wx * 1.06, 14, (0, 0, z_cur + 0.9), (0, math.pi / 2, 0), material=m_plinth))
    for i in range(-3, 4):
        kp = [(0.26, 0), (0.14, 0.4), (0.20, 0.75), (0.04, 1.35)]
        p.append(add_lathed_profile(f"Kal_{i}", kp, 10, (i * wx * 0.13, 0, z_cur + wy * 0.60), material=m_gold))

    merged = apply_and_join(p, "GopuramCholaV2")
    _save(b_dir, "gopuram_chola_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_chola_house(out_glb, b_dir):
    """Detailed Chola house ([B]) with lime-plaster PBR, corrugated terracotta barrel roof ribs,
    carved wooden pillars + potika brackets, raised thinnai benches, carved teak door, steps & pots."""
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_LimePlaster", "lime_plaster", roughness=0.86, normal_strength=1.1, uv_scale=(0.5, 0.5))
    m_stone = make_pbr_tex_mat("Mat_HousePlinth", "granite_moss", roughness=0.84, normal_strength=1.2, uv_scale=(0.6, 0.6))
    m_tile = make_pbr_tex_mat("Mat_Terracotta", "terracotta_tiles", tint_color=(0.82, 0.72, 0.68, 1.0), roughness=0.78, normal_strength=1.55, uv_scale=(0.75, 0.75))
    m_wood = make_pbr_tex_mat("Mat_HouseTeak", "teak_wood", roughness=0.62, normal_strength=1.0, uv_scale=(0.7, 0.7))
    m_pot = make_pbr_tex_mat("Mat_PorchPot", "clay_pot", roughness=0.74, normal_strength=0.9)

    p = []
    # Stepped granite foundation plinth + Thinnai veranda deck
    p.append(add_box_pbr("Plinth", (9.2, 8.0, 0.72), (0, 0, 0.36), material=m_stone, uv_scale=0.35))
    p.append(add_box_pbr("ThinnaiDeck", (9.2, 2.5, 0.62), (0, -5.1, 0.31), material=m_stone, uv_scale=0.35))
    p.append(add_box_pbr("EntryStep", (2.4, 0.85, 0.30), (0, -6.55, 0.15), material=m_stone, uv_scale=0.4))
    # Walls + timber frieze beam + plaster trim
    p.append(add_box_pbr("Walls", (8.4, 7.0, 3.35), (0, 0, 2.38), material=m_plaster, uv_scale=0.32))
    p.append(add_box_pbr("WallBaseBand", (8.55, 7.15, 0.42), (0, 0, 0.90), material=m_stone, uv_scale=0.35))
    # Carved wooden double door frame & paneled leaves
    p.append(add_box_pbr("DoorFrame", (1.68, 0.24, 2.42), (0, -3.55, 1.88), material=m_wood))
    p.append(add_box_pbr("DoorRecess", (1.28, 0.16, 2.18), (0, -3.50, 1.80), material=m_wood))
    # Window shutters on sides
    for sx in (-4.24, 4.24):
        p.append(add_box_pbr(f"Win_{sx}", (0.18, 1.18, 1.15), (sx, -0.4, 2.45), material=m_wood))
    # Raised Thinnai seating ledges
    p.append(add_box_pbr("ThinnaiL", (2.8, 1.65, 0.50), (-2.75, -4.55, 0.86), material=m_plaster))
    p.append(add_box_pbr("ThinnaiR", (2.8, 1.65, 0.50), (2.75, -4.55, 0.86), material=m_plaster))
    # Lathed wooden veranda pillars + carved Potika cross-brackets
    pprof = [(0.16, 0), (0.16, 0.35), (0.12, 0.55), (0.11, 2.15), (0.15, 2.45), (0.17, 2.65)]
    for px in (-4.0, -1.42, 1.42, 4.0):
        p.append(add_lathed_profile(f"Pillar_{px}", pprof, 12, (px, -5.95, 0.62), material=m_wood))
        p.append(add_box_pbr(f"Bracket_{px}", (0.85, 0.24, 0.22), (px, -5.95, 3.22), material=m_wood))
    p.append(add_box_pbr("BeamFront", (9.2, 0.28, 0.24), (0, -5.95, 3.40), material=m_wood))
    # Pitched terracotta gable roof + raised ridge cap + sculpted tile ribs
    mesh = bpy.data.meshes.new("Roof_Mesh")
    roof = bpy.data.objects.new("Roof", mesh)
    bpy.context.collection.objects.link(roof)
    bm = bmesh.new()
    rx, ry, z0, z1 = 5.1, 4.5, 3.88, 6.45
    v0 = bm.verts.new((-rx, -ry, z0)); v1 = bm.verts.new((rx, -ry, z0))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(roof, 0.35); roof.data.materials.append(m_tile)
    p.append(roof)
    p.append(add_cyl_pbr("RidgeCap", 0.18, 0.18, 10.4, 10, (0, 0, 6.50), (0, math.pi / 2, 0), material=m_tile))
    # Veranda sloped roof + exposed teak rafters
    p.append(add_box_pbr("VerandaRoof", (9.6, 3.1, 0.20), (0, -4.95, 3.42), (0.28, 0, 0), material=m_tile, uv_scale=0.38))
    for rxp in range(-4, 5):
        p.append(add_box_pbr(f"Rafter_{rxp}", (0.10, 3.1, 0.12), (rxp * 1.02, -4.95, 3.28), (0.28, 0, 0), material=m_wood))
    # Courtyard earthenware pot beside the steps
    pot_prof = [(0.16, 0), (0.26, 0.22), (0.24, 0.42), (0.13, 0.56), (0.17, 0.64)]
    p.append(add_lathed_profile("PorchPot", pot_prof, 14, (-2.05, -6.45, 0.0), material=m_pot))

    merged = apply_and_join(p, "CholaHouseThinnaiV2")
    _save(b_dir, "chola_house_thinnai_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_stele(out_glb, b_dir):
    """Weathered granite Kalvettu inscription stele with UV-mapped carved Tamil-style inscription plaque."""
    clear_scene()
    m_stone = make_pbr_tex_mat("Mat_SteleStone", "granite_moss", roughness=0.82, normal_strength=1.35, uv_scale=(0.8, 0.8))
    m_plaque = make_pbr_tex_mat("Mat_KalvettuFace", "kalvettu_stele", roughness=0.78, normal_strength=1.85, uv_scale=(1.0, 1.0))

    p = [
        add_box_pbr("Base1", (2.35, 1.38, 0.28), (0, 0, 0.14), material=m_stone, bevel=0.04, uv_scale=0.5),
        add_box_pbr("Base2", (1.92, 0.96, 0.26), (0, 0, 0.40), material=m_stone, bevel=0.04, uv_scale=0.5),
        add_box_pbr("Body", (1.42, 0.40, 2.25), (0, 0, 1.65), material=m_stone, bevel=0.05, uv_scale=0.55),
        add_sphere_pbr("LotusCap", 0.56, 16, 10, (0, 0, 2.86), (1.28, 0.42, 0.62), material=m_stone),
    ]
    # Crisp planar UV front & back carved inscription slabs
    for sy in (-0.215, 0.215):
        face = add_box_pbr(f"Plaque_{sy}", (1.16, 0.04, 1.75), (0, sy, 1.68), material=m_plaque)
        assign_planar_y_uvs(face)
        p.append(face)
    merged = apply_and_join(p, "InscriptionSteleV2")
    _save(b_dir, "chola_inscription_stele_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_training_post(out_glb, b_dir):
    clear_scene()
    m_wood = make_pbr_tex_mat("Mat_PostWood", "teak_wood", roughness=0.74, normal_strength=1.2)
    m_rope = make_pbr_tex_mat("Mat_PostRope", "rope_straw", roughness=0.90, normal_strength=1.4)
    p = [
        add_box_pbr("Base", (1.18, 1.18, 0.16), (0, 0, 0.08), material=m_wood, bevel=0.03),
        add_cyl_pbr("Pole", 0.17, 0.14, 1.92, 12, (0, 0, 1.04), material=m_wood),
        add_cyl_pbr("RopeWrap", 0.205, 0.20, 0.58, 16, (0, 0, 1.24), material=m_rope),
        add_box_pbr("CrossArm", (1.02, 0.13, 0.13), (0, 0, 1.40), material=m_wood, bevel=0.02),
    ]
    merged = apply_and_join(p, "TrainingPostV2")
    _save(b_dir, "training_post_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_oil_lamp(out_glb, b_dir):
    clear_scene()
    m_bronze = make_pbr_tex_mat("Mat_LampBronze", "chola_gold", tint_color=(0.76, 0.62, 0.36, 1.0), metallic=0.90, roughness=0.28)
    m_flame = make_pbr_tex_mat("Mat_LampFlame", base_color=(1.0, 0.88, 0.45, 1.0), emission_color=(1.0, 0.72, 0.22, 1.0), emission_strength=6.5)
    prof = [
        (0.32, 0.0), (0.28, 0.08), (0.16, 0.16), (0.09, 0.26), (0.06, 0.55),
        (0.11, 0.62), (0.055, 0.70), (0.05, 1.18), (0.10, 1.28), (0.06, 1.38),
        (0.28, 1.50), (0.31, 1.58), (0.12, 1.62), (0.04, 1.78),
    ]
    p = [
        add_lathed_profile("VilakkuBody", prof, 18, material=m_bronze),
        add_sphere_pbr("Flame1", 0.065, 8, 6, (0.22, 0, 1.64), (0.7, 0.7, 1.5), material=m_flame),
        add_sphere_pbr("Flame2", 0.065, 8, 6, (-0.22, 0, 1.64), (0.7, 0.7, 1.5), material=m_flame),
    ]
    merged = apply_and_join(p, "OilLampV2")
    _save(b_dir, "oil_lamp_vilakku_v2.blend")
    return export_glb_clean(out_glb, [merged])


def build_bullock_cart(out_glb, b_dir):
    clear_scene()
    m_wood = make_pbr_tex_mat("Mat_CartWood", "teak_wood", roughness=0.72, normal_strength=1.2)
    m_thatch = make_pbr_tex_mat("Mat_CartThatch", "woven_thatch", roughness=0.90, normal_strength=1.35)
    m_iron = make_pbr_tex_mat("Mat_CartIron", base_color=(0.16, 0.15, 0.14, 1.0), metallic=0.80, roughness=0.45)

    p = [
        add_box_pbr("Bed", (1.55, 3.0, 0.16), (0, 0, 0.72), material=m_wood, bevel=0.02),
        add_box_pbr("SideL", (0.10, 2.9, 0.56), (-0.75, 0, 1.02), material=m_wood),
        add_box_pbr("SideR", (0.10, 2.9, 0.56), (0.75, 0, 1.02), material=m_wood),
        add_box_pbr("Axle", (2.05, 0.12, 0.12), (0, 0.1, 0.62), material=m_wood),
        # Yoke shafts extending forward
        add_cyl_pbr("ShaftL", 0.05, 0.04, 2.2, 8, (-0.42, -2.35, 0.76), (math.pi / 2 + 0.06, 0, 0), material=m_wood),
        add_cyl_pbr("ShaftR", 0.05, 0.04, 2.2, 8, (0.42, -2.35, 0.76), (math.pi / 2 + 0.06, 0, 0), material=m_wood),
        add_box_pbr("YokeBar", (1.55, 0.11, 0.11), (0, -3.35, 0.85), material=m_wood),
        # Arched woven thatch canopy
        add_cyl_pbr("Canopy", 0.82, 0.82, 2.55, 14, (0, 0.25, 1.38), (math.pi / 2, 0, 0), material=m_thatch),
    ]
    for sx in (-0.96, 0.96):
        p.append(add_cyl_pbr(f"Rim_{sx}", 0.62, 0.62, 0.12, 20, (sx, 0.1, 0.62), (0, math.pi / 2, 0), material=m_iron))
        p.append(add_cyl_pbr(f"Hub_{sx}", 0.13, 0.13, 0.20, 12, (sx, 0.1, 0.62), (0, math.pi / 2, 0), material=m_wood))
        for i in range(8):
            a = i * math.pi / 4.0
            p.append(add_box_pbr(f"Sp_{sx}_{i}", (0.10, 0.06, 1.15), (sx, 0.1, 0.62), (a, 0, 0), material=m_wood))
    merged = apply_and_join(p, "BullockCart")
    _save(b_dir, "bullock_cart.blend")
    return export_glb_clean(out_glb, [merged])


def build_market_stall(out_glb, b_dir):
    clear_scene()
    m_wood = make_pbr_tex_mat("Mat_StallWood", "teak_wood", roughness=0.72, normal_strength=1.1)
    m_thatch = make_pbr_tex_mat("Mat_StallThatch", "woven_thatch", roughness=0.88, normal_strength=1.35)
    m_cloth = make_pbr_tex_mat("Mat_StallCloth", "royal_silk", tint_color=(0.95, 0.82, 0.68, 1.0), roughness=0.76)
    m_pot = make_pbr_tex_mat("Mat_StallPot", "clay_pot", roughness=0.72)

    p = [
        add_box_pbr("Counter", (3.6, 1.1, 0.88), (0, -0.35, 0.44), material=m_wood, bevel=0.02),
        add_box_pbr("TableCloth", (3.68, 1.16, 0.10), (0, -0.35, 0.90), material=m_cloth),
        add_box_pbr("RoofSlope", (4.1, 2.8, 0.16), (0, 0.0, 2.75), (0.22, 0, 0), material=m_thatch),
    ]
    for px in (-1.75, 1.75):
        for py, ph in ((-1.05, 2.45), (1.05, 2.95)):
            p.append(add_cyl_pbr(f"Post_{px}_{py}", 0.08, 0.07, ph, 8, (px, py, ph * 0.5), material=m_wood))
    # Clay pots & spice baskets on counter
    pp = [(0.12, 0), (0.19, 0.16), (0.17, 0.30), (0.10, 0.40)]
    for ox in (-1.1, -0.35, 0.55, 1.2):
        p.append(add_lathed_profile(f"Pot_{ox}", pp, 12, (ox, -0.35, 0.95), material=m_pot))
    merged = apply_and_join(p, "MarketStall")
    _save(b_dir, "market_stall.blend")
    return export_glb_clean(out_glb, [merged])


def build_village_well(out_glb, b_dir):
    clear_scene()
    m_stone = make_pbr_tex_mat("Mat_WellStone", "granite_moss", roughness=0.84, normal_strength=1.35)
    m_wood = make_pbr_tex_mat("Mat_WellWood", "teak_wood", roughness=0.72)
    m_rope = make_pbr_tex_mat("Mat_WellRope", "rope_straw", roughness=0.90)
    p = [
        add_cyl_pbr("BaseSlab", 2.05, 2.05, 0.18, 18, (0, 0, 0.09), material=m_stone),
        add_cyl_pbr("Parapet", 1.38, 1.38, 0.98, 18, (0, 0, 0.62), material=m_stone),
        add_cyl_pbr("BeamTop", 0.075, 0.075, 3.0, 8, (0, 0, 2.85), (0, math.pi / 2, 0), material=m_wood),
        add_cyl_pbr("Pulley", 0.24, 0.24, 0.12, 14, (0, 0, 2.65), (0, math.pi / 2, 0), material=m_wood),
        add_cyl_pbr("Rope", 0.02, 0.02, 1.45, 6, (0, 0, 1.92), material=m_rope),
    ]
    for sx in (-1.32, 1.32):
        p.append(add_box_pbr(f"Frame_{sx}", (0.14, 0.14, 2.85), (sx, 0, 1.42), material=m_wood))
    merged = apply_and_join(p, "VillageWell")
    _save(b_dir, "village_well.blend")
    return export_glb_clean(out_glb, [merged])


def build_clay_pots_cluster(out_glb, b_dir):
    clear_scene()
    m_pot = make_pbr_tex_mat("Mat_ClayPots", "clay_pot", roughness=0.72, normal_strength=1.0)
    p = []
    for i, (ox, oy, sc) in enumerate(((0, 0, 1.0), (0.58, 0.28, 0.72), (-0.48, 0.32, 0.84), (0.18, -0.52, 0.62))):
        pp = [(0.16 * sc, 0), (0.30 * sc, 0.24 * sc), (0.28 * sc, 0.48 * sc), (0.14 * sc, 0.64 * sc), (0.19 * sc, 0.74 * sc)]
        p.append(add_lathed_profile(f"Pot_{i}", pp, 14, (ox, oy, 0), material=m_pot))
    merged = apply_and_join(p, "ClayPots")
    _save(b_dir, "clay_pots.blend")
    return export_glb_clean(out_glb, [merged])


def build_grain_storage(out_glb, b_dir):
    clear_scene()
    m_plaster = make_pbr_tex_mat("Mat_GranaryWall", "lime_plaster", roughness=0.86, normal_strength=1.0)
    m_thatch = make_pbr_tex_mat("Mat_GranaryRoof", "woven_thatch", roughness=0.90, normal_strength=1.4)
    m_stone = make_pbr_tex_mat("Mat_GranaryStone", "granite_moss", roughness=0.86)
    p = [
        add_cyl_pbr("Bin", 1.25, 1.18, 2.35, 16, (0, 0, 1.62), material=m_plaster),
        add_cyl_pbr("RoofCone", 1.62, 0.10, 1.28, 16, (0, 0, 3.38), material=m_thatch),
    ]
    for i in range(4):
        a = i * math.pi / 2.0 + 0.4
        p.append(add_box_pbr(f"Stilt_{i}", (0.34, 0.34, 0.55), (math.cos(a) * 0.85, math.sin(a) * 0.85, 0.275), material=m_stone))
    merged = apply_and_join(p, "GrainStorage")
    _save(b_dir, "grain_storage.blend")
    return export_glb_clean(out_glb, [merged])


def build_stone_wall(out_glb, b_dir):
    clear_scene()
    m_stone = make_pbr_tex_mat("Mat_WallGranite", "granite_chola", roughness=0.82, normal_strength=1.35, uv_scale=(0.6, 0.6))
    m_cap = make_pbr_tex_mat("Mat_WallCap", "granite_moss", roughness=0.86, normal_strength=1.2)
    p = [
        add_box_pbr("Wall", (6.4, 0.68, 2.15), (0, 0, 1.075), material=m_stone, uv_scale=0.32),
        add_box_pbr("Cap", (6.6, 0.88, 0.28), (0, 0, 2.26), material=m_cap, uv_scale=0.4),
        add_box_pbr("PierL", (0.92, 0.92, 2.65), (-3.2, 0, 1.325), material=m_cap, uv_scale=0.4),
        add_box_pbr("PierR", (0.92, 0.92, 2.65), (3.2, 0, 1.325), material=m_cap, uv_scale=0.4),
    ]
    merged = apply_and_join(p, "StoneWall")
    _save(b_dir, "stone_wall.blend")
    return export_glb_clean(out_glb, [merged])


def build_ghat_steps(out_glb, b_dir):
    clear_scene()
    m_stone = make_pbr_tex_mat("Mat_GhatStone", "granite_moss", roughness=0.78, normal_strength=1.3, uv_scale=(0.55, 0.55))
    p = []
    for i in range(6):
        p.append(add_box_pbr(f"Step_{i}", (7.5, 0.72, 0.30), (0, -i * 0.62, -i * 0.22), material=m_stone, bevel=0.02))
    for sx in (-4.0, 4.0):
        p.append(add_box_pbr(f"Side_{sx}", (0.65, 4.2, 1.5), (sx, -1.6, -0.55), material=m_stone))
    merged = apply_and_join(p, "GhatSteps")
    _save(b_dir, "ghat_steps.blend")
    return export_glb_clean(out_glb, [merged])


def build_coconut_palm(out_glb, b_dir, seed=1, lean=0.45, height_scale=1.0):
    """Realistic curving coconut palm with 12 arched fronds built from individual V-angled leaflets!"""
    clear_scene()
    rng = random.Random(seed)
    m_bark = make_pbr_tex_mat("Mat_PalmBark", "palm_bark", roughness=0.88, normal_strength=1.35)
    m_frond_a = make_pbr_tex_mat("Mat_FrondA", base_color=(0.14, 0.29, 0.08, 1.0), roughness=0.68)
    m_frond_b = make_pbr_tex_mat("Mat_FrondB", base_color=(0.19, 0.34, 0.10, 1.0), roughness=0.66)
    m_nut = make_pbr_tex_mat("Mat_Coconut", base_color=(0.24, 0.28, 0.08, 1.0), roughness=0.74)

    p = []
    rings = []
    segs = 11
    h_tot = 9.8 * height_scale
    for i in range(segs + 1):
        t = i / float(segs)
        cx = math.sin(t * 1.4) * lean * 2.2
        cy = math.cos(t * 1.1) * lean * 0.6
        r = (0.30 * (1.0 - t * 0.52))
        rings.append(((cx, cy, t * h_tot), r, r * 0.96))
    p.append(add_lofted_tube("PalmTrunk", rings, segments=12, material=m_bark, uv_scale_v=3.5))
    top_x, top_y, top_z = rings[-1][0]

    # 12 lush arching compound fronds with solid curved rachis spine + double-sided connected leaflets!
    for fi in range(12):
        ang = fi * (2.0 * math.pi / 12.0) + rng.uniform(-0.12, 0.12)
        droop = 0.24 if fi < 5 else (0.52 if fi < 9 else 0.82)
        flen = rng.uniform(3.3, 4.1)
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy, dx
        fmat = m_frond_a if fi % 2 == 0 else m_frond_b
        mesh = bpy.data.meshes.new(f"Frond_{fi}_Mesh")
        obj = bpy.data.objects.new(f"Frond_{fi}", mesh)
        bpy.context.collection.objects.link(obj)
        bm = bmesh.new()
        n_l = 10
        spine_pts = []
        for li in range(n_l + 1):
            u = li / float(n_l)
            dist = u * flen
            z = top_z + math.sin(u * 1.9) * (0.95 - droop * 0.85) - (u * u) * droop * 1.85
            spine_pts.append((top_x + dx * dist, top_y + dy * dist, z))
        # Connected continuous double-sided central ribbon + lush V-angled drooping leaflet blades
        for li in range(n_l):
            x0, y0, z0 = spine_pts[li]
            x1, y1, z1 = spine_pts[li + 1]
            u = (li + 0.5) / float(n_l)
            lw = 0.92 * math.sin(u * math.pi * 0.94) + 0.22
            for side in (-1.0, 1.0):
                tx = (x0 + x1) * 0.5 + dx * 0.18 + px * side * lw
                ty = (y0 + y1) * 0.5 + dy * 0.18 + py * side * lw
                tz = (z0 + z1) * 0.5 - 0.34 * (0.45 + 0.55 * u)
                # Valid thin double-sided blade (offset 4mm so bmesh never creates duplicate-vertex faces!)
                a = bm.verts.new((x0, y0, z0 + 0.03))
                b = bm.verts.new((x1, y1, z1 + 0.02))
                c = bm.verts.new((tx, ty, tz))
                bm.faces.new((a, b, c))
                a2 = bm.verts.new((x0, y0, z0 + 0.024))
                b2 = bm.verts.new((x1, y1, z1 + 0.014))
                c2 = bm.verts.new((tx, ty, tz - 0.006))
                bm.faces.new((b2, a2, c2))
        bm.to_mesh(mesh); bm.free()
        obj.data.materials.append(fmat)
        p.append(obj)

    for ni in range(4):
        na = ni * 1.57
        p.append(add_sphere_pbr(f"Nut_{ni}", 0.14, 8, 6, (top_x + math.cos(na) * 0.24, top_y + math.sin(na) * 0.24, top_z - 0.28), material=m_nut))

    merged = apply_and_join(p, f"CoconutPalm_{seed}")
    _save(b_dir, f"coconut_palm_{seed}.blend")
    return export_glb_clean(out_glb, [merged])


def build_neem_tree(out_glb, b_dir, seed=1):
    """Organic branching neem/banyan tree with forked limbs & dozens of irregular foliage clusters."""
    clear_scene()
    rng = random.Random(seed + 50)
    m_bark = make_pbr_tex_mat("Mat_NeemBark", "palm_bark", tint_color=(0.72, 0.62, 0.54, 1.0), roughness=0.92, normal_strength=1.4)
    m_leaf_a = make_pbr_tex_mat("Mat_NeemLeafA", base_color=(0.14, 0.27, 0.09, 1.0), roughness=0.76)
    m_leaf_b = make_pbr_tex_mat("Mat_NeemLeafB", base_color=(0.20, 0.33, 0.11, 1.0), roughness=0.74)

    p = []
    # Flared gnarled trunk
    p.append(add_lofted_tube("Trunk", [
        ((0, 0, 0), 0.52, 0.48),
        ((0.08, -0.05, 1.2), 0.34, 0.32),
        ((0.14, 0.04, 2.8), 0.26, 0.25),
        ((0.10, 0.08, 4.1), 0.20, 0.20),
    ], segments=12, material=m_bark, uv_scale_v=2.0))

    branch_tips = [(0.10, 0.08, 5.4)]
    for bi in range(5):
        ang = bi * (2.0 * math.pi / 5.0) + rng.uniform(-0.25, 0.25)
        reach = rng.uniform(1.6, 2.4)
        top_z = rng.uniform(4.8, 6.2)
        tx = 0.10 + math.cos(ang) * reach
        ty = 0.06 + math.sin(ang) * reach
        p.append(add_lofted_tube(f"Limb_{bi}", [
            ((0.10, 0.06, 3.0 + (bi % 2) * 0.5), 0.16, 0.16),
            ((tx * 0.55, ty * 0.55, (3.2 + top_z) * 0.52), 0.11, 0.11),
            ((tx, ty, top_z), 0.06, 0.06),
        ], segments=8, material=m_bark))
        branch_tips.append((tx, ty, top_z))

    # Build irregular faceted multi-plate foliage sprays around each branch tip (NO smooth lollipop balls!)
    idx = 0
    for bx, by, bz in branch_tips:
        for _ in range(7):
            ox = bx + rng.uniform(-1.15, 1.15)
            oy = by + rng.uniform(-1.15, 1.15)
            oz = bz + rng.uniform(-0.55, 1.05)
            rx = rng.uniform(0.75, 1.25)
            ry = rng.uniform(0.55, 1.05)
            rz = rng.uniform(0.32, 0.62)
            leaf_obj = add_sphere_pbr(f"Spray_{idx}", 0.72, 7, 5, (ox, oy, oz), (rx, ry, rz), material=m_leaf_a if idx % 2 == 0 else m_leaf_b, smooth=False)
            for v in leaf_obj.data.vertices:
                v.co.x *= rng.uniform(0.84, 1.18)
                v.co.y *= rng.uniform(0.84, 1.18)
                v.co.z *= rng.uniform(0.78, 1.15)
            p.append(leaf_obj)
            idx += 1

    merged = apply_and_join(p, f"NeemTree_{seed}")
    _save(b_dir, f"tree_neem_{seed}.blend")
    return export_glb_clean(out_glb, [merged])


def build_shrub(out_glb, b_dir):
    clear_scene()
    m_leaf = make_pbr_tex_mat("Mat_ShrubDeep", base_color=(0.08, 0.19, 0.05, 1.0), roughness=0.80)
    m_leaf2 = make_pbr_tex_mat("Mat_ShrubMid", base_color=(0.12, 0.24, 0.07, 1.0), roughness=0.78)
    rng = random.Random(303)
    mesh = bpy.data.meshes.new("ShrubBlades_Mesh")
    obj = bpy.data.objects.new("ShrubCluster", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    # 22 radiating curved broad botanical leaves (zero faceted rock blobs!)
    for i in range(22):
        ang = i * (2.0 * math.pi / 22.0) + rng.uniform(-0.2, 0.2)
        h = rng.uniform(0.55, 1.05)
        r = rng.uniform(0.45, 0.92)
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy * 0.18, dx * 0.18
        ox, oy = dx * rng.uniform(0.02, 0.18), dy * rng.uniform(0.02, 0.18)
        v0 = bm.verts.new((ox - px, oy - py, 0.04))
        v1 = bm.verts.new((ox + px, oy + py, 0.04))
        v2 = bm.verts.new((ox + dx * r * 0.6 + px * 0.7, oy + dy * r * 0.6 + py * 0.7, h * 0.78))
        v3 = bm.verts.new((ox + dx * r, oy + dy * r, h * 0.42))
        v4 = bm.verts.new((ox + dx * r * 0.6 - px * 0.7, oy + dy * r * 0.6 - py * 0.7, h * 0.78))
        bm.faces.new((v0, v1, v2, v3, v4))
        w0 = bm.verts.new((ox - px, oy - py, 0.034))
        w1 = bm.verts.new((ox + px, oy + py, 0.034))
        w2 = bm.verts.new((ox + dx * r * 0.6 + px * 0.7, oy + dy * r * 0.6 + py * 0.7, h * 0.774))
        w3 = bm.verts.new((ox + dx * r, oy + dy * r, h * 0.414))
        w4 = bm.verts.new((ox + dx * r * 0.6 - px * 0.7, oy + dy * r * 0.6 - py * 0.7, h * 0.774))
        bm.faces.new((w4, w3, w2, w1, w0))
    bm.to_mesh(mesh); bm.free()
    obj.data.materials.append(m_leaf if True else m_leaf2)
    _save(b_dir, "shrub_cluster.blend")
    return export_glb_clean(out_glb, [obj])


def build_grass_tuft(out_glb, b_dir):
    """Crossed curving grass blades for high-density MultiMeshInstance3D ground cover."""
    clear_scene()
    m_grass = make_pbr_tex_mat("Mat_GrassBlade", base_color=(0.24, 0.36, 0.12, 1.0), roughness=0.78)
    mesh = bpy.data.meshes.new("GrassTuft_Mesh")
    obj = bpy.data.objects.new("GrassTuft", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rng = random.Random(88)
    for i in range(9):
        ang = i * (2.0 * math.pi / 9.0) + rng.uniform(-0.2, 0.2)
        h = rng.uniform(0.32, 0.62)
        lean = rng.uniform(0.12, 0.28)
        ox, oy = math.cos(ang) * 0.12, math.sin(ang) * 0.12
        px, py = -math.sin(ang) * 0.045, math.cos(ang) * 0.045
        v0 = bm.verts.new((ox - px, oy - py, 0.0))
        v1 = bm.verts.new((ox + px, oy + py, 0.0))
        v2 = bm.verts.new((ox + math.cos(ang) * lean, oy + math.sin(ang) * lean, h))
        bm.faces.new((v0, v1, v2))
    bm.to_mesh(mesh); bm.free()
    obj.data.materials.append(m_grass)
    _save(b_dir, "grass_tuft.blend")
    return export_glb_clean(out_glb, [obj])


def build_canal_reed(out_glb, b_dir):
    clear_scene()
    m_stem = make_pbr_tex_mat("Mat_ReedStem", base_color=(0.20, 0.31, 0.11, 1.0), roughness=0.74)
    m_head = make_pbr_tex_mat("Mat_ReedHead", base_color=(0.28, 0.16, 0.09, 1.0), roughness=0.90)
    rng = random.Random(707)
    p = []
    for i in range(7):
        ox, oy = rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28)
        h = rng.uniform(1.05, 1.65)
        p.append(add_cyl_pbr(f"Stem_{i}", 0.022, 0.014, h, 6, (ox, oy, h * 0.5), (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0), material=m_stem))
        if i % 2 == 0:
            p.append(add_cyl_pbr(f"Head_{i}", 0.040, 0.036, 0.24, 6, (ox, oy, h - 0.16), material=m_head))
    merged = apply_and_join(p, "CanalReed")
    _save(b_dir, "canal_reed.blend")
    return export_glb_clean(out_glb, [merged])


def build_river_rock(out_glb, b_dir):
    clear_scene()
    m_rock = make_pbr_tex_mat("Mat_RiverRock", "granite_moss", roughness=0.84, normal_strength=1.35)
    obj = add_sphere_pbr("RiverBoulder", 1.1, 10, 8, (0, 0, 0.45), (1.35, 1.05, 0.62), material=m_rock, smooth=False)
    rng = random.Random(42)
    for v in obj.data.vertices:
        d = 1.0 + 0.18 * math.sin(v.co.x * 3.1) * math.cos(v.co.y * 2.5) + rng.uniform(-0.08, 0.08)
        v.co.x *= d; v.co.y *= d; v.co.z = max(-0.52, v.co.z)
    assign_box_uvs(obj, 0.5)
    _save(b_dir, "rock_boulder_v2.blend")
    return export_glb_clean(out_glb, [obj])


def main():
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj_root, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj_root, "blender", "environments"))

    jobs = [
        ("brihadeeswarar_temple.glb", lambda p: build_temple(p, b_dir)),
        ("gopuram_chola.glb", lambda p: build_gopuram(p, b_dir)),
        ("chola_house_thinnai.glb", lambda p: build_chola_house(p, b_dir)),
        ("chola_inscription_stele.glb", lambda p: build_stele(p, b_dir)),
        ("training_post.glb", lambda p: build_training_post(p, b_dir)),
        ("oil_lamp_vilakku.glb", lambda p: build_oil_lamp(p, b_dir)),
        ("bullock_cart.glb", lambda p: build_bullock_cart(p, b_dir)),
        ("market_stall.glb", lambda p: build_market_stall(p, b_dir)),
        ("village_well.glb", lambda p: build_village_well(p, b_dir)),
        ("clay_pots.glb", lambda p: build_clay_pots_cluster(p, b_dir)),
        ("grain_storage.glb", lambda p: build_grain_storage(p, b_dir)),
        ("stone_wall.glb", lambda p: build_stone_wall(p, b_dir)),
        ("ghat_steps.glb", lambda p: build_ghat_steps(p, b_dir)),
        ("coconut_palm.glb", lambda p: build_coconut_palm(p, b_dir, 1, 0.42, 1.0)),
        ("coconut_palm_b.glb", lambda p: build_coconut_palm(p, b_dir, 2, -0.58, 0.86)),
        ("tree_broadleaf.glb", lambda p: build_neem_tree(p, b_dir, 1)),
        ("tree_neem_b.glb", lambda p: build_neem_tree(p, b_dir, 2)),
        ("shrub_cluster.glb", lambda p: build_shrub(p, b_dir)),
        ("grass_tuft.glb", lambda p: build_grass_tuft(p, b_dir)),
        ("canal_reed.glb", lambda p: build_canal_reed(p, b_dir)),
        ("rock_boulder.glb", lambda p: build_river_rock(p, b_dir)),
    ]
    for fn, builder in jobs:
        res = builder(os.path.join(m_dir, fn))
        print(f"  [{'OK' if res['valid'] else 'FAIL'}] {fn}: {res['triangles']} tris, {res['bytes']} bytes")


if __name__ == "__main__":
    main()
