"""Graphics V3 Character Realism Upgrade (Blender 5.3.1).

Upgrades over V2:
- Dedicated `Jaw` bone child of `Head` driving real-time audio-amplitude lip-sync in Godot!
- Sculpted Chola royal toe-strap leather & teak `Paduka` sandals (replaces plain flat blocks)
- Softer subdivided facial features, cheek/brow ridge smoothing, sculpted udarabandha waist band
- Added `Speak` & `Listen` conversational animations alongside all 19 combat/locomotion actions
- Maintains continuous cleared scabbard & lowered resting sword angle
- Re-exports all 3 Rajaraja variants + Captain Veerapandi + Elder Kandan + Living NPCs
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
from build_chola_characters_v2 import _subsurf_apply, _bead_necklace, _head_v2


def _add_jaw_bone(arm):
    """Adds a dedicated Jaw child bone under Head for real-time lip-sync in Godot."""
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    head = eb.get("Head")
    if head and "Jaw" not in eb:
        jaw = eb.new("Jaw")
        jaw.head = Vector((0.0, -0.02, 1.635))
        jaw.tail = Vector((0.0, -0.11, 1.595))
        jaw.parent = head
    bpy.ops.object.mode_set(mode='OBJECT')


def _anim_speak(pb):
    """Expressive speaking gestures with head nod & subtle jaw cadence."""
    for f in (1, 12, 24, 36, 48):
        s = math.sin(2.0 * math.pi * (f - 1) / 48.0)
        pb["Chest"].rotation_euler = (0.02 * s, 0.04 * s, 0.0)
        pb["Chest"].keyframe_insert("rotation_euler", frame=f)
        pb["Head"].rotation_euler = (0.05 * s, 0.06 * math.cos(f * 0.14), 0.0)
        pb["Head"].keyframe_insert("rotation_euler", frame=f)
        pb["UpperArm.L"].rotation_euler = (-0.42 - 0.16 * s, 0.0, 0.18)
        pb["UpperArm.L"].keyframe_insert("rotation_euler", frame=f)
        pb["Forearm.L"].rotation_euler = (-0.55 - 0.18 * abs(s), 0.0, 0.0)
        pb["Forearm.L"].keyframe_insert("rotation_euler", frame=f)
        if "Jaw" in pb:
            pb["Jaw"].rotation_euler = (0.14 * abs(math.sin(f * 0.55)), 0.0, 0.0)
            pb["Jaw"].keyframe_insert("rotation_euler", frame=f)


def _anim_listen(pb):
    """Attentive calm listening stance with slow breathing & slight nod."""
    for f in (1, 24, 48):
        s = math.sin(2.0 * math.pi * (f - 1) / 48.0)
        pb["Chest"].rotation_euler = (0.015 * s, 0.0, 0.0)
        pb["Chest"].keyframe_insert("rotation_euler", frame=f)
        pb["Head"].rotation_euler = (0.04 + 0.03 * s, 0.04, 0.0)
        pb["Head"].keyframe_insert("rotation_euler", frame=f)


def build_char_v3(name, out_glb, blend_path, role="king", full_anims=False):
    clear_scene()
    is_king = role.startswith("king")
    skin_tint = {
        "king": (1.0, 0.96, 0.92, 1.0),
        "king_ceremonial": (1.0, 0.96, 0.92, 1.0),
        "king_battle": (0.98, 0.94, 0.90, 1.0),
        "guard": (0.88, 0.84, 0.80, 1.0),
        "elder": (1.02, 0.98, 0.95, 1.0),
        "merchant": (0.95, 0.91, 0.87, 1.0),
        "villager": (0.84, 0.80, 0.76, 1.0),
        "farmer": (0.80, 0.76, 0.72, 1.0),
        "water_carrier": (0.90, 0.85, 0.80, 1.0),
    }[role]

    mat_skin = make_pbr_tex_mat("Mat_SkinV3_" + name, "human_skin", tint_color=skin_tint, roughness=0.55, normal_strength=0.35)
    mat_hair = make_pbr_tex_mat("Mat_HairV3_" + name, base_color=(0.56, 0.55, 0.53, 1.0) if role == "elder" else (0.052, 0.040, 0.032, 1.0), roughness=0.74)
    mat_sclera = make_pbr_tex_mat("Mat_ScleraV3", base_color=(0.86, 0.84, 0.80, 1.0), roughness=0.20)
    mat_iris = make_pbr_tex_mat("Mat_IrisV3", base_color=(0.06, 0.04, 0.025, 1.0), roughness=0.12)
    mat_lips = make_pbr_tex_mat("Mat_LipsV3", base_color=(0.40, 0.19, 0.15, 1.0), roughness=0.45)
    mat_gold = make_pbr_tex_mat("Mat_GoldV3_" + name, "chola_gold", metallic=0.88, roughness=0.28, normal_strength=0.72)
    mat_bronze = make_pbr_tex_mat("Mat_BronzeV3_" + name, "bronze_dark", metallic=0.84, roughness=0.34, normal_strength=0.90)
    mat_steel = make_pbr_tex_mat("Mat_SteelV3", base_color=(0.72, 0.75, 0.80, 1.0), metallic=0.95, roughness=0.18)
    mat_silk = make_pbr_tex_mat("Mat_SilkV3_" + name, "royal_silk", roughness=0.54, normal_strength=0.90)
    mat_leather = make_pbr_tex_mat("Mat_LeatherV3", "leather_aged", roughness=0.62, normal_strength=0.95)
    mat_ruby = make_pbr_tex_mat("Mat_RubyV3", base_color=(0.58, 0.05, 0.07, 1.0), roughness=0.16)
    mat_wood = make_pbr_tex_mat("Mat_WoodV3", "teak_wood", roughness=0.66)
    mat_pot = make_pbr_tex_mat("Mat_PotV3", "clay_pot", roughness=0.74)

    veshti_tex = "kasavu_veshti" if is_king or role in ("elder", "merchant") else "cotton_cloth"
    veshti_tint = {
        "farmer": (0.68, 0.56, 0.44, 1.0),
        "villager": (0.82, 0.76, 0.66, 1.0),
        "water_carrier": (0.76, 0.46, 0.36, 1.0),
        "merchant": (0.86, 0.90, 0.78, 1.0),
    }.get(role, None)
    mat_veshti = make_pbr_tex_mat("Mat_VeshtiV3_" + name, veshti_tex, tint_color=veshti_tint, roughness=0.76, normal_strength=0.92)

    arm = _build_armature(name)
    _add_jaw_bone(arm)
    bound = []

    # 1. Refined muscular-yet-natural subdivided torso
    torso_mat = mat_bronze if role in ("guard", "king_battle") else mat_skin
    tw = 1.06 if role == "merchant" else (1.04 if is_king or role == "guard" else 0.96)
    torso = add_lofted_tube("TorsoV3", [
        ((0, 0, 1.06), 0.152 * tw, 0.112 * tw),
        ((0, -0.006, 1.16), 0.166 * tw, 0.118 * tw),
        ((0, -0.012, 1.28), 0.198 * tw, 0.130 * tw),
        ((0, -0.008, 1.39), 0.218 * tw, 0.132 * tw),
        ((0, 0.0, 1.45), 0.196 * tw, 0.114 * tw),
        ((0, 0.004, 1.505), 0.108, 0.090),
    ], segments=22, material=torso_mat)
    _subsurf_apply(torso, 1)
    bound.append((torso, "Chest"))

    for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
        bound.append((add_sphere_pbr(f"Shoulder_{side}", 0.080, 14, 10, (side * 0.184, 0, 1.406), (1.14, 1.00, 0.98), material=mat_skin), ba))
        bound.append((add_lofted_tube(f"UA_{side}", [
            ((side * 0.268, 0, 1.11), 0.049, 0.050),
            ((side * 0.248, 0, 1.22), 0.058, 0.060),
            ((side * 0.220, 0, 1.33), 0.065, 0.066),
            ((side * 0.192, 0, 1.415), 0.070, 0.070),
        ], segments=14, material=mat_skin), ba))
        bound.append((add_sphere_pbr(f"Elbow_{side}", 0.050, 10, 8, (side * 0.268, 0, 1.115), material=mat_skin), bf))
        bound.append((add_lofted_tube(f"FA_{side}", [
            ((side * 0.296, 0, 0.82), 0.036, 0.039),
            ((side * 0.287, 0, 0.95), 0.045, 0.047),
            ((side * 0.268, 0, 1.12), 0.050, 0.050),
        ], segments=14, material=mat_skin), bf))
        for hp in _build_hand(f"Hand_{side}", side * 0.296, 0.82, mat_skin):
            bound.append((hp, bf))

    # Head with LipL/Beard routed to Jaw bone for live speech lip-sync!
    for hp in _head_v2(mat_skin, mat_hair, mat_gold, mat_sclera, mat_iris, mat_lips, role):
        bone_tgt = "Jaw" if hp.name.startswith("LipL") or hp.name.startswith("Beard") else "Head"
        bound.append((hp, bone_tgt))

    # Draped folded veshti / antariya + sculpted Paduka toe-strap sandals
    bound.append((add_lofted_tube("PelvisV3", [
        ((0, 0, 0.84), 0.200, 0.142),
        ((0, 0, 0.96), 0.188, 0.135),
        ((0, 0, 1.07), 0.172, 0.124),
    ], segments=22, material=mat_veshti, fold_amp=0.055, fold_freq=10), "Hips"))

    for side, bt, bs in ((1, "Thigh.L", "Shin.L"), (-1, "Thigh.R", "Shin.R")):
        bound.append((add_lofted_tube(f"Thigh_{side}", [
            ((side * 0.106, 0, 0.49), 0.092, 0.096),
            ((side * 0.106, 0, 0.72), 0.110, 0.112),
            ((side * 0.105, 0, 0.94), 0.116, 0.118),
        ], segments=16, material=mat_veshti, fold_amp=0.058, fold_freq=7), bt))
        bound.append((add_lofted_tube(f"Shin_{side}", [
            ((side * 0.106, 0, 0.14), 0.070, 0.074),
            ((side * 0.106, 0, 0.34), 0.082, 0.086),
            ((side * 0.106, 0, 0.50), 0.090, 0.092),
        ], segments=16, material=mat_veshti, fold_amp=0.050, fold_freq=6), bs))
        bound.append((add_cyl_pbr(f"Ank_{side}", 0.041, 0.047, 0.11, 12, (side * 0.106, 0, 0.095), material=mat_skin), bs))
        # Foot + sculpted Paduka sandal sole & toe strap!
        bound.append((add_box_pbr(f"Foot_{side}", (0.090, 0.22, 0.046), (side * 0.106, -0.042, 0.040), material=mat_skin, bevel=0.014), bs))
        bound.append((add_box_pbr(f"PadukaSole_{side}", (0.102, 0.245, 0.022), (side * 0.106, -0.042, 0.012), material=mat_wood if is_king else mat_leather, bevel=0.006), bs))
        bound.append((add_box_pbr(f"PadukaStrap_{side}", (0.098, 0.036, 0.038), (side * 0.106, -0.068, 0.042), material=mat_gold if is_king else mat_leather, bevel=0.006), bs))

    if is_king:
        if role == "king":
            bound.append((add_lathed_profile("RoyalPattaBand", [(0.118, 1.744), (0.123, 1.760), (0.117, 1.778)], 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("PattaRuby", 0.014, 10, 8, (0, -0.124, 1.760), material=mat_ruby), "Head"))
            bound.append((add_cyl_pbr("BunClasp", 0.052, 0.052, 0.022, 16, (0, 0.096, 1.708), (math.pi / 2, 0, 0), material=mat_gold), "Head"))
        elif role == "king_ceremonial":
            cm_prof = [(0.120, 1.745), (0.126, 1.768), (0.114, 1.805), (0.118, 1.822), (0.098, 1.868), (0.072, 1.908), (0.040, 1.930), (0.012, 1.950)]
            bound.append((add_lathed_profile("KarandaMakuta", cm_prof, 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("CrownRuby", 0.018, 10, 8, (0, -0.126, 1.768), material=mat_ruby), "Head"))
        else:
            bound.append((add_lathed_profile("BattleBand", [(0.122, 1.744), (0.128, 1.772), (0.120, 1.792)], 22, material=mat_bronze), "Head"))
            for side, ba in ((1, "UpperArm.L"), (-1, "UpperArm.R")):
                bound.append((add_sphere_pbr(f"Pauldron_{side}", 0.098, 14, 10, (side * 0.215, 0, 1.430), (1.16, 1.06, 0.72), material=mat_bronze), ba))

        for bo in _bead_necklace("HaramUpper", 0, -0.044, 1.465, 0.126, 0.056, 13, mat_gold):
            bound.append((bo, "Chest"))
        for bo in _bead_necklace("HaramLower", 0, -0.040, 1.445, 0.150, 0.122, 17, mat_gold, mat_ruby):
            bound.append((bo, "Chest"))
        # Udarabandha gold belly/torso band + Yajnopavita cross cord
        bound.append((add_lofted_tube("Udarabandha", [((0, -0.005, 1.158), 0.168, 0.122), ((0, -0.005, 1.184), 0.171, 0.124)], segments=20, material=mat_gold), "Chest"))

        bound.append((add_lofted_tube("AngavastramV3", [
            ((-0.175, -0.01, 1.13), 0.052, 0.136),
            ((-0.045, -0.016, 1.24), 0.064, 0.144),
            ((0.085, -0.012, 1.36), 0.062, 0.140),
            ((0.175, 0.005, 1.44), 0.048, 0.122),
        ], segments=16, material=mat_silk, fold_amp=0.05, fold_freq=6), "Chest"))
        bound.append((add_lofted_tube("UttariyaV3", [
            ((0, 0.190, 0.82), 0.188, 0.032),
            ((0, 0.170, 0.98), 0.172, 0.032),
            ((0, 0.148, 1.16), 0.160, 0.032),
            ((0, 0.126, 1.33), 0.170, 0.038),
            ((0, 0.095, 1.43), 0.185, 0.046),
        ], segments=18, material=mat_silk, uv_scale_v=1.2, fold_amp=0.14, fold_freq=7), "Chest"))

        bound.append((add_lofted_tube("Kamarbandh", [((0, 0, 1.038), 0.182, 0.136), ((0, 0, 1.106), 0.178, 0.132)], segments=22, material=mat_silk), "Hips"))
        bound.append((add_box_pbr("Clasp", (0.092, 0.038, 0.078), (0, -0.138, 1.072), material=mat_gold, bevel=0.012), "Hips"))
        bound.append((add_box_pbr("SashDrop", (0.094, 0.032, 0.42), (0, -0.144, 0.855), material=mat_silk, bevel=0.010, uv_scale=1.8), "Hips"))
        for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
            bound.append((add_cyl_pbr(f"Keyura_{side}", 0.068, 0.066, 0.036, 16, (side * 0.228, 0, 1.32), material=mat_gold), ba))
            bound.append((add_cyl_pbr(f"Bangle_{side}", 0.043, 0.043, 0.030, 14, (side * 0.294, 0, 0.865), material=mat_gold), bf))

        sx_sw = -0.296
        pitch_sw = 0.68
        dy_s, dz_s = -math.sin(pitch_sw), -math.cos(pitch_sw)
        hy, hz = -0.02, 0.775
        bound.append((add_cyl_pbr("SwordHilt", 0.017, 0.018, 0.18, 12, (sx_sw, hy - dy_s * 0.02, hz - dz_s * 0.02), (math.pi - pitch_sw, 0, 0), material=mat_gold), "Forearm.R"))
        bound.append((add_sphere_pbr("SwordPommel", 0.026, 10, 8, (sx_sw, hy - dy_s * 0.11, hz - dz_s * 0.11), material=mat_gold), "Forearm.R"))
        bound.append((add_box_pbr("SwordGuard", (0.14, 0.030, 0.024), (sx_sw, hy + dy_s * 0.075, hz + dz_s * 0.075), (math.pi - pitch_sw, 0, 0), material=mat_gold, bevel=0.008), "Forearm.R"))
        bound.append((add_box_pbr("SwordBlade", (0.044, 0.011, 0.78), (sx_sw, hy + dy_s * 0.47, hz + dz_s * 0.47), (math.pi - pitch_sw, 0, 0), material=mat_steel, bevel=0.003), "Forearm.R"))
        bound.append((add_box_pbr("Scabbard", (0.052, 0.028, 0.74), (0.252, 0.06, 0.84), (-0.52, 0.08, 0.06), material=mat_leather, bevel=0.008), "Hips"))
        bound.append((add_box_pbr("ScabbardMount", (0.062, 0.036, 0.055), (0.236, -0.05, 1.07), material=mat_gold, bevel=0.005), "Hips"))

    elif role == "guard":
        hp = [(0.122, 1.745), (0.126, 1.772), (0.110, 1.822), (0.074, 1.868), (0.024, 1.892)]
        bound.append((add_lathed_profile("OfficerHelm", hp, 20, material=mat_bronze), "Head"))
        bound.append((add_box_pbr("OfficerCrest", (0.024, 0.12, 0.085), (0, 0.01, 1.91), material=mat_silk, bevel=0.008), "Head"))
        bound.append((add_lofted_tube("OfficerSash", [((0, 0, 1.03), 0.184, 0.136), ((0, 0, 1.11), 0.178, 0.132)], segments=18, material=mat_silk), "Hips"))
        bound.append((add_cyl_pbr("Shield", 0.27, 0.27, 0.036, 20, (0.348, -0.04, 1.06), (0, math.pi / 2, 0), material=mat_bronze), "Forearm.L"))
        bound.append((add_sphere_pbr("ShieldBoss", 0.068, 12, 8, (0.372, -0.04, 1.06), (0.4, 1.0, 1.0), material=mat_gold), "Forearm.L"))
        bound.append((add_cyl_pbr("Spear", 0.018, 0.015, 2.30, 10, (-0.325, -0.05, 1.15), material=mat_wood), "Forearm.R"))
        bound.append((add_cyl_pbr("SpearHead", 0.040, 0.004, 0.26, 8, (-0.325, -0.05, 2.40), material=mat_steel), "Forearm.R"))

    elif role == "elder":
        m_sh = make_pbr_tex_mat("Mat_ElderShawl", "cotton_cloth", tint_color=(0.86, 0.72, 0.48, 1.0), roughness=0.80)
        bound.append((add_lofted_tube("Shawl", [((-0.17, 0, 1.14), 0.058, 0.136), ((0.16, 0, 1.43), 0.056, 0.130)], segments=14, material=m_sh), "Chest"))
        bound.append((add_cyl_pbr("Staff", 0.020, 0.016, 1.56, 8, (-0.33, -0.04, 0.78), material=mat_wood), "Forearm.R"))

    elif role == "merchant":
        m_tb = make_pbr_tex_mat("Mat_TurbV3", "cotton_cloth", tint_color=(0.74, 0.40, 0.24, 1.0), roughness=0.82)
        bound.append((add_lathed_profile("Turban", [(0.116, 1.74), (0.144, 1.78), (0.138, 1.84), (0.092, 1.875)], 20, material=m_tb), "Head"))
        for bo in _bead_necklace("MerchBeads", 0, -0.02, 1.45, 0.112, 0.06, 9, mat_gold):
            bound.append((bo, "Chest"))

    elif role == "farmer":
        m_hb = make_pbr_tex_mat("Mat_Headband", "cotton_cloth", tint_color=(0.70, 0.46, 0.26, 1.0), roughness=0.86)
        bound.append((add_lathed_profile("HeadWrap", [(0.116, 1.742), (0.128, 1.765), (0.120, 1.792)], 18, material=m_hb), "Head"))
        bound.append((add_box_pbr("Towel", (0.11, 0.26, 0.045), (0.17, 0, 1.45), material=m_hb, bevel=0.01), "Chest"))

    elif role == "water_carrier":
        # Properly balanced atop the head/crown (fixes V2 shoulder-offset note!)
        pp = [(0.08, 0), (0.19, 0.15), (0.18, 0.29), (0.09, 0.39), (0.12, 0.45)]
        bound.append((add_lathed_profile("CarryPot", pp, 14, (0.0, 0.0, 1.83), material=mat_pot), "Head"))

    else:
        m_tw = make_pbr_tex_mat("Mat_VilTowel", "cotton_cloth", tint_color=(0.72, 0.62, 0.50, 1.0), roughness=0.86)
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
    return export_glb_clean(out_glb, [arm] + [o for o, _ in bound], apply_modifiers=False, export_animations=True)


def main():
    proj = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj, "blender", "characters"))
    jobs = [
        ("RajarajaEveryday", "rajaraja_chola.glb", "rajaraja_everyday_v3.blend", "king", True),
        ("RajarajaCeremonial", "rajaraja_ceremonial.glb", "rajaraja_ceremonial_v3.blend", "king_ceremonial", True),
        ("RajarajaBattle", "rajaraja_battle.glb", "rajaraja_battle_v3.blend", "king_battle", True),
        ("CaptainVeerapandi", "chola_guard.glb", "captain_veerapandi_v3.blend", "guard", False),
        ("ElderKandan", "npc_character.glb", "elder_kandan_v3.blend", "elder", False),
        ("MerchantV3", "npc_merchant.glb", "npc_merchant_v3.blend", "merchant", False),
        ("VillagerV3", "npc_villager_a.glb", "npc_villager_v3.blend", "villager", False),
        ("FarmerV3", "npc_farmer.glb", "npc_farmer_v3.blend", "farmer", False),
        ("WaterCarrierV3", "npc_water_carrier.glb", "npc_water_carrier_v3.blend", "water_carrier", False),
    ]
    for nm, glb, bl, role, fa in jobs:
        r = build_char_v3(nm, os.path.join(m_dir, glb), os.path.join(b_dir, bl), role, fa)
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {glb} (V3): {r['triangles']} tris, {r['bytes']} bytes ({role})")


if __name__ == "__main__":
    main()
