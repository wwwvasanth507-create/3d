"""Build detailed anatomical Chola characters & full smooth-blended animation library (Blender 5.3.1).

Characters:
- rajaraja_chola.glb  (Emperor Rajaraja Chola I [A] / reconstructed attire [B])
- npc_guard.glb       (Captain Veerapandi [C] - Chola bronze armor, helmet, shield, spear)
- npc_elder.glb       (Elder Kandan [C] - silver hair bun, beard, saffron angavastram, staff)
- npc_villager_a.glb  (Chola villager [B]/[C])
- npc_merchant.glb    (Chola market trader [B]/[C])

All garments documented as [B] Historically Informed Reconstructions inspired by Chola bronze sculpture.
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Euler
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


def _bone(eb, name, head, tail, parent=None, connect=False):
    b = eb.new(name)
    b.head = head
    b.tail = tail
    if parent is not None:
        b.parent = parent
        b.use_connect = connect
    return b


def _bind(obj, arm_obj, bone_name):
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    obj.parent = arm_obj


def _key(pb, bn, f, rot=None, loc=None):
    b = pb.get(bn)
    if b is None:
        return
    if rot is not None:
        b.rotation_mode = "XYZ"
        b.rotation_euler = Euler(rot, "XYZ")
        b.keyframe_insert(data_path="rotation_euler", frame=f)
    if loc is not None:
        b.location = loc
        b.keyframe_insert(data_path="location", frame=f)


def _add_action(arm_obj, name, frame_end, fn):
    act = bpy.data.actions.new(name=name)
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    fn(arm_obj.pose.bones)
    act.use_fake_user = True
    tr = arm_obj.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 1, act)
    st.action_frame_start = 1
    st.action_frame_end = frame_end
    return act


def _anim_idle(pb):
    for f, br, sw, arm in ((1, 0.0, 0.0, 0.05), (24, 0.032, 0.03, 0.09), (48, 0.0, 0.0, 0.05)):
        _key(pb, "Hips", f, loc=(0, 0, 0.012 * math.sin(f / 48.0 * 6.28)))
        _key(pb, "Chest", f, rot=(br, 0, 0))
        _key(pb, "Head", f, rot=(-br * 0.5, sw, 0))
        _key(pb, "UpperArm.L", f, rot=(arm, 0, -0.10 - sw * 0.25))
        _key(pb, "Forearm.L", f, rot=(0.24, 0, 0))
        _key(pb, "UpperArm.R", f, rot=(arm, 0, 0.10 + sw * 0.25))
        _key(pb, "Forearm.R", f, rot=(0.28, 0, 0))


def _anim_stride(pb, frames, leg, knee, arm, bob, lean):
    q = max(1, (frames - 1) // 4)
    for f, ph in ((1, 0.0), (1 + q, 1.0), (1 + 2 * q, 0.0), (1 + 3 * q, -1.0), (frames, 0.0)):
        _key(pb, "Hips", f, rot=(0, 0, 0.05 * ph), loc=(0, 0, bob * (1.0 - abs(ph))))
        _key(pb, "Chest", f, rot=(lean, -0.09 * ph, 0))
        _key(pb, "Head", f, rot=(-lean * 0.55, 0.06 * ph, 0))
        _key(pb, "Thigh.L", f, rot=(leg * ph, 0, 0))
        _key(pb, "Thigh.R", f, rot=(-leg * ph, 0, 0))
        _key(pb, "Shin.L", f, rot=(-knee * max(0.0, -ph), 0, 0))
        _key(pb, "Shin.R", f, rot=(-knee * max(0.0, ph), 0, 0))
        _key(pb, "UpperArm.L", f, rot=(-arm * ph, 0, -0.10))
        _key(pb, "UpperArm.R", f, rot=(arm * ph, 0, 0.10))
        _key(pb, "Forearm.L", f, rot=(0.28 + 0.25 * max(0.0, ph), 0, 0))
        _key(pb, "Forearm.R", f, rot=(0.30 + 0.25 * max(0.0, -ph), 0, 0))


def _anim_turn(pb, sign=1.0):
    for f, t in ((1, 0.0), (8, 1.0), (16, 0.0)):
        _key(pb, "Hips", f, rot=(0, 0.24 * sign * t, 0))
        _key(pb, "Chest", f, rot=(0.04 * t, 0.18 * sign * t, 0))
        _key(pb, "Thigh.L", f, rot=(0.22 * sign * t, 0, 0))
        _key(pb, "Thigh.R", f, rot=(-0.22 * sign * t, 0, 0))


def _anim_look_around(pb):
    for f, yaw in ((1, 0.0), (16, 0.45), (32, -0.45), (48, 0.0)):
        _key(pb, "Head", f, rot=(0.02, yaw, 0))
        _key(pb, "Chest", f, rot=(0.01, yaw * 0.25, 0))


def _anim_interact(pb):
    for f, a in ((1, 0.0), (8, 1.0), (20, 1.0), (28, 0.0)):
        _key(pb, "Chest", f, rot=(0.14 * a, 0, 0))
        _key(pb, "UpperArm.R", f, rot=(-0.72 * a, 0, 0.28 * a))
        _key(pb, "Forearm.R", f, rot=(-0.55 * a, 0, 0))
        _key(pb, "UpperArm.L", f, rot=(-0.58 * a, 0, -0.28 * a))
        _key(pb, "Forearm.L", f, rot=(-0.55 * a, 0, 0))


def _anim_sword_draw(pb):
    for f, cx, uar, far in ((1, 0.0, 0.05, 0.2), (6, -0.08, -0.85, -0.7), (13, 0.10, -1.25, 0.1), (20, 0.0, 0.08, 0.28)):
        _key(pb, "Chest", f, rot=(cx, 0.18, 0))
        _key(pb, "UpperArm.R", f, rot=(uar, 0, 0.35))
        _key(pb, "Forearm.R", f, rot=(far, 0, 0))


def _anim_slash(pb, reverse=False):
    s = -1.0 if reverse else 1.0
    for f, cx, cy, uarx, uarz, farx in (
        (1, 0.0, 0.0, 0.05, 0.10, 0.25),
        (5, -0.18, 0.42 * s, -1.75, -0.45 * s, -0.35),
        (9, 0.25, -0.55 * s, -0.22, 0.62 * s, 0.52),
        (14, 0.10, -0.18 * s, 0.18, 0.25 * s, 0.28),
        (18, 0.0, 0.0, 0.05, 0.10, 0.25),
    ):
        _key(pb, "Chest", f, rot=(cx, cy, 0))
        _key(pb, "UpperArm.R", f, rot=(uarx, 0, uarz))
        _key(pb, "Forearm.R", f, rot=(farx, 0, 0))
        _key(pb, "UpperArm.L", f, rot=(0.22, 0, -0.30))


def _anim_block(pb):
    for f, t in ((1, 0.0), (6, 1.0), (18, 1.0), (24, 0.0)):
        _key(pb, "Chest", f, rot=(0.12 * t, -0.25 * t, 0))
        _key(pb, "UpperArm.R", f, rot=(-1.15 * t, 0, -0.45 * t))
        _key(pb, "Forearm.R", f, rot=(-0.65 * t, 0, 0))
        _key(pb, "UpperArm.L", f, rot=(-0.85 * t, 0, 0.25 * t))


def _anim_parry(pb):
    for f, t in ((1, 0.0), (4, 1.0), (10, -0.35), (16, 0.0)):
        _key(pb, "Chest", f, rot=(0.08, -0.35 * t, 0))
        _key(pb, "UpperArm.R", f, rot=(-1.35 * abs(t), 0, 0.72 * t))
        _key(pb, "Forearm.R", f, rot=(-0.45, 0, 0))


def _anim_dodge(pb):
    for f, z_off, roll, th in ((1, 0.0, 0.0, 0.0), (6, -0.18, 0.32, 0.45), (14, -0.12, 0.22, 0.25), (20, 0.0, 0.0, 0.0)):
        _key(pb, "Hips", f, rot=(0.22 * abs(roll), 0, roll), loc=(0, 0, z_off))
        _key(pb, "Thigh.L", f, rot=(th, 0, 0))
        _key(pb, "Thigh.R", f, rot=(-th * 0.6, 0, 0))
        _key(pb, "Shin.L", f, rot=(-th * 1.1, 0, 0))


def _anim_hit_react(pb):
    for f, t in ((1, 0.0), (4, 1.0), (10, 0.3), (15, 0.0)):
        _key(pb, "Chest", f, rot=(-0.38 * t, 0.16 * t, 0))
        _key(pb, "Head", f, rot=(-0.28 * t, 0, 0))
        _key(pb, "UpperArm.R", f, rot=(0.45 * t, 0, 0.35 * t))


def _anim_death(pb):
    for f, hy, rx, hx in ((1, 0.0, 0.0, 0.0), (10, -0.25, 0.55, 0.35), (24, -0.82, 1.48, 0.25)):
        _key(pb, "Hips", f, rot=(rx, 0, 0), loc=(0, 0, hy))
        _key(pb, "Chest", f, rot=(hx, 0, 0))
        _key(pb, "UpperArm.L", f, rot=(0.4 * rx, 0, -0.45 * rx))
        _key(pb, "UpperArm.R", f, rot=(0.5 * rx, 0, 0.45 * rx))


def _anim_recover(pb):
    for f, hy, rx in ((1, -0.60, 1.05), (10, -0.22, 0.45), (20, 0.0, 0.0)):
        _key(pb, "Hips", f, rot=(rx, 0, 0), loc=(0, 0, hy))
        _key(pb, "Chest", f, rot=(rx * 0.3, 0, 0))


def _anim_jump(pb):
    for f, hz, thl, thr, sh, arm in ((1, 0.0, 0.15, 0.15, -0.3, 0.25), (10, 0.16, 0.58, 0.32, -0.78, 0.92), (20, 0.0, 0.12, 0.12, -0.25, 0.22)):
        _key(pb, "Hips", f, loc=(0, 0, hz))
        _key(pb, "Thigh.L", f, rot=(thl, 0, 0)); _key(pb, "Thigh.R", f, rot=(thr, 0, 0))
        _key(pb, "Shin.L", f, rot=(sh, 0, 0)); _key(pb, "Shin.R", f, rot=(sh, 0, 0))
        _key(pb, "UpperArm.L", f, rot=(arm, 0, -0.25)); _key(pb, "UpperArm.R", f, rot=(arm, 0, 0.25))


def _build_hand(prefix, side_x, z_wrist, mat_skin):
    """Articulated palm + thumb + 4 subtle fingers (continuous silhouette, no spheres)."""
    parts = []
    parts.append(add_box_pbr(f"{prefix}_Palm", (0.045, 0.072, 0.088), (side_x, -0.01, z_wrist - 0.04), material=mat_skin, bevel=0.012))
    # 4 curled fingers
    for i, oy in enumerate((-0.026, -0.008, 0.010, 0.026)):
        flen = 0.068 if i in (1, 2) else 0.056
        parts.append(add_cyl_pbr(f"{prefix}_F{i}", 0.0085, 0.0065, flen, 6, (side_x, oy - 0.01, z_wrist - 0.10), (0.18, 0, 0), material=mat_skin))
    # Opposable thumb
    parts.append(add_cyl_pbr(f"{prefix}_Thumb", 0.010, 0.0075, 0.048, 6, (side_x, -0.048, z_wrist - 0.055), (0.65, 0, 0), material=mat_skin))
    return parts


def _build_detailed_head(mat_skin, mat_hair, mat_gold, mat_sclera, mat_iris, mat_lips, with_beard=True, with_mustache=True, with_tilak=True):
    """Sculpted human head with brow ridge, eye sockets, sclera/iris/brows, nose bridge, lips, ears, beard & hair bun."""
    parts = []
    # Anatomical head loft: neck -> jaw/chin -> cheeks -> temples -> crown
    head_rings = [
        ((0, 0.005, 1.48), 0.064, 0.066),   # Neck base
        ((0, 0.002, 1.54), 0.060, 0.062),   # Mid neck
        ((0, -0.012, 1.575), 0.068, 0.082), # Chin / jaw underside
        ((0, -0.008, 1.615), 0.092, 0.106), # Jaw / mouth
        ((0, 0.0, 1.66), 0.108, 0.118),     # Cheekbones / nose mid
        ((0, 0.0, 1.705), 0.112, 0.122),    # Brow / eye level
        ((0, 0.006, 1.755), 0.114, 0.124),  # Forehead
        ((0, 0.012, 1.80), 0.096, 0.104),   # Upper skull
        ((0, 0.014, 1.825), 0.048, 0.055),  # Crown top
    ]
    parts.append(add_lofted_tube("HeadSculpt", head_rings, segments=18, material=mat_skin))
    # Nose bridge & tip
    parts.append(add_box_pbr("NoseBridge", (0.028, 0.036, 0.056), (0, -0.118, 1.668), (0.24, 0, 0), material=mat_skin, bevel=0.009))
    parts.append(add_sphere_pbr("NoseTip", 0.018, 10, 8, (0, -0.132, 1.644), (1.05, 0.9, 0.8), material=mat_skin))
    # Eyes (calm natural almond sclera + dark iris recessed into socket + upper/lower eyelids + royal brows)
    for sx in (-0.038, 0.038):
        parts.append(add_sphere_pbr(f"EyeWhite_{sx}", 0.0135, 10, 8, (sx, -0.104, 1.686), (1.18, 0.50, 0.44), material=mat_sclera))
        parts.append(add_sphere_pbr(f"EyeIris_{sx}", 0.0072, 8, 6, (sx, -0.110, 1.686), (1.0, 0.40, 0.85), material=mat_iris))
        parts.append(add_box_pbr(f"EyelidUp_{sx}", (0.030, 0.016, 0.006), (sx, -0.108, 1.693), material=mat_skin, bevel=0.002))
        parts.append(add_box_pbr(f"EyelidLo_{sx}", (0.028, 0.014, 0.005), (sx, -0.107, 1.679), material=mat_skin, bevel=0.002))
        parts.append(add_box_pbr(f"Brow_{sx}", (0.034, 0.016, 0.0085), (sx, -0.115, 1.703), (0, 0, -0.09 if sx > 0 else 0.09), material=mat_hair, bevel=0.003))
    # Upper & lower lips
    parts.append(add_box_pbr("LipUpper", (0.044, 0.018, 0.011), (0, -0.116, 1.615), material=mat_lips, bevel=0.004))
    parts.append(add_box_pbr("LipLower", (0.040, 0.018, 0.013), (0, -0.114, 1.603), material=mat_lips, bevel=0.005))
    # Mustache & sculpted jawline beard
    if with_mustache:
        for sx in (-0.024, 0.024):
            parts.append(add_box_pbr(f"Mustache_{sx}", (0.034, 0.018, 0.012), (sx, -0.121, 1.627), (0, 0, 0.18 if sx < 0 else -0.18), material=mat_hair, bevel=0.004))
    if with_beard:
        parts.append(add_lofted_tube("BeardChin", [
            ((0, -0.042, 1.565), 0.056, 0.068),
            ((0, -0.040, 1.595), 0.082, 0.080),
            ((0, -0.028, 1.620), 0.095, 0.066),
        ], segments=12, material=mat_hair))
    # Ears + traditional gold Kundala drop earrings
    for sx in (-0.112, 0.112):
        parts.append(add_sphere_pbr(f"Ear_{sx}", 0.024, 8, 6, (sx, 0.008, 1.672), (0.45, 0.72, 1.15), material=mat_skin))
        if mat_gold is not None:
            parts.append(add_cyl_pbr(f"Kundala_{sx}", 0.016, 0.016, 0.010, 10, (sx * 1.04, 0.008, 1.632), (0, math.pi / 2, 0), material=mat_gold))
    # Swept-back dark hair mass + traditional back bun (kudumi)
    parts.append(add_sphere_pbr("HairCrown", 0.122, 16, 12, (0, 0.022, 1.725), (0.98, 1.05, 0.92), material=mat_hair))
    parts.append(add_sphere_pbr("HairBun", 0.058, 12, 8, (0, 0.132, 1.685), (0.95, 0.85, 0.92), material=mat_hair))
    if with_tilak:
        mat_red = make_pbr_tex_mat("Mat_Tilak", base_color=(0.72, 0.08, 0.08, 1.0), roughness=0.55)
        parts.append(add_box_pbr("Tilak", (0.011, 0.012, 0.036), (0, -0.121, 1.724), material=mat_red, bevel=0.003))
    return parts


def _build_armature(name):
    ad = bpy.data.armatures.new(name + "_Arm")
    ao = bpy.data.objects.new(name + "_Rig", ad)
    bpy.context.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones
    b_hips = _bone(eb, "Hips", (0, 0, 0.94), (0, 0, 1.09))
    b_chest = _bone(eb, "Chest", (0, 0, 1.09), (0, 0, 1.48), b_hips, True)
    _bone(eb, "Head", (0, 0, 1.48), (0, 0, 1.84), b_chest, True)
    b_ual = _bone(eb, "UpperArm.L", (0.215, 0, 1.42), (0.275, 0, 1.12), b_chest)
    _bone(eb, "Forearm.L", (0.275, 0, 1.12), (0.305, 0, 0.82), b_ual, True)
    b_uar = _bone(eb, "UpperArm.R", (-0.215, 0, 1.42), (-0.275, 0, 1.12), b_chest)
    _bone(eb, "Forearm.R", (-0.275, 0, 1.12), (-0.305, 0, 0.82), b_uar, True)
    b_thl = _bone(eb, "Thigh.L", (0.105, 0, 0.94), (0.108, 0, 0.50), b_hips)
    _bone(eb, "Shin.L", (0.108, 0, 0.50), (0.108, 0, 0.08), b_thl, True)
    b_thr = _bone(eb, "Thigh.R", (-0.105, 0, 0.94), (-0.108, 0, 0.50), b_hips)
    _bone(eb, "Shin.R", (-0.108, 0, 0.50), (-0.108, 0, 0.08), b_thr, True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ao


def _build_humanoid(
    name,
    out_glb,
    blend_path,
    role="king",  # king | guard | elder | villager | merchant
    full_anims=False,
):
    clear_scene()
    skin_tint = {
        "king": (1.0, 0.96, 0.92, 1.0),
        "guard": (0.90, 0.85, 0.80, 1.0),
        "elder": (1.02, 0.98, 0.95, 1.0),
        "villager": (0.86, 0.82, 0.78, 1.0),
        "merchant": (0.96, 0.92, 0.88, 1.0),
    }[role]

    mat_skin = make_pbr_tex_mat("Mat_Skin_" + name, "human_skin", tint_color=skin_tint, roughness=0.52, normal_strength=0.45)
    mat_hair = make_pbr_tex_mat("Mat_Hair_" + name, base_color=(0.56, 0.55, 0.53, 1.0) if role == "elder" else (0.06, 0.045, 0.035, 1.0), roughness=0.72)
    mat_sclera = make_pbr_tex_mat("Mat_Sclera", base_color=(0.90, 0.88, 0.84, 1.0), roughness=0.18)
    mat_iris = make_pbr_tex_mat("Mat_Iris", base_color=(0.07, 0.045, 0.03, 1.0), roughness=0.10, coat_weight=0.8)
    mat_lips = make_pbr_tex_mat("Mat_Lips", base_color=(0.44, 0.21, 0.17, 1.0), roughness=0.42)
    mat_gold = make_pbr_tex_mat("Mat_Gold_" + name, "chola_gold", metallic=0.92, roughness=0.22, normal_strength=0.65)
    mat_steel = make_pbr_tex_mat("Mat_Steel", base_color=(0.76, 0.79, 0.84, 1.0), metallic=0.96, roughness=0.16)
    mat_crimson = make_pbr_tex_mat("Mat_Silk_" + name, "royal_silk", roughness=0.48, normal_strength=0.75)
    mat_veshti = make_pbr_tex_mat("Mat_Veshti_" + name, "kasavu_veshti", tint_color=(0.86, 0.90, 0.78, 1.0) if role == "merchant" else ((0.88, 0.80, 0.68, 1.0) if role == "villager" else None), roughness=0.72, normal_strength=0.8)
    mat_wood = make_pbr_tex_mat("Mat_Teak_" + name, "teak_wood", roughness=0.62, normal_strength=0.8)
    mat_ruby = make_pbr_tex_mat("Mat_Ruby", base_color=(0.78, 0.05, 0.09, 1.0), roughness=0.12, coat_weight=1.0)
    mat_leather = make_pbr_tex_mat("Mat_Leather", base_color=(0.24, 0.13, 0.07, 1.0), roughness=0.68)

    arm = _build_armature(name)
    bound = []  # (obj, bone)

    # 1. Continuous anatomical torso (waist -> ribcage -> broad pectoral chest -> trapezius)
    torso_mat = mat_gold if role == "guard" else mat_skin
    torso_w = 1.06 if role == "merchant" else (1.04 if role == "king" else 0.98)
    torso = add_lofted_tube("TorsoSculpt", [
        ((0, 0, 1.06), 0.155 * torso_w, 0.112 * torso_w),
        ((0, -0.005, 1.15), 0.165 * torso_w, 0.118 * torso_w),
        ((0, -0.008, 1.26), 0.195 * torso_w, 0.128 * torso_w),
        ((0, -0.006, 1.38), 0.218 * torso_w, 0.132 * torso_w),
        ((0, 0.0, 1.45), 0.188 * torso_w, 0.105 * torso_w),
        ((0, 0.004, 1.49), 0.088, 0.078),
    ], segments=18, material=torso_mat)
    bound.append((torso, "Chest"))

    # Seamless shoulder deltoid caps tucked naturally into torso & upper arms (zero bump/gaps!)
    for side, bn in ((1, "UpperArm.L"), (-1, "UpperArm.R")):
        bound.append((add_sphere_pbr(f"ShoulderCap_{side}", 0.072, 12, 10, (side * 0.188, 0, 1.405), (1.05, 0.96, 0.96), material=mat_skin), bn))
        ua = add_lofted_tube(f"UpperArm_{side}", [
            ((side * 0.268, 0, 1.11), 0.046, 0.048),
            ((side * 0.250, 0, 1.22), 0.055, 0.056),
            ((side * 0.224, 0, 1.33), 0.062, 0.064),
            ((side * 0.198, 0, 1.41), 0.065, 0.065),
        ], segments=12, material=mat_skin)
        fa = add_lofted_tube(f"Forearm_{side}", [
            ((side * 0.298, 0, 0.82), 0.035, 0.038),
            ((side * 0.289, 0, 0.95), 0.043, 0.045),
            ((side * 0.270, 0, 1.12), 0.048, 0.048),
        ], segments=12, material=mat_skin)
        bound.append((ua, bn))
        bn_fa = "Forearm.L" if side > 0 else "Forearm.R"
        bound.append((fa, bn_fa))
        for hp in _build_hand(f"Hand_{side}", side * 0.298, 0.82, mat_skin):
            bound.append((hp, bn_fa))

    # 2. Detailed anatomical head
    for hp in _build_detailed_head(mat_skin, mat_hair, mat_gold if role in ("king", "merchant") else None, mat_sclera, mat_iris, mat_lips, with_beard=(role in ("king", "elder")), with_mustache=(role != "villager"), with_tilak=(role in ("king", "elder", "guard"))):
        bound.append((hp, "Head"))

    # 3. Draped folded Kasavu Veshti pelvis & legs + sandals
    pelvis = add_lofted_tube("VeshtiPelvis", [
        ((0, 0, 0.84), 0.205, 0.145),
        ((0, 0, 0.96), 0.192, 0.138),
        ((0, 0, 1.07), 0.172, 0.124),
    ], segments=18, material=mat_veshti, fold_amp=0.045, fold_freq=10)
    bound.append((pelvis, "Hips"))

    for side, bt, bs in ((1, "Thigh.L", "Shin.L"), (-1, "Thigh.R", "Shin.R")):
        # Folded draped veshti trouser-like lower cloth down to shins
        thigh = add_lofted_tube(f"Thigh_{side}", [
            ((side * 0.108, 0, 0.49), 0.095, 0.098),
            ((side * 0.108, 0, 0.72), 0.112, 0.114),
            ((side * 0.106, 0, 0.94), 0.118, 0.120),
        ], segments=14, material=mat_veshti, fold_amp=0.055, fold_freq=7)
        shin = add_lofted_tube(f"Shin_{side}", [
            ((side * 0.108, 0, 0.14), 0.072, 0.076),
            ((side * 0.108, 0, 0.34), 0.084, 0.088),
            ((side * 0.108, 0, 0.50), 0.092, 0.094),
        ], segments=14, material=mat_veshti, fold_amp=0.048, fold_freq=6)
        ankle = add_cyl_pbr(f"Ankle_{side}", 0.042, 0.048, 0.11, 10, (side * 0.108, 0, 0.095), material=mat_skin)
        foot = add_box_pbr(f"Foot_{side}", (0.092, 0.22, 0.048), (side * 0.108, -0.042, 0.036), material=mat_skin, bevel=0.014)
        sole = add_box_pbr(f"SandalSole_{side}", (0.102, 0.24, 0.020), (side * 0.108, -0.042, 0.010), material=mat_gold if role == "king" else mat_leather, bevel=0.006)
        bound.extend([(thigh, bt), (shin, bs), (ankle, bs), (foot, bs), (sole, bs)])

    # 4. Role-specific historically informed garments, ornaments & weapons ([B])
    if role == "king":
        # Rich lathed multi-tier Chola Kireedam / Makuta royal crown (from bronze iconography)
        crown_prof = [
            (0.126, 1.755), (0.132, 1.775), (0.124, 1.805), (0.130, 1.825),
            (0.112, 1.860), (0.118, 1.878), (0.096, 1.925), (0.100, 1.942),
            (0.078, 1.985), (0.056, 2.025), (0.034, 2.055), (0.042, 2.080),
            (0.018, 2.115), (0.004, 2.155),
        ]
        bound.append((add_lathed_profile("CholaKireedam", crown_prof, 22, material=mat_gold), "Head"))
        bound.append((add_sphere_pbr("CrownRuby", 0.022, 10, 8, (0, -0.134, 1.788), material=mat_ruby), "Head"))
        # Diagonal woven crimson & gold silk Angavastram draped smoothly across chest
        anga = add_lofted_tube("AngavastramDrape", [
            ((-0.18, -0.01, 1.13), 0.055, 0.138),
            ((-0.05, -0.015, 1.24), 0.068, 0.145),
            ((0.08, -0.012, 1.36), 0.065, 0.142),
            ((0.18, 0.005, 1.44), 0.052, 0.125),
        ], segments=14, material=mat_crimson, fold_amp=0.04, fold_freq=5)
        bound.append((anga, "Chest"))
        # Sculpted flowing curved pleated Uttariya silk shawl (replaces flat plank cape!)
        cape = add_lofted_tube("UttariyaShawl", [
            ((0, 0.195, 0.80), 0.195, 0.036),
            ((0, 0.175, 0.96), 0.178, 0.034),
            ((0, 0.150, 1.14), 0.165, 0.034),
            ((0, 0.128, 1.32), 0.175, 0.040),
            ((0, 0.095, 1.43), 0.190, 0.048),
        ], segments=16, material=mat_crimson, uv_scale_v=1.2, fold_amp=0.14, fold_freq=7)
        bound.append((cape, "Chest"))
        # Layered golden Chola Haram necklaces + chest jewel
        for rz, rad, tilt in ((1.455, 0.118, 0.30), (1.385, 0.150, 0.40)):
            bound.append((add_lathed_profile(f"Haram_{rz}", [(rad - 0.018, 0), (rad, 0.015), (rad - 0.014, 0.030)], 22, (0, -0.035, rz), material=mat_gold), "Chest"))
        bound.append((add_sphere_pbr("ChestRuby", 0.024, 10, 8, (0, -0.145, 1.365), material=mat_ruby), "Chest"))
        # Crimson & gold Kamarbandh waist belt + center fold sash
        bound.append((add_lofted_tube("Kamarbandh", [((0, 0, 1.04), 0.184, 0.136), ((0, 0, 1.11), 0.180, 0.134)], segments=18, material=mat_crimson, uv_scale_v=1.0), "Hips"))
        bound.append((add_box_pbr("BeltClasp", (0.095, 0.042, 0.082), (0, -0.138, 1.075), material=mat_gold, bevel=0.014), "Hips"))
        bound.append((add_box_pbr("CenterSash", (0.096, 0.038, 0.44), (0, -0.146, 0.85), material=mat_crimson, bevel=0.012, uv_scale=1.8), "Hips"))
        # Vanki armlets & golden bangles
        for side, ba, bf in ((1, "UpperArm.L", "Forearm.L"), (-1, "UpperArm.R", "Forearm.R")):
            bound.append((add_cyl_pbr(f"Vanki_{side}", 0.068, 0.066, 0.038, 14, (side * 0.232, 0, 1.32), material=mat_gold), ba))
            bound.append((add_cyl_pbr(f"Bangle_{side}", 0.044, 0.044, 0.032, 12, (side * 0.302, 0, 0.865), material=mat_gold), bf))
        # Connected Udayaval Royal Chola Sword anchored cleanly inside right hand palm!
        sx_sw = -0.302
        pitch_sw = 1.26  # Points smoothly forward (-Y) and slightly down (-Z)
        # Local unit axis of blade (Blender -Y forward, -Z down)
        dir_y = -math.sin(pitch_sw)
        dir_z = -math.cos(pitch_sw)
        hy, hz = -0.02, 0.775
        bound.append((add_cyl_pbr("SwordHilt", 0.018, 0.019, 0.18, 10, (sx_sw, hy - dir_y * 0.02, hz - dir_z * 0.02), (math.pi - pitch_sw, 0, 0), material=mat_gold), "Forearm.R"))
        bound.append((add_sphere_pbr("SwordPommel", 0.028, 10, 8, (sx_sw, hy - dir_y * 0.11, hz - dir_z * 0.11), material=mat_gold), "Forearm.R"))
        bound.append((add_box_pbr("SwordGuard", (0.145, 0.032, 0.026), (sx_sw, hy + dir_y * 0.075, hz + dir_z * 0.075), (math.pi - pitch_sw, 0, 0), material=mat_gold, bevel=0.008), "Forearm.R"))
        bound.append((add_box_pbr("SwordBlade", (0.044, 0.012, 0.80), (sx_sw, hy + dir_y * 0.48, hz + dir_z * 0.48), (math.pi - pitch_sw, 0, 0), material=mat_steel, bevel=0.003), "Forearm.R"))
        # Scabbard at left hip
        bound.append((add_box_pbr("Scabbard", (0.050, 0.022, 0.72), (0.185, 0.08, 0.86), (-0.75, 0, 0.12), material=mat_leather, bevel=0.006), "Hips"))

    elif role == "guard":
        hprof = [(0.124, 1.75), (0.130, 1.78), (0.105, 1.85), (0.065, 1.91), (0.014, 1.96)]
        bound.append((add_lathed_profile("GuardHelm", hprof, 18, material=mat_gold), "Head"))
        bound.append((add_box_pbr("Plume", (0.028, 0.09, 0.14), (0, 0.02, 1.98), material=mat_crimson, bevel=0.008), "Head"))
        bound.append((add_lofted_tube("GuardSash", [((0, 0, 1.03), 0.185, 0.138), ((0, 0, 1.11), 0.180, 0.134)], segments=16, material=mat_crimson), "Hips"))
        # Round bronze shield (left arm) & spear (right hand)
        bound.append((add_cyl_pbr("Shield", 0.28, 0.28, 0.036, 18, (0.355, -0.05, 1.06), (0, math.pi / 2, 0), material=mat_gold), "Forearm.L"))
        bound.append((add_cyl_pbr("SpearShaft", 0.018, 0.016, 2.25, 10, (-0.335, -0.06, 1.15), material=mat_wood), "Forearm.R"))
        bound.append((add_cyl_pbr("SpearHead", 0.042, 0.004, 0.26, 8, (-0.335, -0.06, 2.38), material=mat_steel), "Forearm.R"))

    elif role == "elder":
        mat_saffron = make_pbr_tex_mat("Mat_Saffron", "royal_silk", tint_color=(0.95, 0.65, 0.25, 1.0), roughness=0.72)
        bound.append((add_lofted_tube("ElderShawl", [((-0.17, 0, 1.14), 0.060, 0.138), ((0.16, 0, 1.43), 0.058, 0.132)], segments=12, material=mat_saffron), "Chest"))
        bound.append((add_cyl_pbr("WalkingStaff", 0.020, 0.016, 1.55, 8, (-0.34, -0.04, 0.78), material=mat_wood), "Forearm.R"))

    elif role == "merchant":
        mat_turban = make_pbr_tex_mat("Mat_Turban", "kasavu_veshti", tint_color=(0.82, 0.36, 0.20, 1.0), roughness=0.78)
        bound.append((add_lathed_profile("Turban", [(0.118, 1.74), (0.145, 1.78), (0.140, 1.84), (0.095, 1.88)], 18, material=mat_turban), "Head"))

    else:
        mat_towel = make_pbr_tex_mat("Mat_Towel", "kasavu_veshti", tint_color=(0.76, 0.42, 0.26, 1.0), roughness=0.80)
        bound.append((add_box_pbr("ShoulderCloth", (0.12, 0.28, 0.05), (0.17, 0.0, 1.45), material=mat_towel, bevel=0.012), "Chest"))

    for obj, bn in bound:
        _bind(obj, arm, bn)

    # Full animation set for player; clean efficient set for NPCs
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

    specs = [
        ("RajarajaChola", "rajaraja_chola.glb", "rajaraja_chola_v2.blend", "king", True),
        ("NPCGuard", "chola_guard.glb", "chola_guard_v2.blend", "guard", False),
        ("NPCElder", "npc_character.glb", "npc_elder_v2.blend", "elder", False),
        ("NPCVillager", "npc_villager_a.glb", "npc_villager_a.blend", "villager", False),
        ("NPCMerchant", "npc_merchant.glb", "npc_merchant.blend", "merchant", False),
    ]
    for nm, glb, bl, role, fa in specs:
        res = _build_humanoid(nm, os.path.join(m_dir, glb), os.path.join(b_dir, bl), role, fa)
        print(f"  [{'OK' if res['valid'] else 'FAIL'}] {glb}: {res['triangles']} tris, {res['bytes']} bytes (role={role}, full_anims={fa})")


if __name__ == "__main__":
    main()
