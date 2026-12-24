"""Graphics V2 Character Builder (Blender 5.3.1).

Historically grounded Rajaraja Chola I (inspired by Brihadisvara Temple mural portrait!)
- Everyday Royal (default): Kesabandha royal hair bun + delicate antique-gold beaded patta circlet (NO giant pointed cone!)
- Ceremonial: Moderate rounded Karanda-Makuta crown (inspired by Chola bronzes)
- Battle-Ready: Dark bronze shoulder pauldrons & chest harness
Plus 6 distinct living-world NPCs: Captain Veerapandi, Elder Kandan, Merchant, Villager, Farmer, Water Carrier.
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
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


def _subsurf_apply(obj, levels=1):
    """Smooth organic contours cleanly before binding."""
    mod = obj.modifiers.new("Sub", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Sub")


def _bead_necklace(prefix, cx, cy, z_top, radius, drop, count, mat_gold, mat_gem=None):
    """Individual sculpted gold beads arranged in a natural parabolic curve (NOT flat rings!)."""
    objs = []
    for i in range(count):
        t = (i / float(count - 1)) * 2.0 - 1.0  # -1..1
        ang = t * 1.48
        x = cx + math.sin(ang) * radius
        y = cy - math.cos(ang) * radius * 0.92
        z = z_top - (1.0 - t * t) * drop
        b_rad = 0.015 if i != count // 2 else 0.022
        mat = mat_gem if (mat_gem is not None and i == count // 2) else mat_gold
        objs.append(add_sphere_pbr(f"{prefix}_{i}", b_rad, 8, 6, (x, y, z), material=mat))
    return objs


def _head_v2(mat_skin, mat_hair, mat_gold, mat_sclera, mat_iris, mat_lips, role):
    parts = []
    # Smooth subdivided anatomical head with natural continuous neck -> jaw contour (no hourglass pinch!)
    head = add_lofted_tube("HeadSculpt", [
        ((0, 0.008, 1.445), 0.088, 0.080),
        ((0, 0.006, 1.500), 0.072, 0.070),
        ((0, 0.002, 1.548), 0.070, 0.068),
        ((0, -0.010, 1.584), 0.078, 0.088),
        ((0, -0.008, 1.622), 0.094, 0.106),
        ((0, 0.0, 1.664), 0.106, 0.116),
        ((0, 0.0, 1.708), 0.110, 0.120),
        ((0, 0.006, 1.756), 0.112, 0.122),
        ((0, 0.012, 1.802), 0.094, 0.102),
        ((0, 0.014, 1.826), 0.048, 0.054),
    ], segments=20, material=mat_skin)
    _subsurf_apply(head, 1)
    parts.append(head)

    # Refined facial sculpting (fuller warm almond eyes, softer eyelids, refined mustache/beard!)
    parts.append(add_box_pbr("NoseBridge", (0.025, 0.032, 0.052), (0, -0.116, 1.670), (0.20, 0, 0), material=mat_skin, bevel=0.009))
    parts.append(add_sphere_pbr("NoseTip", 0.016, 10, 8, (0, -0.126, 1.646), (1.05, 0.88, 0.78), material=mat_skin))
    for sx in (-0.036, 0.036):
        parts.append(add_sphere_pbr(f"EyeW_{sx}", 0.0155, 10, 8, (sx, -0.106, 1.686), (1.18, 0.48, 0.56), material=mat_sclera))
        parts.append(add_sphere_pbr(f"EyeI_{sx}", 0.0092, 10, 8, (sx, -0.112, 1.686), (1.0, 0.36, 0.90), material=mat_iris))
        parts.append(add_box_pbr(f"LidU_{sx}", (0.033, 0.016, 0.0062), (sx, -0.111, 1.694), material=mat_skin, bevel=0.0025))
        parts.append(add_box_pbr(f"LidL_{sx}", (0.031, 0.014, 0.0046), (sx, -0.110, 1.678), material=mat_skin, bevel=0.0020))
        parts.append(add_box_pbr(f"Brow_{sx}", (0.036, 0.016, 0.0085), (sx, -0.115, 1.705), (0, 0, -0.09 if sx > 0 else 0.09), material=mat_hair, bevel=0.003))
    parts.append(add_box_pbr("LipU", (0.042, 0.016, 0.009), (0, -0.115, 1.616), material=mat_lips, bevel=0.004))
    parts.append(add_box_pbr("LipL", (0.038, 0.016, 0.011), (0, -0.113, 1.605), material=mat_lips, bevel=0.004))

    if role in ("king", "king_ceremonial", "king_battle", "guard", "merchant", "elder"):
        for sx in (-0.022, 0.022):
            parts.append(add_box_pbr(f"Must_{sx}", (0.030, 0.014, 0.0085), (sx, -0.118, 1.627), (0, 0, 0.14 if sx < 0 else -0.14), material=mat_hair, bevel=0.004))
    if role in ("king", "king_ceremonial", "king_battle", "elder"):
        # Trim sculpted chin beard hugging the jaw closely (no bulky dark shelf!)
        parts.append(add_lofted_tube("Beard", [
            ((0, -0.022, 1.568), 0.056, 0.068),
            ((0, -0.018, 1.592), 0.080, 0.080),
            ((0, -0.012, 1.610), 0.088, 0.068),
        ], segments=16, material=mat_hair))

    # Ears + traditional subtle gold Kundala drop earrings
    for sx in (-0.108, 0.108):
        parts.append(add_sphere_pbr(f"Ear_{sx}", 0.022, 8, 6, (sx, 0.008, 1.672), (0.45, 0.72, 1.15), material=mat_skin))
        if role in ("king", "king_ceremonial", "king_battle", "merchant"):
            parts.append(add_cyl_pbr(f"Kundala_{sx}", 0.013, 0.013, 0.008, 10, (sx * 1.03, 0.008, 1.635), (0, math.pi / 2, 0), material=mat_gold))

    # Natural dark hair cap
    parts.append(add_sphere_pbr("HairBase", 0.119, 18, 12, (0, 0.020, 1.728), (0.98, 1.05, 0.92), material=mat_hair))
    if role in ("king", "king_ceremonial", "king_battle", "elder", "villager", "water_carrier"):
        # Authentic Kesabandha hair bun (Brihadisvara mural portrait!)
        parts.append(add_sphere_pbr("KesabandhaBun", 0.062, 14, 10, (0, 0.128, 1.705), (0.96, 0.84, 0.95), material=mat_hair))
    if role in ("king", "king_ceremonial", "king_battle", "elder", "guard"):
        m_til = make_pbr_tex_mat("Mat_TilakV2", base_color=(0.62, 0.10, 0.09, 1.0), roughness=0.68)
        parts.append(add_box_pbr("Tilak", (0.009, 0.011, 0.032), (0, -0.119, 1.722), material=m_til, bevel=0.003))
    return parts


def build_char_v2(name, out_glb, blend_path, role="king", full_anims=False):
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

    mat_skin = make_pbr_tex_mat("Mat_SkinV2_" + name, "human_skin", tint_color=skin_tint, roughness=0.58, normal_strength=0.4)
    mat_hair = make_pbr_tex_mat("Mat_HairV2_" + name, base_color=(0.56, 0.55, 0.53, 1.0) if role == "elder" else (0.055, 0.042, 0.034, 1.0), roughness=0.76)
    mat_sclera = make_pbr_tex_mat("Mat_ScleraV2", base_color=(0.86, 0.84, 0.80, 1.0), roughness=0.22)
    mat_iris = make_pbr_tex_mat("Mat_IrisV2", base_color=(0.06, 0.04, 0.025, 1.0), roughness=0.14)
    mat_lips = make_pbr_tex_mat("Mat_LipsV2", base_color=(0.40, 0.19, 0.15, 1.0), roughness=0.48)
    mat_gold = make_pbr_tex_mat("Mat_GoldV2_" + name, "chola_gold", metallic=0.88, roughness=0.30, normal_strength=0.7)
    mat_bronze = make_pbr_tex_mat("Mat_BronzeV2_" + name, "bronze_dark", metallic=0.84, roughness=0.36, normal_strength=0.9)
    mat_steel = make_pbr_tex_mat("Mat_SteelV2", base_color=(0.70, 0.73, 0.78, 1.0), metallic=0.94, roughness=0.20)
    mat_silk = make_pbr_tex_mat("Mat_SilkV2_" + name, "royal_silk", roughness=0.56, normal_strength=0.85)
    mat_leather = make_pbr_tex_mat("Mat_LeatherV2", "leather_aged", roughness=0.64, normal_strength=0.9)
    mat_ruby = make_pbr_tex_mat("Mat_RubyV2", base_color=(0.58, 0.05, 0.07, 1.0), roughness=0.18)
    mat_wood = make_pbr_tex_mat("Mat_WoodV2", "teak_wood", roughness=0.66)
    mat_pot = make_pbr_tex_mat("Mat_PotV2", "clay_pot", roughness=0.74)

    veshti_tex = "kasavu_veshti" if is_king or role in ("elder", "merchant") else "cotton_cloth"
    veshti_tint = {
        "farmer": (0.68, 0.56, 0.44, 1.0),
        "villager": (0.82, 0.76, 0.66, 1.0),
        "water_carrier": (0.76, 0.46, 0.36, 1.0),
        "merchant": (0.86, 0.90, 0.78, 1.0),
    }.get(role, None)
    mat_veshti = make_pbr_tex_mat("Mat_VeshtiV2_" + name, veshti_tex, tint_color=veshti_tint, roughness=0.78, normal_strength=0.9)

    arm = _build_armature(name)
    bound = []

    # 1. Subdivided smooth anatomical torso
    torso_mat = mat_bronze if role in ("guard", "king_battle") else mat_skin
    tw = 1.05 if role == "merchant" else (1.03 if is_king or role == "guard" else 0.96)
    torso = add_lofted_tube("TorsoV2", [
        ((0, 0, 1.06), 0.150 * tw, 0.110 * tw),
        ((0, -0.004, 1.15), 0.162 * tw, 0.116 * tw),
        ((0, -0.008, 1.26), 0.192 * tw, 0.125 * tw),
        ((0, -0.006, 1.38), 0.214 * tw, 0.128 * tw),
        ((0, 0.0, 1.45), 0.194 * tw, 0.112 * tw),
        ((0, 0.004, 1.50), 0.106, 0.088),
    ], segments=20, material=torso_mat)
    _subsurf_apply(torso, 1)
    bound.append((torso, "Chest"))

    for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
        bound.append((add_sphere_pbr(f"Shoulder_{side}", 0.078, 14, 10, (side * 0.184, 0, 1.406), (1.12, 0.98, 0.96), material=mat_skin), ba))
        bound.append((add_lofted_tube(f"UA_{side}", [
            ((side * 0.268, 0, 1.11), 0.048, 0.049),
            ((side * 0.248, 0, 1.22), 0.056, 0.058),
            ((side * 0.220, 0, 1.33), 0.063, 0.064),
            ((side * 0.192, 0, 1.415), 0.068, 0.068),
        ], segments=14, material=mat_skin), ba))
        bound.append((add_sphere_pbr(f"Elbow_{side}", 0.049, 10, 8, (side * 0.268, 0, 1.115), material=mat_skin), bf))
        bound.append((add_lofted_tube(f"FA_{side}", [
            ((side * 0.296, 0, 0.82), 0.036, 0.039),
            ((side * 0.287, 0, 0.95), 0.044, 0.046),
            ((side * 0.268, 0, 1.12), 0.049, 0.049),
        ], segments=14, material=mat_skin), bf))
        for hp in _build_hand(f"Hand_{side}", side * 0.296, 0.82, mat_skin):
            bound.append((hp, bf))

    for hp in _head_v2(mat_skin, mat_hair, mat_gold, mat_sclera, mat_iris, mat_lips, role):
        bound.append((hp, "Head"))

    # Draped folded veshti / antariya
    bound.append((add_lofted_tube("PelvisV2", [
        ((0, 0, 0.84), 0.200, 0.142),
        ((0, 0, 0.96), 0.188, 0.135),
        ((0, 0, 1.07), 0.170, 0.122),
    ], segments=20, material=mat_veshti, fold_amp=0.05, fold_freq=10), "Hips"))

    for side, bt, bs in ((1, "Thigh.L", "Shin.L"), (-1, "Thigh.R", "Shin.R")):
        bound.append((add_lofted_tube(f"Thigh_{side}", [
            ((side * 0.106, 0, 0.49), 0.092, 0.096),
            ((side * 0.106, 0, 0.72), 0.110, 0.112),
            ((side * 0.105, 0, 0.94), 0.116, 0.118),
        ], segments=14, material=mat_veshti, fold_amp=0.055, fold_freq=7), bt))
        bound.append((add_lofted_tube(f"Shin_{side}", [
            ((side * 0.106, 0, 0.14), 0.070, 0.074),
            ((side * 0.106, 0, 0.34), 0.082, 0.086),
            ((side * 0.106, 0, 0.50), 0.090, 0.092),
        ], segments=14, material=mat_veshti, fold_amp=0.048, fold_freq=6), bs))
        bound.append((add_cyl_pbr(f"Ank_{side}", 0.041, 0.047, 0.11, 10, (side * 0.106, 0, 0.095), material=mat_skin), bs))
        bound.append((add_box_pbr(f"Foot_{side}", (0.090, 0.22, 0.046), (side * 0.106, -0.042, 0.036), material=mat_skin, bevel=0.014), bs))
        bound.append((add_box_pbr(f"Sole_{side}", (0.100, 0.24, 0.018), (side * 0.106, -0.042, 0.010), material=mat_leather, bevel=0.005), bs))

    if is_king:
        # Headgear by researched variant!
        if role == "king":
            # Everyday Royal (Brihadisvara mural inspired!): kesabandha hair bun + delicate jeweled antique-gold patta band!
            bound.append((add_lathed_profile("RoyalPattaBand", [(0.118, 1.744), (0.123, 1.760), (0.117, 1.778)], 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("PattaRuby", 0.014, 10, 8, (0, -0.124, 1.760), material=mat_ruby), "Head"))
            # Small gold hair-ring clasp around the kesabandha bun
            bound.append((add_cyl_pbr("BunClasp", 0.052, 0.052, 0.022, 16, (0, 0.096, 1.708), (math.pi / 2, 0, 0), material=mat_gold), "Head"))
        elif role == "king_ceremonial":
            # Moderate rounded Chola bronze Karanda-Makuta (NOT a giant tall wizard cone!)
            cm_prof = [(0.120, 1.745), (0.126, 1.768), (0.114, 1.805), (0.118, 1.822), (0.098, 1.868), (0.072, 1.908), (0.040, 1.930), (0.012, 1.950)]
            bound.append((add_lathed_profile("KarandaMakuta", cm_prof, 24, material=mat_gold), "Head"))
            bound.append((add_sphere_pbr("CrownRuby", 0.018, 10, 8, (0, -0.126, 1.768), material=mat_ruby), "Head"))
        else:
            # Battle-ready: bronze patta brow-guard + sculpted shoulder pauldrons
            bound.append((add_lathed_profile("BattleBand", [(0.122, 1.744), (0.128, 1.772), (0.120, 1.792)], 22, material=mat_bronze), "Head"))
            for side, ba in ((1, "UpperArm.L"), (-1, "UpperArm.R")):
                bound.append((add_sphere_pbr(f"Pauldron_{side}", 0.096, 14, 10, (side * 0.215, 0, 1.430), (1.15, 1.05, 0.72), material=mat_bronze), ba))

        # Individual sculpted Haram bead necklaces + sacred thread (Yajnopavita)
        for bo in _bead_necklace("HaramUpper", 0, -0.02, 1.465, 0.112, 0.055, 13, mat_gold):
            bound.append((bo, "Chest"))
        for bo in _bead_necklace("HaramLower", 0, -0.02, 1.445, 0.140, 0.118, 17, mat_gold, mat_ruby):
            bound.append((bo, "Chest"))

        # Curved woven deep-maroon Angavastram & pleated Uttariya back drape
        bound.append((add_lofted_tube("AngavastramV2", [
            ((-0.175, -0.01, 1.13), 0.052, 0.135),
            ((-0.045, -0.015, 1.24), 0.064, 0.142),
            ((0.085, -0.012, 1.36), 0.062, 0.140),
            ((0.175, 0.005, 1.44), 0.048, 0.122),
        ], segments=16, material=mat_silk, fold_amp=0.05, fold_freq=6), "Chest"))
        bound.append((add_lofted_tube("UttariyaV2", [
            ((0, 0.190, 0.82), 0.188, 0.032),
            ((0, 0.170, 0.98), 0.172, 0.032),
            ((0, 0.148, 1.16), 0.160, 0.032),
            ((0, 0.126, 1.33), 0.170, 0.038),
            ((0, 0.095, 1.43), 0.185, 0.046),
        ], segments=18, material=mat_silk, uv_scale_v=1.2, fold_amp=0.14, fold_freq=7), "Chest"))

        # Kamarbandh belt + carved clasp + keyura/vanki armlets + bangles
        bound.append((add_lofted_tube("Kamarbandh", [((0, 0, 1.038), 0.180, 0.134), ((0, 0, 1.106), 0.176, 0.130)], segments=20, material=mat_silk), "Hips"))
        bound.append((add_box_pbr("Clasp", (0.090, 0.038, 0.076), (0, -0.136, 1.072), material=mat_gold, bevel=0.012), "Hips"))
        bound.append((add_box_pbr("SashDrop", (0.092, 0.032, 0.42), (0, -0.142, 0.855), material=mat_silk, bevel=0.010, uv_scale=1.8), "Hips"))
        for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
            bound.append((add_cyl_pbr(f"Keyura_{side}", 0.066, 0.064, 0.036, 16, (side * 0.228, 0, 1.32), material=mat_gold), ba))
            bound.append((add_cyl_pbr(f"Bangle_{side}", 0.043, 0.043, 0.030, 14, (side * 0.294, 0, 0.865), material=mat_gold), bf))

        # Properly connected Udayaval sword (lower heroic resting angle) & continuous hip scabbard OUTSIDE veshti!
        sx_sw = -0.296
        pitch_sw = 0.68
        dy_s, dz_s = -math.sin(pitch_sw), -math.cos(pitch_sw)
        hy, hz = -0.02, 0.775
        bound.append((add_cyl_pbr("SwordHilt", 0.017, 0.018, 0.18, 12, (sx_sw, hy - dy_s * 0.02, hz - dz_s * 0.02), (math.pi - pitch_sw, 0, 0), material=mat_gold), "Forearm.R"))
        bound.append((add_sphere_pbr("SwordPommel", 0.026, 10, 8, (sx_sw, hy - dy_s * 0.11, hz - dz_s * 0.11), material=mat_gold), "Forearm.R"))
        bound.append((add_box_pbr("SwordGuard", (0.14, 0.030, 0.024), (sx_sw, hy + dy_s * 0.075, hz + dz_s * 0.075), (math.pi - pitch_sw, 0, 0), material=mat_gold, bevel=0.008), "Forearm.R"))
        bound.append((add_box_pbr("SwordBlade", (0.042, 0.011, 0.78), (sx_sw, hy + dy_s * 0.47, hz + dz_s * 0.47), (math.pi - pitch_sw, 0, 0), material=mat_steel, bevel=0.003), "Forearm.R"))
        bound.append((add_box_pbr("Scabbard", (0.052, 0.028, 0.74), (0.252, 0.06, 0.84), (-0.52, 0.08, 0.06), material=mat_leather, bevel=0.008), "Hips"))
        bound.append((add_box_pbr("ScabbardMount", (0.062, 0.036, 0.055), (0.236, -0.05, 1.07), (0, 0, 0), material=mat_gold, bevel=0.005), "Hips"))

    elif role == "guard":
        # Captain Veerapandi — distinct officer look (modest rounded dark bronze helm, NOT tall cone!)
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
        m_tb = make_pbr_tex_mat("Mat_TurbV2", "cotton_cloth", tint_color=(0.74, 0.40, 0.24, 1.0), roughness=0.82)
        bound.append((add_lathed_profile("Turban", [(0.116, 1.74), (0.144, 1.78), (0.138, 1.84), (0.092, 1.875)], 20, material=m_tb), "Head"))
        for bo in _bead_necklace("MerchBeads", 0, -0.02, 1.45, 0.112, 0.06, 9, mat_gold):
            bound.append((bo, "Chest"))

    elif role == "farmer":
        m_hb = make_pbr_tex_mat("Mat_Headband", "cotton_cloth", tint_color=(0.70, 0.46, 0.26, 1.0), roughness=0.86)
        bound.append((add_lathed_profile("HeadWrap", [(0.116, 1.742), (0.128, 1.765), (0.120, 1.792)], 18, material=m_hb), "Head"))
        bound.append((add_box_pbr("Towel", (0.11, 0.26, 0.045), (0.17, 0, 1.45), material=m_hb, bevel=0.01), "Chest"))

    elif role == "water_carrier":
        pp = [(0.10, 0), (0.20, 0.16), (0.19, 0.32), (0.09, 0.42), (0.12, 0.48)]
        bound.append((add_lathed_profile("CarryPot", pp, 14, (-0.28, -0.02, 1.42), material=mat_pot), "Chest"))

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
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj_root, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj_root, "blender", "characters"))

    jobs = [
        ("RajarajaEveryday", "rajaraja_chola.glb", "rajaraja_everyday_v2.blend", "king", True),
        ("RajarajaCeremonial", "rajaraja_ceremonial.glb", "rajaraja_ceremonial_v2.blend", "king_ceremonial", True),
        ("RajarajaBattle", "rajaraja_battle.glb", "rajaraja_battle_v2.blend", "king_battle", True),
        ("CaptainVeerapandi", "chola_guard.glb", "captain_veerapandi_v2.blend", "guard", False),
        ("ElderKandan", "npc_character.glb", "elder_kandan_v2.blend", "elder", False),
        ("MerchantV2", "npc_merchant.glb", "npc_merchant_v2.blend", "merchant", False),
        ("VillagerV2", "npc_villager_a.glb", "npc_villager_v2.blend", "villager", False),
        ("FarmerV2", "npc_farmer.glb", "npc_farmer_v2.blend", "farmer", False),
        ("WaterCarrierV2", "npc_water_carrier.glb", "npc_water_carrier_v2.blend", "water_carrier", False),
    ]
    for nm, glb, bl, role, fa in jobs:
        r = build_char_v2(nm, os.path.join(m_dir, glb), os.path.join(b_dir, bl), role, fa)
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {glb}: {r['triangles']} tris, {r['bytes']} bytes ({role})")


if __name__ == "__main__":
    main()
