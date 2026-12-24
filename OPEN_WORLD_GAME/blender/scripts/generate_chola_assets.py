"""Generate original Chola-era & Tamil Nadu Blender 5.3.1 assets:
- Raja Raja Cholan I (rigged player character with Idle/Walk/Run/Jump)
- Royal Chola Guard (rigged NPC)
- Brihadeeswarar Temple (Srivimana + Mandapa + Nandi Pavilion)
- Chola Sandstone Gopuram & Colorful Dravidian Gopuram
- Traditional Tamil Nadu terracotta-roof house (with Thinnai veranda)
- Royal Chola Chariot (Ratham) chassis + spoked wheel
- Tamil Nadu Coconut Palm tree
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Euler, Matrix
from common_utils import (
    clear_scene,
    ensure_dir,
    make_pbr_material,
    add_box,
    add_cylinder,
    add_uv_sphere,
    apply_transforms,
    join_objects,
    assign_box_uvs,
    smooth_shade,
    export_glb,
    write_manifest,
)
from generate_character import _create_bone, _bind_part_to_bone, _make_action, _idle_keys, _stride_keys, _jump_keys


def _save(blend_dir, filename):
    ensure_dir(blend_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, filename))


def build_raja_raja_cholan(out_glb, blend_dir):
    """Build regal Emperor Raja Raja Cholan I (Arulmozhivarman) with Chola crown, silk angavastram,
    gold zari veshti, royal jewelry, and ceremonial Chola sword/Sengol."""
    clear_scene()
    mat_skin = make_pbr_material("Mat_CholaSkin", base_color=(0.56, 0.36, 0.23, 1.0), roughness=0.52)
    mat_gold = make_pbr_material("Mat_CholaGold", base_color=(0.95, 0.74, 0.22, 1.0), metallic=0.92, roughness=0.20)
    mat_crimson = make_pbr_material("Mat_RoyalCrimson", base_color=(0.64, 0.08, 0.11, 1.0), roughness=0.62)
    mat_ivory = make_pbr_material("Mat_SilkIvory", base_color=(0.94, 0.90, 0.80, 1.0), roughness=0.68)
    mat_hair = make_pbr_material("Mat_DarkHair", base_color=(0.07, 0.05, 0.04, 1.0), roughness=0.72)
    mat_steel = make_pbr_material("Mat_BladeSteel", base_color=(0.82, 0.85, 0.89, 1.0), metallic=0.96, roughness=0.16)
    mat_ruby = make_pbr_material("Mat_CrownRuby", base_color=(0.88, 0.08, 0.14, 1.0), metallic=0.2, roughness=0.12, emission_color=(0.75, 0.06, 0.08, 1.0), emission_strength=0.6)

    arm_data = bpy.data.armatures.new("RajaRajaCholan_Armature")
    arm_obj = bpy.data.objects.new("RajaRajaCholan_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    b_hips = _create_bone(eb, "Hips", (0, 0, 0.96), (0, 0, 1.12))
    b_chest = _create_bone(eb, "Chest", (0, 0, 1.12), (0, 0, 1.50), b_hips, True)
    b_head = _create_bone(eb, "Head", (0, 0, 1.50), (0, 0, 1.84), b_chest, True)

    b_ual = _create_bone(eb, "UpperArm.L", (0.26, 0, 1.46), (0.31, 0, 1.15), b_chest)
    b_fal = _create_bone(eb, "Forearm.L", (0.31, 0, 1.15), (0.33, 0, 0.86), b_ual, True)
    b_uar = _create_bone(eb, "UpperArm.R", (-0.26, 0, 1.46), (-0.31, 0, 1.15), b_chest)
    b_far = _create_bone(eb, "Forearm.R", (-0.31, 0, 1.15), (-0.33, 0, 0.86), b_uar, True)

    b_thl = _create_bone(eb, "Thigh.L", (0.12, 0, 0.96), (0.12, 0, 0.50), b_hips)
    b_shl = _create_bone(eb, "Shin.L", (0.12, 0, 0.50), (0.12, 0, 0.08), b_thl, True)
    b_thr = _create_bone(eb, "Thigh.R", (-0.12, 0, 0.96), (-0.12, 0, 0.50), b_hips)
    b_shr = _create_bone(eb, "Shin.R", (-0.12, 0, 0.50), (-0.12, 0, 0.08), b_thr, True)
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = [
        # Regal torso & royal silk Angavastram drape
        (add_box("Torso", (0.43, 0.25, 0.42), (0, 0, 1.29), material=mat_skin, bevel=0.06), "Chest"),
        (add_box("Angavastram", (0.46, 0.28, 0.14), (0, -0.01, 1.32), (0.0, 0.48, 0.0), material=mat_crimson, bevel=0.025), "Chest"),
        (add_box("AngavastramGold", (0.47, 0.29, 0.03), (0, -0.01, 1.38), (0.0, 0.48, 0.0), material=mat_gold), "Chest"),
        # Back flowing silk cape/uttariya
        (add_box("RoyalCape", (0.44, 0.06, 0.62), (0, 0.16, 1.18), (0.12, 0, 0), material=mat_crimson, bevel=0.02), "Chest"),
        (add_box("RoyalCapeBorder", (0.45, 0.07, 0.06), (0, 0.20, 0.90), (0.12, 0, 0), material=mat_gold), "Chest"),
        # Layered golden Chola Haram necklaces
        (add_cylinder("Haram1", 0.13, 0.11, 0.045, 16, (0, -0.03, 1.47), (0.28, 0, 0), material=mat_gold), "Chest"),
        (add_cylinder("Haram2", 0.17, 0.15, 0.038, 16, (0, -0.07, 1.39), (0.38, 0, 0), material=mat_gold), "Chest"),
        (add_uv_sphere("ChestGem", 0.032, 10, 8, (0, -0.14, 1.36), material=mat_ruby), "Chest"),
        # Royal Veshti / Dhoti hip & crimson-gold kamarbandh belt
        (add_box("PelvisVeshti", (0.38, 0.26, 0.20), (0, 0, 0.97), material=mat_ivory, bevel=0.045), "Hips"),
        (add_box("Kamarbandh", (0.40, 0.28, 0.08), (0, 0, 1.07), material=mat_crimson, bevel=0.02), "Hips"),
        (add_box("BeltGoldBuckle", (0.12, 0.06, 0.10), (0, -0.14, 1.07), material=mat_gold, bevel=0.015), "Hips"),
        (add_box("SashDrop", (0.11, 0.06, 0.42), (0, -0.15, 0.84), material=mat_crimson, bevel=0.015), "Hips"),
        (add_box("SashTrim", (0.12, 0.07, 0.04), (0, -0.15, 0.65), material=mat_gold), "Hips"),
        # Neck, head, noble mustache/beard silhouette, earrings, forehead tilak
        (add_cylinder("Neck", 0.082, 0.092, 0.09, 12, (0, 0, 1.52), material=mat_skin), "Head"),
        (add_uv_sphere("HeadMesh", 0.138, 16, 12, (0, 0, 1.67), (0.92, 1.02, 1.08), material=mat_skin), "Head"),
        (add_uv_sphere("HairBack", 0.145, 14, 10, (0, 0.045, 1.67), (0.94, 0.95, 0.85), material=mat_hair), "Head"),
        (add_box("Tilak", (0.018, 0.02, 0.045), (0, -0.138, 1.71), material=mat_crimson), "Head"),
        (add_uv_sphere("EarL", 0.026, 8, 6, (0.135, 0.0, 1.62), material=mat_gold), "Head"),
        (add_uv_sphere("EarR", 0.026, 8, 6, (-0.135, 0.0, 1.62), material=mat_gold), "Head"),
        # Iconic Golden Chola Makuta / Kireedam Royal Crown (multi-tiered!)
        (add_cylinder("CrownBand", 0.152, 0.146, 0.085, 18, (0, 0, 1.76), material=mat_gold), "Head"),
        (add_uv_sphere("CrownGem", 0.028, 10, 8, (0, -0.152, 1.77), material=mat_ruby), "Head"),
        (add_cylinder("CrownTier1", 0.138, 0.108, 0.13, 16, (0, 0, 1.85), material=mat_gold), "Head"),
        (add_cylinder("CrownTier2", 0.102, 0.068, 0.11, 14, (0, 0, 1.96), material=mat_gold), "Head"),
        (add_cylinder("CrownTier3", 0.062, 0.028, 0.09, 12, (0, 0, 2.05), material=mat_gold), "Head"),
        (add_uv_sphere("CrownFinial", 0.030, 10, 8, (0, 0, 2.11), material=mat_gold), "Head"),
        # Arms with royal golden armlets (Vanki) & wristbands
        (add_cylinder("UA_L", 0.072, 0.060, 0.33, 10, (0.28, 0, 1.30), (0, 0.12, 0), material=mat_skin), "UpperArm.L"),
        (add_cylinder("Vanki_L", 0.076, 0.074, 0.05, 12, (0.28, 0, 1.34), (0, 0.12, 0), material=mat_gold), "UpperArm.L"),
        (add_cylinder("FA_L", 0.058, 0.048, 0.30, 10, (0.31, 0, 1.00), (0, 0.06, 0), material=mat_skin), "Forearm.L"),
        (add_cylinder("Bangle_L", 0.056, 0.056, 0.04, 12, (0.32, 0, 0.90), (0, 0.06, 0), material=mat_gold), "Forearm.L"),
        (add_uv_sphere("Hand_L", 0.050, 10, 8, (0.33, 0, 0.84), (0.82, 0.9, 1.12), material=mat_skin), "Forearm.L"),
        (add_cylinder("UA_R", 0.072, 0.060, 0.33, 10, (-0.28, 0, 1.30), (0, -0.12, 0), material=mat_skin), "UpperArm.R"),
        (add_cylinder("Vanki_R", 0.076, 0.074, 0.05, 12, (-0.28, 0, 1.34), (0, -0.12, 0), material=mat_gold), "UpperArm.R"),
        (add_cylinder("FA_R", 0.058, 0.048, 0.30, 10, (-0.31, 0, 1.00), (0, -0.06, 0), material=mat_skin), "Forearm.R"),
        (add_cylinder("Bangle_R", 0.056, 0.056, 0.04, 12, (-0.32, 0, 0.90), (0, -0.06, 0), material=mat_gold), "Forearm.R"),
        (add_uv_sphere("Hand_R", 0.050, 10, 8, (-0.33, 0, 0.84), (0.82, 0.9, 1.12), material=mat_skin), "Forearm.R"),
        # Royal Chola Ceremonial Sword (Udayaval) in right hand pointing slightly forward-down
        (add_cylinder("SwordHilt", 0.022, 0.024, 0.18, 10, (-0.34, -0.05, 0.83), (1.15, 0, 0), material=mat_gold), "Forearm.R"),
        (add_box("SwordGuard", (0.14, 0.04, 0.04), (-0.34, -0.14, 0.79), (1.15, 0, 0), material=mat_gold), "Forearm.R"),
        (add_box("SwordBlade", (0.045, 0.015, 0.78), (-0.34, -0.49, 0.65), (1.15, 0, 0), material=mat_steel), "Forearm.R"),
        # Traditional Royal Veshti Legs + gold zari border + sandals
        (add_cylinder("Thigh_L", 0.112, 0.098, 0.46, 12, (0.12, 0, 0.73), material=mat_ivory), "Thigh.L"),
        (add_cylinder("Shin_L", 0.095, 0.088, 0.42, 12, (0.12, 0, 0.30), material=mat_ivory), "Shin.L"),
        (add_cylinder("Zari_L", 0.091, 0.091, 0.06, 12, (0.12, 0, 0.13), material=mat_gold), "Shin.L"),
        (add_box("Sandal_L", (0.12, 0.25, 0.06), (0.12, -0.04, 0.03), material=mat_gold, bevel=0.015), "Shin.L"),
        (add_cylinder("Thigh_R", 0.112, 0.098, 0.46, 12, (-0.12, 0, 0.73), material=mat_ivory), "Thigh.R"),
        (add_cylinder("Shin_R", 0.095, 0.088, 0.42, 12, (-0.12, 0, 0.30), material=mat_ivory), "Shin.R"),
        (add_cylinder("Zari_R", 0.091, 0.091, 0.06, 12, (-0.12, 0, 0.13), material=mat_gold), "Shin.R"),
        (add_box("Sandal_R", (0.12, 0.25, 0.06), (-0.12, -0.04, 0.03), material=mat_gold, bevel=0.015), "Shin.R"),
    ]

    objs = [p[0] for p in parts]
    apply_transforms(objs)
    for obj, bone_name in parts:
        _bind_part_to_bone(obj, arm_obj, bone_name)

    _make_action(arm_obj, "Idle", 40, _idle_keys)
    _make_action(arm_obj, "Walk", 29, lambda pb: _stride_keys(pb, 29, 0.48, 0.50, 0.42, 0.03, 0.05))
    _make_action(arm_obj, "Run", 21, lambda pb: _stride_keys(pb, 21, 0.80, 0.88, 0.68, 0.07, 0.14))
    _make_action(arm_obj, "Jump", 20, _jump_keys)
    arm_obj.animation_data.action = bpy.data.actions.get("Idle")

    _save(blend_dir, "raja_raja_cholan.blend")
    return export_glb(out_glb, [arm_obj] + objs, apply_modifiers=False, export_animations=True)


def build_chola_guard(out_glb, blend_dir):
    """Royal Chola temple/palace guard with bronze helmet, saffron/crimson sash, spear."""
    clear_scene()
    mat_skin = make_pbr_material("Mat_GuardSkin", base_color=(0.54, 0.35, 0.22, 1.0), roughness=0.58)
    mat_bronze = make_pbr_material("Mat_Bronze", base_color=(0.64, 0.45, 0.20, 1.0), metallic=0.84, roughness=0.30)
    mat_sash = make_pbr_material("Mat_GuardRed", base_color=(0.58, 0.11, 0.09, 1.0), roughness=0.70)
    mat_dhoti = make_pbr_material("Mat_GuardDhoti", base_color=(0.86, 0.80, 0.68, 1.0), roughness=0.78)
    mat_wood = make_pbr_material("Mat_SpearWood", base_color=(0.28, 0.17, 0.09, 1.0), roughness=0.68)

    arm_data = bpy.data.armatures.new("CholaGuard_Armature")
    arm_obj = bpy.data.objects.new("CholaGuard_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    b_hips = _create_bone(eb, "Hips", (0, 0, 0.94), (0, 0, 1.08))
    b_chest = _create_bone(eb, "Chest", (0, 0, 1.08), (0, 0, 1.46), b_hips, True)
    b_head = _create_bone(eb, "Head", (0, 0, 1.46), (0, 0, 1.76), b_chest, True)
    b_ual = _create_bone(eb, "UpperArm.L", (0.24, 0, 1.42), (0.28, 0, 1.12), b_chest)
    b_fal = _create_bone(eb, "Forearm.L", (0.28, 0, 1.12), (0.30, 0, 0.84), b_ual, True)
    b_uar = _create_bone(eb, "UpperArm.R", (-0.24, 0, 1.42), (-0.28, 0, 1.12), b_chest)
    b_far = _create_bone(eb, "Forearm.R", (-0.28, 0, 1.12), (-0.30, 0, 0.84), b_uar, True)
    b_thl = _create_bone(eb, "Thigh.L", (0.11, 0, 0.94), (0.11, 0, 0.50), b_hips)
    b_shl = _create_bone(eb, "Shin.L", (0.11, 0, 0.50), (0.11, 0, 0.08), b_thl, True)
    b_thr = _create_bone(eb, "Thigh.R", (-0.11, 0, 0.94), (-0.11, 0, 0.50), b_hips)
    b_shr = _create_bone(eb, "Shin.R", (-0.11, 0, 0.50), (-0.11, 0, 0.08), b_thr, True)
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = [
        (add_box("Torso", (0.40, 0.24, 0.42), (0, 0, 1.25), material=mat_bronze, bevel=0.05), "Chest"),
        (add_box("Sash", (0.42, 0.26, 0.12), (0, 0, 1.26), (0, 0.5, 0), material=mat_sash), "Chest"),
        (add_box("Pelvis", (0.35, 0.23, 0.18), (0, 0, 0.96), material=mat_dhoti, bevel=0.03), "Hips"),
        (add_box("Belt", (0.37, 0.25, 0.06), (0, 0, 1.05), material=mat_sash), "Hips"),
        (add_uv_sphere("Head", 0.132, 14, 10, (0, 0, 1.63), (0.92, 1.0, 1.06), material=mat_skin), "Head"),
        (add_cylinder("Helmet", 0.145, 0.095, 0.16, 14, (0, 0, 1.74), material=mat_bronze), "Head"),
        (add_cylinder("Plume", 0.02, 0.008, 0.14, 8, (0, 0, 1.88), material=mat_sash), "Head"),
        (add_cylinder("UA_L", 0.068, 0.056, 0.31, 10, (0.26, 0, 1.27), material=mat_skin), "UpperArm.L"),
        (add_cylinder("FA_L", 0.054, 0.045, 0.28, 10, (0.29, 0, 0.98), material=mat_skin), "Forearm.L"),
        (add_cylinder("UA_R", 0.068, 0.056, 0.31, 10, (-0.26, 0, 1.27), material=mat_skin), "UpperArm.R"),
        (add_cylinder("FA_R", 0.054, 0.045, 0.28, 10, (-0.29, 0, 0.98), material=mat_skin), "Forearm.R"),
        (add_cylinder("SpearShaft", 0.020, 0.020, 2.25, 8, (-0.34, -0.08, 1.15), material=mat_wood), "Forearm.R"),
        (add_cylinder("SpearTip", 0.042, 0.004, 0.24, 6, (-0.34, -0.08, 2.38), material=mat_bronze), "Forearm.R"),
        (add_cylinder("Thigh_L", 0.095, 0.082, 0.45, 10, (0.11, 0, 0.72), material=mat_dhoti), "Thigh.L"),
        (add_cylinder("Shin_L", 0.072, 0.058, 0.42, 10, (0.11, 0, 0.29), material=mat_skin), "Shin.L"),
        (add_cylinder("Thigh_R", 0.095, 0.082, 0.45, 10, (-0.11, 0, 0.72), material=mat_dhoti), "Thigh.R"),
        (add_cylinder("Shin_R", 0.072, 0.058, 0.42, 10, (-0.11, 0, 0.29), material=mat_skin), "Shin.R"),
    ]
    objs = [p[0] for p in parts]
    apply_transforms(objs)
    for obj, bone_name in parts:
        _bind_part_to_bone(obj, arm_obj, bone_name)

    _make_action(arm_obj, "Idle", 40, _idle_keys)
    _make_action(arm_obj, "Walk", 29, lambda pb: _stride_keys(pb, 29, 0.48, 0.50, 0.40, 0.03, 0.05))
    _make_action(arm_obj, "Run", 21, lambda pb: _stride_keys(pb, 21, 0.75, 0.85, 0.60, 0.06, 0.12))
    _make_action(arm_obj, "Jump", 20, _jump_keys)
    arm_obj.animation_data.action = bpy.data.actions.get("Idle")

    _save(blend_dir, "chola_guard.blend")
    return export_glb(out_glb, [arm_obj] + objs, apply_modifiers=False, export_animations=True)


def build_brihadeeswarar_temple(out_glb, blend_dir, scale_hint=1.0, dark_stone=False):
    """Monumental Dravidian-Chola Brihadeeswarar Temple (Srivimana + Mandapa + Nandi Pavilion)."""
    clear_scene()
    base_col = (0.64, 0.49, 0.34, 1.0) if not dark_stone else (0.58, 0.45, 0.33, 1.0)
    trim_col = (0.48, 0.35, 0.23, 1.0)
    mat_stone = make_pbr_material("Mat_CholaGranite", base_color=base_col, roughness=0.82)
    mat_trim = make_pbr_material("Mat_CarvedBand", base_color=trim_col, roughness=0.78)
    mat_gold = make_pbr_material("Mat_KalasamGold", base_color=(0.94, 0.73, 0.20, 1.0), metallic=0.92, roughness=0.22)
    mat_nandi = make_pbr_material("Mat_BlackGranite", base_color=(0.14, 0.14, 0.15, 1.0), roughness=0.48)
    mat_dark = make_pbr_material("Mat_SanctumDoor", base_color=(0.08, 0.06, 0.05, 1.0), roughness=0.92)

    parts = []
    # Grand raised Adhishthana terrace (plinth)
    parts.append(add_box("Terrace", (34.0, 56.0, 2.4), (0, 6.0, 1.2), material=mat_trim, bevel=0.12))
    # Sanctum cube (Garbhagriha)
    parts.append(add_box("SanctumBase", (22.0, 22.0, 10.2), (0, -8.0, 7.5), material=mat_stone, bevel=0.08))
    parts.append(add_box("SanctumCornice", (23.6, 23.6, 1.1), (0, -8.0, 12.8), material=mat_trim, bevel=0.08))
    # Pilasters around sanctum
    for p in (-9.0, -5.0, 0.0, 5.0, 9.0):
        parts.append(add_box(f"PilN_{p}", (1.1, 0.8, 9.6), (p, -19.2, 7.4), material=mat_trim))
        parts.append(add_box(f"PilS_{p}", (1.1, 0.8, 9.6), (p, 3.2, 7.4), material=mat_trim))
        parts.append(add_box(f"PilE_{p}", (0.8, 1.1, 9.6), (11.2, -8.0 + p, 7.4), material=mat_trim))
        parts.append(add_box(f"PilW_{p}", (0.8, 1.1, 9.6), (-11.2, -8.0 + p, 7.4), material=mat_trim))

    # Iconic 13-tier pyramidal Srivimana tower (soaring to ~44m!)
    z_cur = 13.4
    w_cur = 19.6
    for tier in range(13):
        h = 2.05 if tier < 5 else (1.75 if tier < 10 else 1.45)
        parts.append(add_box(f"VimanaT_{tier}", (w_cur, w_cur, h), (0, -8.0, z_cur + h * 0.5), material=mat_stone, bevel=0.05))
        # Carved cornice & miniature Kuta/Sala shrines
        parts.append(add_box(f"VimanaBand_{tier}", (w_cur + 0.9, w_cur + 0.9, 0.34), (0, -8.0, z_cur + h - 0.12), material=mat_trim))
        for k in (-1, 0, 1):
            off = k * (w_cur * 0.34)
            parts.append(add_box(f"KutaF_{tier}_{k}", (w_cur * 0.16, 0.65, h * 0.68), (off, -8.0 + w_cur * 0.51, z_cur + h * 0.45), material=mat_trim))
            parts.append(add_box(f"KutaB_{tier}_{k}", (w_cur * 0.16, 0.65, h * 0.68), (off, -8.0 - w_cur * 0.51, z_cur + h * 0.45), material=mat_trim))
            parts.append(add_box(f"KutaE_{tier}_{k}", (0.65, w_cur * 0.16, h * 0.68), (w_cur * 0.51, -8.0 + off, z_cur + h * 0.45), material=mat_trim))
            parts.append(add_box(f"KutaW_{tier}_{k}", (0.65, w_cur * 0.16, h * 0.68), (-w_cur * 0.51, -8.0 + off, z_cur + h * 0.45), material=mat_trim))
        z_cur += h
        w_cur = max(5.2, w_cur * 0.90)

    # Neck (Griva) + monolithic octagonal Shikhara Dome + gleaming golden Kumbam/Kalasam
    parts.append(add_cylinder("Griva", 3.6, 3.3, 1.8, 8, (0, -8.0, z_cur + 0.9), material=mat_trim))
    parts.append(add_uv_sphere("ShikharaDome", 4.4, 8, 6, (0, -8.0, z_cur + 3.2), (1.0, 1.0, 0.72), material=mat_stone, smooth=False))
    parts.append(add_cylinder("KalasamBase", 1.25, 0.65, 1.3, 12, (0, -8.0, z_cur + 6.3), material=mat_gold))
    parts.append(add_uv_sphere("KalasamBulb", 0.92, 12, 8, (0, -8.0, z_cur + 7.2), (1.0, 1.0, 1.15), material=mat_gold))
    parts.append(add_cylinder("KalasamSpire", 0.42, 0.06, 2.0, 10, (0, -8.0, z_cur + 8.6), material=mat_gold))

    # Forward Ardhamandapa & Mahamandapa hall (facing -Y -> Godot +Z)
    parts.append(add_box("Mahamandapa", (18.4, 24.0, 8.6), (0, 14.5, 6.7), material=mat_stone, bevel=0.08))
    parts.append(add_box("MandapaRoof", (19.6, 25.2, 0.9), (0, 14.5, 11.2), material=mat_trim))
    parts.append(add_box("SanctumPortal", (4.8, 1.0, 6.4), (0, 26.6, 5.6), material=mat_dark))
    # Grand stone entry stairs
    for i in range(6):
        parts.append(add_box(f"Stair_{i}", (9.6, 1.2, 0.42), (0, 27.2 + i * 1.0, 2.2 - i * 0.36), material=mat_trim))

    # Nandi Mandapam Pavilion & monolithic Nandi Bull directly in front (facing sanctum)
    parts.append(add_box("NandiBase", (10.5, 12.0, 1.8), (0, 42.0, 0.9), material=mat_trim, bevel=0.06))
    for px in (-4.4, 4.4):
        for py in (37.2, 46.8):
            parts.append(add_cylinder(f"NPillar_{px}_{py}", 0.48, 0.42, 6.2, 10, (px, py, 4.9), material=mat_stone))
    parts.append(add_box("NandiRoof", (11.2, 12.6, 1.0), (0, 42.0, 8.3), material=mat_trim, bevel=0.08))
    parts.append(add_box("NandiCap", (8.2, 9.4, 0.8), (0, 42.0, 9.1), material=mat_stone))
    # Sculpted monolithic Nandi bull
    parts.append(add_uv_sphere("NandiBody", 1.85, 12, 8, (0, 42.0, 3.3), (1.05, 1.65, 0.92), material=mat_nandi))
    parts.append(add_uv_sphere("NandiHump", 0.92, 10, 6, (0, 40.6, 4.4), (0.85, 0.85, 0.82), material=mat_nandi))
    parts.append(add_uv_sphere("NandiHead", 0.85, 10, 8, (0, 39.2, 4.2), (0.85, 1.25, 0.85), material=mat_nandi))

    apply_transforms(parts)
    merged = join_objects(parts, "BrihadeeswararTemple")
    if scale_hint != 1.0:
        merged.scale = (scale_hint, scale_hint, scale_hint)
        apply_transforms([merged])
    _save(blend_dir, "brihadeeswarar_temple.blend" if not dark_stone else "gangaikonda_temple.blend")
    return export_glb(out_glb, [merged])


def build_gopuram(out_glb, blend_dir, colorful=False):
    """Multi-tiered Dravidian Rajagopuram gateway tower (Chola sandstone OR painted Madurai style)."""
    clear_scene()
    if colorful:
        palette = [
            make_pbr_material("Mat_GopCream", base_color=(0.88, 0.80, 0.62, 1.0), roughness=0.78),
            make_pbr_material("Mat_GopRed", base_color=(0.74, 0.16, 0.14, 1.0), roughness=0.72),
            make_pbr_material("Mat_GopTeal", base_color=(0.12, 0.44, 0.48, 1.0), roughness=0.72),
            make_pbr_material("Mat_GopOchre", base_color=(0.86, 0.58, 0.16, 1.0), roughness=0.72),
        ]
    else:
        s1 = make_pbr_material("Mat_CholaGop1", base_color=(0.66, 0.50, 0.35, 1.0), roughness=0.82)
        s2 = make_pbr_material("Mat_CholaGop2", base_color=(0.54, 0.39, 0.26, 1.0), roughness=0.82)
        palette = [s1, s2, s1, s2]
    mat_gold = make_pbr_material("Mat_GopGold", base_color=(0.94, 0.74, 0.22, 1.0), metallic=0.90, roughness=0.22)

    parts = []
    # Split lower gateway base with passable archway!
    parts.append(add_box("GateLeft", (6.5, 9.5, 8.2), (-6.2, 0, 4.1), material=palette[0], bevel=0.08))
    parts.append(add_box("GateRight", (6.5, 9.5, 8.2), (6.2, 0, 4.1), material=palette[0], bevel=0.08))
    parts.append(add_box("GateLintel", (19.6, 10.2, 2.2), (0, 0, 9.0), material=palette[1], bevel=0.08))

    z_cur = 10.1
    wx, wy = 18.0, 9.4
    for tier in range(7):
        h = 2.6 - tier * 0.12
        mat = palette[tier % len(palette)]
        parts.append(add_box(f"GT_{tier}", (wx, wy, h), (0, 0, z_cur + h * 0.5), material=mat, bevel=0.05))
        parts.append(add_box(f"GB_{tier}", (wx + 0.7, wy + 0.7, 0.36), (0, 0, z_cur + h), material=palette[(tier + 1) % len(palette)]))
        z_cur += h
        wx *= 0.85
        wy *= 0.84

    # Barrel-vaulted Sala roof + 7 golden Kalasams along the ridge
    parts.append(add_cylinder("SalaRoof", wy * 0.62, wy * 0.62, wx * 1.06, 12, (0, 0, z_cur + 0.9), (0, math.pi / 2, 0), material=palette[1]))
    for i in range(-3, 4):
        x = i * (wx * 0.13)
        parts.append(add_cylinder(f"Kal_{i}", 0.24, 0.05, 1.35, 8, (x, 0, z_cur + wy * 0.62 + 1.35), material=mat_gold))

    apply_transforms(parts)
    merged = join_objects(parts, "GopuramColorful" if colorful else "GopuramChola")
    _save(blend_dir, "gopuram_colorful.blend" if colorful else "gopuram_chola.blend")
    return export_glb(out_glb, [merged])


def build_coconut_palm(out_glb, blend_dir):
    clear_scene()
    mat_trunk = make_pbr_material("Mat_PalmTrunk", base_color=(0.36, 0.28, 0.20, 1.0), roughness=0.90)
    mat_frond = make_pbr_material("Mat_PalmFrond", base_color=(0.14, 0.34, 0.11, 1.0), roughness=0.72)
    mat_coco = make_pbr_material("Mat_Coconut", base_color=(0.28, 0.34, 0.10, 1.0), roughness=0.78)

    parts = []
    segs = 8
    cur_x, cur_z = 0.0, 0.0
    for i in range(segs):
        h = 1.15
        nx = cur_x + 0.16 * (i / float(segs))
        parts.append(add_cylinder(f"Seg_{i}", 0.26 - i * 0.014, 0.24 - i * 0.014, h + 0.12, 8, (nx, 0, cur_z + h * 0.5), (0, 0.08 * (i / segs), 0), material=mat_trunk))
        cur_x = nx
        cur_z += h

    # 8 arching palm fronds radiating from crown
    for i in range(8):
        ang = i * (TAU := 2.0 * math.pi) / 8.0
        fx = cur_x + math.cos(ang) * 1.85
        fy = math.sin(ang) * 1.85
        parts.append(add_box(f"Frond_{i}", (3.8, 0.62, 0.08), (fx, fy, cur_z - 0.15), (0.0, 0.34, ang), material=mat_frond, bevel=0.02))
    # Coconut cluster
    for i in range(3):
        ang = i * 2.09
        parts.append(add_uv_sphere(f"Nut_{i}", 0.16, 8, 6, (cur_x + math.cos(ang) * 0.24, math.sin(ang) * 0.24, cur_z - 0.25), material=mat_coco))

    apply_transforms(parts)
    merged = join_objects(parts, "CoconutPalm")
    _save(blend_dir, "coconut_palm.blend")
    return export_glb(out_glb, [merged])


def build_chola_chariot(models_dir, blend_dir):
    """Drivable Royal Chola War Chariot / Ceremonial Ratham (chassis + ornate spoked wheel)."""
    clear_scene()
    mat_teak = make_pbr_material("Mat_ChariotTeak", base_color=(0.30, 0.15, 0.07, 1.0), roughness=0.58)
    mat_gold = make_pbr_material("Mat_ChariotGold", base_color=(0.94, 0.72, 0.20, 1.0), metallic=0.90, roughness=0.22)
    mat_crimson = make_pbr_material("Mat_ChariotCrimson", base_color=(0.66, 0.08, 0.10, 1.0), roughness=0.65)
    mat_lamp = make_pbr_material("Mat_TorchGlow", base_color=(1.0, 0.88, 0.55, 1.0), emission_color=(1.0, 0.78, 0.35, 1.0), emission_strength=4.5)

    parts = []
    # Front faces -Y -> Godot +Z
    parts.append(add_box("Deck", (2.1, 4.1, 0.26), (0, 0, 0.56), material=mat_teak, bevel=0.03))
    parts.append(add_box("TrimGold", (2.18, 4.18, 0.08), (0, 0, 0.44), material=mat_gold))
    # Carved side rails & front curved shield prow
    for sx in (-0.98, 0.98):
        parts.append(add_box(f"Rail_{sx}", (0.14, 3.6, 0.72), (sx, 0.15, 1.02), material=mat_teak, bevel=0.02))
        parts.append(add_box(f"RailTrim_{sx}", (0.18, 3.68, 0.08), (sx, 0.15, 1.38), material=mat_gold))
    parts.append(add_box("FrontProw", (2.05, 0.24, 0.92), (0, -1.92, 1.05), (0.18, 0, 0), material=mat_teak, bevel=0.04))
    parts.append(add_box("FrontShield", (1.2, 0.12, 0.62), (0, -2.08, 1.08), material=mat_gold, bevel=0.03))
    # 4 turned golden canopy pillars + domed temple canopy
    for px in (-0.88, 0.88):
        for py in (-0.65, 1.55):
            parts.append(add_cylinder(f"Pillar_{px}_{py}", 0.09, 0.07, 1.75, 10, (px, py, 1.85), material=mat_gold))
    parts.append(add_box("CanopyBase", (2.25, 2.75, 0.24), (0, 0.45, 2.78), material=mat_crimson, bevel=0.04))
    parts.append(add_cylinder("CanopyDome", 1.25, 0.65, 0.58, 8, (0, 0.45, 3.16), material=mat_gold))
    parts.append(add_uv_sphere("CanopyKalasam", 0.22, 10, 8, (0, 0.45, 3.60), (1.0, 1.0, 1.25), material=mat_gold))
    # Crimson Chola Tiger pennant flag at rear
    parts.append(add_cylinder("FlagPole", 0.04, 0.03, 1.85, 8, (0, 1.92, 2.45), material=mat_gold))
    parts.append(add_box("FlagCloth", (0.04, 0.95, 0.52), (0, 2.40, 3.05), material=mat_crimson))
    # Twin brass torch lamps at front corners
    for sx in (-0.75, 0.75):
        parts.append(add_uv_sphere(f"Torch_{sx}", 0.14, 8, 6, (sx, -2.05, 1.58), material=mat_lamp))

    apply_transforms(parts)
    chassis = join_objects(parts, "CholaChariotChassis")
    _save(blend_dir, "chola_chariot_chassis.blend")
    res_c = export_glb(os.path.join(models_dir, "chola_chariot_chassis.glb"), [chassis])

    # Ornate spoked temple chariot wheel (radius 0.48m — taller regal feel, axle along X)
    clear_scene()
    mat_teak = make_pbr_material("Mat_WheelTeak", base_color=(0.30, 0.15, 0.07, 1.0), roughness=0.62)
    mat_gold = make_pbr_material("Mat_WheelGold", base_color=(0.94, 0.72, 0.20, 1.0), metallic=0.88, roughness=0.25)
    wparts = [
        add_cylinder("WheelRim", 0.42, 0.42, 0.18, 22, (0, 0, 0), (0, math.pi / 2, 0), material=mat_teak),
        add_cylinder("WheelHub", 0.12, 0.12, 0.24, 12, (0, 0, 0), (0, math.pi / 2, 0), material=mat_gold),
    ]
    for i in range(8):
        ang = i * (2.0 * math.pi / 8.0)
        wparts.append(add_box(f"Spoke_{i}", (0.20, 0.045, 0.78), (0, 0, 0), (ang, 0, 0), material=mat_gold))
    apply_transforms(wparts)
    wheel = join_objects(wparts, "CholaChariotWheel")
    _save(blend_dir, "chola_chariot_wheel.blend")
    res_w = export_glb(os.path.join(models_dir, "chola_chariot_wheel.glb"), [wheel])
    return res_c, res_w


def main():
    project_root = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
    models_dir = os.path.join(project_root, "godot", "assets", "models")
    b_env = os.path.join(project_root, "blender", "environments")
    b_veh = os.path.join(project_root, "blender", "vehicles")
    b_char = os.path.join(project_root, "blender", "characters")
    ensure_dir(models_dir)

    results = {}
    print("[CHOLA] Generating Raja Raja Cholan I...")
    results["raja_raja_cholan"] = build_raja_raja_cholan(os.path.join(models_dir, "raja_raja_cholan.glb"), b_char)
    print("[CHOLA] Generating Royal Chola Guard...")
    results["chola_guard"] = build_chola_guard(os.path.join(models_dir, "chola_guard.glb"), b_char)
    print("[CHOLA] Generating Brihadeeswarar Temple...")
    results["brihadeeswarar_temple"] = build_brihadeeswarar_temple(os.path.join(models_dir, "brihadeeswarar_temple.glb"), b_env, 1.0, False)
    print("[CHOLA] Generating Gangaikonda Cholapuram Temple...")
    results["gangaikonda_temple"] = build_brihadeeswarar_temple(os.path.join(models_dir, "gangaikonda_temple.glb"), b_env, 0.90, True)
    print("[CHOLA] Generating Chola Sandstone Gopuram...")
    results["gopuram_chola"] = build_gopuram(os.path.join(models_dir, "gopuram_chola.glb"), b_env, False)
    print("[CHOLA] Generating Colorful Dravidian Gopuram...")
    results["gopuram_colorful"] = build_gopuram(os.path.join(models_dir, "gopuram_colorful.glb"), b_env, True)
    print("[CHOLA] Generating Coconut Palm...")
    results["coconut_palm"] = build_coconut_palm(os.path.join(models_dir, "coconut_palm.glb"), b_env)
    print("[CHOLA] Generating Royal Chola Chariot...")
    rc, rw = build_chola_chariot(models_dir, b_veh)
    results["chola_chariot_chassis"] = rc
    results["chola_chariot_wheel"] = rw

    manifest_path = os.path.join(project_root, "blender", "assets", "chola_manifest.json")
    write_manifest(manifest_path, {"assets": results, "all_valid": all(v.get("valid") for v in results.values())})
    for k, v in results.items():
        print(f"  [{'OK' if v.get('valid') else 'FAIL'}] {k}: {v['triangles']} tris, {v['bytes']} bytes, bbox={v['bbox_size']}")
    if not all(v.get("valid") for v in results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
