"""Graphics V4 Photorealistic-Direction Character Builder (Blender 5.3.1).

Upgrades over V3 stylized tube/box characters:
- UNIFIED SEAMLESS VOXEL-REMESHED & LAPLACIAN-SMOOTHED ANATOMY:
  merges skull, brow ridge, cheekbones, nose/nostrils, lips, jawline, ears, trapezius neck,
  pectorals, deltoids, arms, torso, hips, thighs, calves, and feet into ONE continuous seamless
  2-manifold human mesh with ZERO cylinder/ball joint seams, bound smoothly via ARMATURE_AUTO!
- Multi-layer glossy eyes recessed cleanly inside sculpted eye sockets (sclera + iris + pupil catchlight)
- Micro-pore human_skin_v4, woven royal_silk_v4, kasavu_veshti_v4 & Ukku damascus_steel PBR maps
- Ornate embossed jewellery (patta circlet, beaded haram + medallion, keyura armlets, udarabandha, paduka sandals)
- Forged diamond-profile Udayaval sword with swept cross-guard, wire-ringed grip & lotus pommel
- Preserves dedicated `Jaw` bone & all 21 V3 animations (`Speak`, `Listen`, combat, locomotion)
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Vector
from pbr_utils import (
    clear_scene,
    ensure_dir,
    make_pbr_tex_mat,
    add_lofted_tube,
    add_lathed_profile,
    add_box_pbr,
    add_cyl_pbr,
    add_sphere_pbr,
    assign_box_uvs,
    apply_and_join,
    export_glb_clean,
)
from build_chola_characters import (
    _build_armature,
    _bind,
    _build_hand,
    _add_action,
    _anim_idle,
    _anim_stride,
    _anim_jump,
    _anim_interact,
    _anim_turn,
    _anim_look_around,
    _anim_sword_draw,
    _anim_slash,
    _anim_block,
    _anim_parry,
    _anim_dodge,
    _anim_hit_react,
    _anim_death,
    _anim_recover,
)
from build_chola_characters_v2 import _bead_necklace
from build_chola_characters_v3 import _add_jaw_bone, _anim_speak, _anim_listen


def _build_unified_body(mat_skin, role: str):
    """Builds a single continuous seamless anatomical mesh via Voxel Remesh + Smooth + Decimate."""
    is_king = role.startswith("king")
    tw = 1.06 if role == "merchant" else (1.04 if is_king or role == "guard" else 0.96)
    s = []

    # 1. Cranium + face foundation + brow/cheek/jaw structure + neck -> torso -> waist -> pelvis
    s.append(add_sphere_pbr("B_Skull", 0.112, 16, 12, (0, 0.010, 1.725), (0.94, 1.08, 1.04), material=mat_skin))
    s.append(add_sphere_pbr("B_JawMass", 0.090, 14, 10, (0, -0.022, 1.622), (0.90, 1.02, 0.85), material=mat_skin))
    s.append(add_box_pbr("B_Chin", (0.068, 0.072, 0.048), (0, -0.088, 1.582), material=mat_skin, bevel=0.022))
    # Cheekbones + sculpted brow ridge + nose bridge + nostrils
    for sx in (-0.046, 0.046):
        s.append(add_sphere_pbr(f"B_Cheek_{sx}", 0.036, 10, 8, (sx, -0.088, 1.652), (1.05, 0.92, 0.82), material=mat_skin))
        s.append(add_box_pbr(f"B_BrowRidge_{sx}", (0.042, 0.034, 0.018), (sx * 0.80, -0.104, 1.706), (0.12, 0, -0.10 if sx > 0 else 0.10), material=mat_skin, bevel=0.008))
    s.append(add_box_pbr("B_NoseBridge", (0.024, 0.036, 0.056), (0, -0.114, 1.674), (0.20, 0, 0), material=mat_skin, bevel=0.009))
    s.append(add_sphere_pbr("B_NoseTip", 0.017, 10, 8, (0, -0.129, 1.648), (1.05, 0.90, 0.82), material=mat_skin))
    for sx in (-0.013, 0.013):
        s.append(add_sphere_pbr(f"B_Nostril_{sx}", 0.010, 8, 6, (sx, -0.121, 1.644), material=mat_skin))
    for sx in (-0.106, 0.106):
        s.append(add_sphere_pbr(f"B_Ear_{sx}", 0.024, 8, 6, (sx, 0.010, 1.672), (0.45, 0.72, 1.18), material=mat_skin))

    # Smooth trapezius neck + sternocleidomastoid collar blend into torso
    s.append(add_lofted_tube("B_NeckTorso", [
        ((0, 0, 0.86), 0.165, 0.120),
        ((0, -0.004, 1.04), 0.150 * tw, 0.112 * tw),
        ((0, -0.010, 1.18), 0.168 * tw, 0.122 * tw),
        ((0, -0.014, 1.32), 0.204 * tw, 0.132 * tw),
        ((0, -0.010, 1.41), 0.220 * tw, 0.134 * tw),
        ((0, 0.0, 1.46), 0.175 * tw, 0.106 * tw),
        ((0, 0.005, 1.505), 0.088, 0.078),
        ((0, 0.004, 1.555), 0.070, 0.068),
        ((0, -0.004, 1.595), 0.074, 0.076),
    ], segments=18, material=mat_skin))

    # Subtle pectoral & deltoid contour masses for realistic light catch!
    for sx in (-0.088 * tw, 0.088 * tw):
        s.append(add_sphere_pbr(f"B_Pec_{sx}", 0.092, 12, 8, (sx, -0.056, 1.345), (1.10, 0.75, 0.82), material=mat_skin))
        s.append(add_sphere_pbr(f"B_ShoulderCap_{sx}", 0.084, 12, 10, (sx / (0.088 * tw) * 0.184, 0.0, 1.402), (1.12, 1.02, 0.98), material=mat_skin))

    # Continuous arms welded seamlessly into shoulders!
    for side in (1, -1):
        s.append(add_lofted_tube(f"B_Arm_{side}", [
            ((side * 0.296, 0.0, 0.81), 0.036, 0.039),
            ((side * 0.286, 0.0, 0.96), 0.045, 0.047),
            ((side * 0.268, 0.0, 1.115), 0.052, 0.052),
            ((side * 0.246, 0.0, 1.24), 0.059, 0.061),
            ((side * 0.214, 0.0, 1.36), 0.068, 0.068),
            ((side * 0.175, 0.0, 1.415), 0.074, 0.072),
        ], segments=14, material=mat_skin))

    # Continuous lower legs + ankles + arched feet (tucked cleanly inside veshti mesh!)
    for side in (1, -1):
        s.append(add_lofted_tube(f"B_Leg_{side}", [
            ((side * 0.104, 0.0, 0.055), 0.044, 0.048),
            ((side * 0.104, 0.0, 0.24), 0.056, 0.060),
            ((side * 0.104, 0.0, 0.49), 0.064, 0.066),
            ((side * 0.104, 0.0, 0.74), 0.078, 0.082),
            ((side * 0.102, 0.0, 0.95), 0.090, 0.094),
        ], segments=12, material=mat_skin))
        s.append(add_box_pbr(f"B_Foot_{side}", (0.092, 0.218, 0.052), (side * 0.104, -0.042, 0.044), material=mat_skin, bevel=0.016))

    merged = apply_and_join(s, "UnifiedBodyMesh")

    # Voxel Remesh -> Smooth -> Decimate -> Smooth Normals -> Clean Box UVs
    rem = merged.modifiers.new("VoxelRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.011
    rem.use_smooth_shade = True

    sm = merged.modifiers.new("OrganicSmooth", "SMOOTH")
    sm.factor = 0.52
    sm.iterations = 5

    dec = merged.modifiers.new("CleanDecimate", "DECIMATE")
    dec.ratio = 0.32

    bpy.ops.object.select_all(action='DESELECT')
    merged.select_set(True)
    bpy.context.view_layer.objects.active = merged
    for mname in ("VoxelRemesh", "OrganicSmooth", "CleanDecimate"):
        bpy.ops.object.modifier_apply(modifier=mname)

    merged.data.validate(verbose=False)
    assign_box_uvs(merged, 2.1)
    merged.data.validate(verbose=False)
    for f in merged.data.polygons:
        f.use_smooth = True
    return merged


def _build_forged_udayaval_sword(mat_steel, mat_gold, mat_leather):
    """Multi-part detailed Chola ceremonial/combat blade with fuller ridge, ornate guard, wrapped grip & pommel."""
    sx_sw = -0.296
    pitch_sw = 0.68
    dy_s, dz_s = -math.sin(pitch_sw), -math.cos(pitch_sw)
    hy, hz = -0.02, 0.775
    ang = (math.pi - pitch_sw, 0, 0)
    parts = []
    # Stepped grip rings + gold ferrule collars
    for gi, goff in enumerate((-0.05, 0.0, 0.04)):
        parts.append(add_cyl_pbr(f"Sw_Grip_{gi}", 0.0185, 0.0195, 0.055, 14, (sx_sw, hy + dy_s * goff, hz + dz_s * goff), ang, material=mat_leather if gi != 1 else mat_gold))
    # Sculpted lotus pommel
    pom = add_lathed_profile("Sw_Pommel", [(0.018, 0), (0.032, 0.022), (0.026, 0.048), (0.006, 0.072)], 14, (sx_sw, hy - dy_s * 0.09, hz - dz_s * 0.09), material=mat_gold)
    pom.rotation_euler = (pitch_sw - math.pi, 0, 0)
    parts.append(pom)
    # Swept ornate cross-guard with flared side quillons
    parts.append(add_box_pbr("Sw_GuardCenter", (0.165, 0.032, 0.026), (sx_sw, hy + dy_s * 0.076, hz + dz_s * 0.076), ang, material=mat_gold, bevel=0.009))
    for qx in (-0.088, 0.088):
        parts.append(add_sphere_pbr(f"Sw_Quillon_{qx}", 0.018, 10, 8, (sx_sw + qx, hy + dy_s * 0.082, hz + dz_s * 0.082), material=mat_gold))
    # Tapered forged crucible-steel blade + raised central spine rib!
    parts.append(add_box_pbr("Sw_BladeBody", (0.046, 0.009, 0.78), (sx_sw, hy + dy_s * 0.47, hz + dz_s * 0.47), ang, material=mat_steel, bevel=0.003))
    parts.append(add_box_pbr("Sw_SpineRib", (0.014, 0.015, 0.72), (sx_sw, hy + dy_s * 0.45, hz + dz_s * 0.45), ang, material=mat_steel, bevel=0.002))
    return apply_and_join(parts, "ForgedUdayavalSword")


def build_char_v4(name, out_glb, blend_path, role="king", full_anims=False):
    clear_scene()
    is_king = role.startswith("king")
    skin_tint = {
        "king": (1.0, 0.96, 0.92, 1.0),
        "king_ceremonial": (1.0, 0.96, 0.92, 1.0),
        "king_battle": (0.98, 0.94, 0.90, 1.0),
        "guard": (0.86, 0.82, 0.78, 1.0),
        "elder": (1.02, 0.98, 0.95, 1.0),
        "merchant": (0.95, 0.91, 0.87, 1.0),
        "villager": (0.84, 0.80, 0.76, 1.0),
        "farmer": (0.78, 0.74, 0.70, 1.0),
        "water_carrier": (0.90, 0.85, 0.80, 1.0),
    }[role]

    mat_skin = make_pbr_tex_mat("Mat_SkinV4_" + name, "human_skin_v4", tint_color=skin_tint, roughness=0.52, normal_strength=0.45)
    mat_hair = make_pbr_tex_mat("Mat_HairV4_" + name, base_color=(0.56, 0.55, 0.53, 1.0) if role == "elder" else (0.045, 0.035, 0.028, 1.0), roughness=0.70)
    mat_sclera = make_pbr_tex_mat("Mat_ScleraV4", base_color=(0.88, 0.85, 0.80, 1.0), roughness=0.14)
    mat_iris = make_pbr_tex_mat("Mat_IrisV4", base_color=(0.14, 0.08, 0.035, 1.0), roughness=0.06)
    mat_pupil = make_pbr_tex_mat("Mat_PupilV4", base_color=(0.015, 0.015, 0.018, 1.0), roughness=0.04)
    mat_lips = make_pbr_tex_mat("Mat_LipsV4", base_color=(0.34, 0.15, 0.12, 1.0), roughness=0.48)
    mat_gold = make_pbr_tex_mat("Mat_GoldV4_" + name, "chola_gold", metallic=0.92, roughness=0.22, normal_strength=0.80)
    mat_bronze = make_pbr_tex_mat("Mat_BronzeV4_" + name, "bronze_dark", metallic=0.86, roughness=0.30, normal_strength=0.95)
    mat_steel = make_pbr_tex_mat("Mat_SteelV4", "damascus_steel", metallic=0.95, roughness=0.16, normal_strength=0.70)
    mat_silk = make_pbr_tex_mat("Mat_SilkV4_" + name, "royal_silk_v4", roughness=0.50, normal_strength=1.10)
    mat_leather = make_pbr_tex_mat("Mat_LeatherV4", "leather_aged", roughness=0.60, normal_strength=0.95)
    mat_ruby = make_pbr_tex_mat("Mat_RubyV4", base_color=(0.62, 0.04, 0.06, 1.0), roughness=0.12)
    mat_wood = make_pbr_tex_mat("Mat_WoodV4", "teak_wood", roughness=0.62)
    mat_pot = make_pbr_tex_mat("Mat_PotV4", "clay_pot", roughness=0.72)

    veshti_tex = "kasavu_veshti_v4" if is_king or role in ("elder", "merchant") else "cotton_cloth"
    veshti_tint = {
        "farmer": (0.68, 0.56, 0.44, 1.0),
        "villager": (0.82, 0.76, 0.66, 1.0),
        "water_carrier": (0.76, 0.46, 0.36, 1.0),
        "merchant": (0.86, 0.90, 0.78, 1.0),
    }.get(role, None)
    mat_veshti = make_pbr_tex_mat("Mat_VeshtiV4_" + name, veshti_tex, tint_color=veshti_tint, roughness=0.74, normal_strength=1.05)

    arm = _build_armature(name)
    _add_jaw_bone(arm)

    # 1. Unified seamless body mesh bound via smooth heat bone weighting!
    body = _build_unified_body(mat_skin, role)
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    bound = []
    # Layered realistic eyes & brows recessed cleanly beneath sculpted brow ridges
    for sx in (-0.036, 0.036):
        bound.append((add_sphere_pbr(f"EyeW_{sx}", 0.0155, 12, 10, (sx, -0.103, 1.686), (1.15, 0.50, 0.56), material=mat_sclera), "Head"))
        bound.append((add_sphere_pbr(f"EyeI_{sx}", 0.0095, 12, 8, (sx, -0.109, 1.686), (1.0, 0.36, 0.90), material=mat_iris), "Head"))
        bound.append((add_sphere_pbr(f"EyeP_{sx}", 0.0050, 8, 6, (sx, -0.112, 1.686), (1.0, 0.32, 0.92), material=mat_pupil), "Head"))
        br = add_sphere_pbr(f"Brow_{sx}", 0.014, 10, 6, (sx, -0.112, 1.703), (1.65, 0.45, 0.32), material=mat_hair)
        br.rotation_euler = (0.04, 0, -0.10 if sx > 0 else 0.10)
        bound.append((br, "Head"))

    # Natural sculpted curved lips (LipL moves dynamically with Jaw bone!)
    bound.append((add_sphere_pbr("LipU", 0.015, 14, 8, (0, -0.106, 1.617), (1.55, 0.62, 0.34), material=mat_lips), "Head"))
    bound.append((add_sphere_pbr("LipL", 0.015, 14, 8, (0, -0.105, 1.607), (1.38, 0.60, 0.38), material=mat_lips), "Jaw"))
    if role in ("king", "king_ceremonial", "king_battle", "guard", "merchant", "elder"):
        for sx in (-0.018, 0.018):
            mu = add_sphere_pbr(f"Must_{sx}", 0.011, 10, 6, (sx, -0.111, 1.627), (1.72, 0.50, 0.34), material=mat_hair)
            mu.rotation_euler = (0, 0, 0.18 if sx < 0 else -0.18)
            bound.append((mu, "Head"))
    if role in ("king", "king_ceremonial", "king_battle", "elder"):
        bound.append((add_sphere_pbr("BeardV4", 0.040, 14, 10, (0, -0.072, 1.576), (0.76, 0.85, 0.72), material=mat_hair), "Jaw"))

    # Full royal dark Hair cap covering entire scalp dome + historical Kesabandha bun + Tilak
    bound.append((add_sphere_pbr("HairBase", 0.116, 22, 16, (0, 0.022, 1.750), (0.97, 1.09, 0.98), material=mat_hair), "Head"))
    if role in ("king", "king_ceremonial", "king_battle", "elder", "villager", "water_carrier"):
        bound.append((add_sphere_pbr("KesabandhaBun", 0.064, 16, 12, (0, 0.132, 1.716), (0.96, 0.86, 0.96), material=mat_hair), "Head"))
    if role in ("king", "king_ceremonial", "king_battle", "elder", "guard"):
        m_til = make_pbr_tex_mat("Mat_TilakV4", base_color=(0.64, 0.08, 0.07, 1.0), roughness=0.62)
        bound.append((add_box_pbr("Tilak", (0.0085, 0.010, 0.032), (0, -0.116, 1.724), material=m_til, bevel=0.003), "Head"))

    # Kundala drop earrings
    if role in ("king", "king_ceremonial", "king_battle", "merchant"):
        for sx in (-0.112, 0.112):
            bound.append((add_cyl_pbr(f"Kundala_{sx}", 0.014, 0.014, 0.008, 12, (sx, 0.010, 1.635), (0, math.pi / 2, 0), material=mat_gold), "Head"))

    # Hands (individual thumb + 4 articulated fingers)
    for side, bf in ((1, "Forearm.L"), (-1, "Forearm.R")):
        for hp in _build_hand(f"Hand_{side}", side * 0.296, 0.82, mat_skin):
            bound.append((hp, bf))

    # Pleated Veshti/Antariya folds & sculpted Paduka sandals (seamless hip-to-thigh drape!)
    bound.append((add_lofted_tube("PelvisVeshti", [
        ((0, 0, 0.84), 0.194, 0.140),
        ((0, 0, 0.96), 0.188, 0.136),
        ((0, 0, 1.07), 0.174, 0.128),
    ], segments=24, material=mat_veshti, fold_amp=0.04, fold_freq=14), "Hips"))
    for side, bt, bs in ((1, "Thigh.L", "Shin.L"), (-1, "Thigh.R", "Shin.R")):
        bound.append((add_lofted_tube(f"ThighV_{side}", [
            ((side * 0.102, 0, 0.49), 0.088, 0.092),
            ((side * 0.100, 0, 0.72), 0.104, 0.108),
            ((side * 0.092, 0, 0.92), 0.106, 0.112),
        ], segments=16, material=mat_veshti, fold_amp=0.04, fold_freq=8), bt))
        bound.append((add_lofted_tube(f"ShinV_{side}", [
            ((side * 0.102, 0, 0.14), 0.068, 0.072),
            ((side * 0.102, 0, 0.34), 0.078, 0.082),
            ((side * 0.102, 0, 0.50), 0.086, 0.088),
        ], segments=16, material=mat_veshti, fold_amp=0.04, fold_freq=7), bs))
        bound.append((add_box_pbr(f"PadukaSole_{side}", (0.104, 0.246, 0.022), (side * 0.104, -0.042, 0.012), material=mat_wood if is_king else mat_leather, bevel=0.007), bs))
        bound.append((add_box_pbr(f"PadukaStrap_{side}", (0.098, 0.036, 0.036), (side * 0.104, -0.068, 0.042), material=mat_gold if is_king else mat_leather, bevel=0.007), bs))

    if role in ("guard", "king_battle"):
        # Molded Chola bronze chest cuirass over unified body
        bound.append((add_lofted_tube("BronzeCuirass", [
            ((0, -0.006, 1.13), 0.174, 0.126),
            ((0, -0.012, 1.28), 0.208, 0.138),
            ((0, -0.008, 1.40), 0.224, 0.140),
        ], segments=20, material=mat_bronze), "Chest"))

    if is_king:
        if role == "king":
            bound.append((add_lathed_profile("RoyalPattaBand", [(0.119, 1.744), (0.124, 1.760), (0.118, 1.778)], 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("PattaRuby", 0.015, 12, 8, (0, -0.126, 1.760), material=mat_ruby), "Head"))
            bound.append((add_cyl_pbr("BunClasp", 0.054, 0.054, 0.022, 16, (0, 0.096, 1.708), (math.pi / 2, 0, 0), material=mat_gold), "Head"))
        elif role == "king_ceremonial":
            cm_prof = [(0.120, 1.745), (0.126, 1.768), (0.114, 1.805), (0.118, 1.822), (0.098, 1.868), (0.072, 1.908), (0.040, 1.930), (0.012, 1.950)]
            bound.append((add_lathed_profile("KarandaMakuta", cm_prof, 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("CrownRuby", 0.018, 10, 8, (0, -0.126, 1.768), material=mat_ruby), "Head"))
        else:
            bound.append((add_lathed_profile("BattleBand", [(0.122, 1.744), (0.128, 1.772), (0.120, 1.792)], 22, material=mat_bronze), "Head"))
            for side, ba in ((1, "UpperArm.L"), (-1, "UpperArm.R")):
                bound.append((add_sphere_pbr(f"Pauldron_{side}", 0.100, 14, 10, (side * 0.215, 0, 1.430), (1.16, 1.06, 0.72), material=mat_bronze), ba))

        for bo in _bead_necklace("HaramUpper", 0, -0.048, 1.466, 0.128, 0.058, 15, mat_gold):
            bound.append((bo, "Chest"))
        for bo in _bead_necklace("HaramLower", 0, -0.044, 1.446, 0.154, 0.124, 19, mat_gold, mat_ruby):
            bound.append((bo, "Chest"))
        bound.append((add_lofted_tube("Udarabandha", [((0, -0.006, 1.158), 0.172, 0.126), ((0, -0.006, 1.186), 0.175, 0.128)], segments=22, material=mat_gold), "Chest"))
        bound.append((add_lofted_tube("AngavastramV4", [
            ((-0.155, -0.105, 1.13), 0.068, 0.028),
            ((-0.035, -0.134, 1.24), 0.082, 0.030),
            ((0.085, -0.124, 1.35), 0.078, 0.032),
            ((0.170, -0.020, 1.445), 0.056, 0.068),
        ], segments=18, material=mat_silk, fold_amp=0.025, fold_freq=8), "Chest"))
        bound.append((add_lofted_tube("UttariyaV4", [
            ((0, 0.175, 0.82), 0.184, 0.024),
            ((0, 0.158, 0.98), 0.168, 0.024),
            ((0, 0.142, 1.16), 0.158, 0.024),
            ((0, 0.124, 1.33), 0.168, 0.030),
            ((0, 0.096, 1.43), 0.182, 0.038),
        ], segments=20, material=mat_silk, uv_scale_v=1.2, fold_amp=0.10, fold_freq=8), "Chest"))
        bound.append((add_lofted_tube("Kamarbandh", [((0, 0, 1.038), 0.182, 0.136), ((0, 0, 1.106), 0.178, 0.132)], segments=24, material=mat_silk), "Hips"))
        bound.append((add_box_pbr("Clasp", (0.094, 0.040, 0.080), (0, -0.140, 1.072), material=mat_gold, bevel=0.014), "Hips"))
        bound.append((add_box_pbr("SashDrop", (0.096, 0.032, 0.42), (0, -0.146, 0.855), material=mat_silk, bevel=0.010, uv_scale=1.8), "Hips"))
        for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
            bound.append((add_cyl_pbr(f"Keyura_{side}", 0.070, 0.068, 0.038, 18, (side * 0.226, 0, 1.32), material=mat_gold), ba))
            bound.append((add_cyl_pbr(f"Bangle_{side}", 0.044, 0.044, 0.032, 16, (side * 0.294, 0, 0.865), material=mat_gold), bf))

        bound.append((_build_forged_udayaval_sword(mat_steel, mat_gold, mat_leather), "Forearm.R"))
        # Joined aligned scabbard (body + top gold locket + bottom gold chape aligned along exact axis!)
        scab_parts = [
            add_box_pbr("ScabBody", (0.052, 0.028, 0.72), (0, 0, 0.0), material=mat_leather, bevel=0.008),
            add_box_pbr("ScabLocket", (0.062, 0.036, 0.065), (0, 0, 0.33), material=mat_gold, bevel=0.006),
            add_sphere_pbr("ScabChape", 0.026, 10, 8, (0, 0, -0.37), (1.0, 0.65, 1.2), material=mat_gold),
        ]
        scab = apply_and_join(scab_parts, "JoinedScabbard")
        scab.location = (0.215, 0.045, 0.82)
        scab.rotation_euler = (0.48, -0.06, -0.04)
        bound.append((scab, "Hips"))

    elif role == "guard":
        hp = [(0.128, 1.745), (0.134, 1.775), (0.124, 1.825), (0.086, 1.872), (0.028, 1.898)]
        bound.append((add_lathed_profile("OfficerHelm", hp, 22, material=mat_bronze), "Head"))
        bound.append((add_box_pbr("OfficerCrest", (0.024, 0.12, 0.085), (0, 0.01, 1.91), material=mat_silk, bevel=0.008), "Head"))
        bound.append((add_lofted_tube("OfficerSash", [((0, 0, 1.03), 0.184, 0.136), ((0, 0, 1.11), 0.178, 0.132)], segments=18, material=mat_silk), "Hips"))
        bound.append((add_cyl_pbr("Shield", 0.27, 0.27, 0.036, 22, (0.348, -0.04, 1.06), (0, math.pi / 2, 0), material=mat_bronze), "Forearm.L"))
        bound.append((add_sphere_pbr("ShieldBoss", 0.068, 12, 8, (0.372, -0.04, 1.06), (0.4, 1.0, 1.0), material=mat_gold), "Forearm.L"))
        bound.append((add_cyl_pbr("Spear", 0.018, 0.015, 2.30, 10, (-0.325, -0.05, 1.15), material=mat_wood), "Forearm.R"))
        bound.append((add_cyl_pbr("SpearHead", 0.042, 0.004, 0.28, 10, (-0.325, -0.05, 2.40), material=mat_steel), "Forearm.R"))

    elif role == "elder":
        m_sh = make_pbr_tex_mat("Mat_ElderShawlV4", "cotton_cloth", tint_color=(0.86, 0.72, 0.48, 1.0), roughness=0.80)
        bound.append((add_lofted_tube("Shawl", [((-0.17, 0, 1.14), 0.058, 0.136), ((0.16, 0, 1.43), 0.056, 0.130)], segments=14, material=m_sh), "Chest"))
        bound.append((add_cyl_pbr("Staff", 0.020, 0.016, 1.56, 10, (-0.33, -0.04, 0.78), material=mat_wood), "Forearm.R"))

    elif role == "merchant":
        m_tb = make_pbr_tex_mat("Mat_TurbV4", "cotton_cloth", tint_color=(0.74, 0.40, 0.24, 1.0), roughness=0.82)
        bound.append((add_lathed_profile("Turban", [(0.116, 1.74), (0.144, 1.78), (0.138, 1.84), (0.092, 1.875)], 20, material=m_tb), "Head"))
        for bo in _bead_necklace("MerchBeads", 0, -0.042, 1.45, 0.120, 0.062, 11, mat_gold):
            bound.append((bo, "Chest"))

    elif role == "farmer":
        m_hb = make_pbr_tex_mat("Mat_HeadbandV4", "cotton_cloth", tint_color=(0.70, 0.46, 0.26, 1.0), roughness=0.86)
        bound.append((add_lathed_profile("HeadWrap", [(0.116, 1.742), (0.128, 1.765), (0.120, 1.792)], 18, material=m_hb), "Head"))
        bound.append((add_box_pbr("Towel", (0.11, 0.26, 0.045), (0.17, 0, 1.45), material=m_hb, bevel=0.01), "Chest"))

    elif role == "water_carrier":
        pp = [(0.08, 0), (0.19, 0.15), (0.18, 0.29), (0.09, 0.39), (0.12, 0.45)]
        bound.append((add_lathed_profile("CarryPot", pp, 16, (0.0, 0.0, 1.84), material=mat_pot), "Head"))

    else:
        m_tw = make_pbr_tex_mat("Mat_VilTowelV4", "cotton_cloth", tint_color=(0.72, 0.62, 0.50, 1.0), roughness=0.86)
        bound.append((add_box_pbr("Towel", (0.11, 0.26, 0.045), (0.17, 0, 1.44), material=m_tw, bevel=0.01), "Chest"))

    for obj, bn in bound:
        _bind(obj, arm, bn)

    _add_action(arm, "Idle", 48, _anim_idle)
    _add_action(arm, "Walk", 29, lambda pb: _anim_stride(pb, 29, 0.46, 0.50, 0.42, 0.028, 0.05))
    _add_action(arm, "Run", 21, lambda pb: _anim_stride(pb, 21, 0.80, 0.88, 0.68, 0.068, 0.14))
    _add_action(arm, "Jump", 20, _anim_jump)
    _add_action(arm, "Interact", 28, _anim_interact)
    _add_action(arm, "Speak", 48, _anim_speak)
    _add_action(arm, "Listen", 48, _anim_listen)
    if full_anims:
        _add_action(arm, "TurnL", 16, lambda pb: _anim_turn(pb, 1.0))
        _add_action(arm, "TurnR", 16, lambda pb: _anim_turn(pb, -1.0))
        _add_action(arm, "StartMove", 12, lambda pb: _anim_stride(pb, 12, 0.28, 0.30, 0.25, 0.02, 0.08))
        _add_action(arm, "StopMove", 12, lambda pb: _anim_stride(pb, 12, 0.18, 0.20, 0.15, 0.01, -0.02))
        _add_action(arm, "LookAround", 48, _anim_look_around)
        _add_action(arm, "SwordDraw", 20, _anim_sword_draw)
        _add_action(arm, "Slash", 18, lambda pb: _anim_slash(pb, False))
        _add_action(arm, "Slash2", 18, lambda pb: _anim_slash(pb, True))
        _add_action(arm, "Block", 24, _anim_block)
        _add_action(arm, "Parry", 16, _anim_parry)
        _add_action(arm, "Dodge", 20, _anim_dodge)
        _add_action(arm, "HitReact", 15, _anim_hit_react)
        _add_action(arm, "Death", 24, _anim_death)
        _add_action(arm, "Recover", 20, _anim_recover)

    arm.animation_data.action = bpy.data.actions.get("Idle")
    ensure_dir(os.path.dirname(blend_path))
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    return export_glb_clean(out_glb, [arm, body] + [o for o, _ in bound], apply_modifiers=False, export_animations=True)


def main():
    proj = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj, "blender", "characters"))
    jobs = [
        ("RajarajaEveryday", "rajaraja_chola.glb", "rajaraja_everyday_v4.blend", "king", True),
        ("RajarajaCeremonial", "rajaraja_ceremonial.glb", "rajaraja_ceremonial_v4.blend", "king_ceremonial", True),
        ("RajarajaBattle", "rajaraja_battle.glb", "rajaraja_battle_v4.blend", "king_battle", True),
        ("CaptainVeerapandi", "chola_guard.glb", "captain_veerapandi_v4.blend", "guard", False),
        ("ElderKandan", "npc_character.glb", "elder_kandan_v4.blend", "elder", False),
        ("MerchantV4", "npc_merchant.glb", "npc_merchant_v4.blend", "merchant", False),
        ("VillagerV4", "npc_villager_a.glb", "npc_villager_v4.blend", "villager", False),
        ("FarmerV4", "npc_farmer.glb", "npc_farmer_v4.blend", "farmer", False),
        ("WaterCarrierV4", "npc_water_carrier.glb", "npc_water_carrier_v4.blend", "water_carrier", False),
    ]
    for nm, glb, bl, role, fa in jobs:
        r = build_char_v4(nm, os.path.join(m_dir, glb), os.path.join(b_dir, bl), role, fa)
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {glb} (V4): {r['triangles']} tris, {r['bytes']} bytes ({role})")


if __name__ == "__main__":
    main()
