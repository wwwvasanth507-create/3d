"""Generate rigged humanoid player & NPC characters with Idle, Walk, Run, and Jump actions."""
import math
import os
import bpy
from mathutils import Euler
from common_utils import (
    clear_scene,
    make_pbr_material,
    add_box,
    add_cylinder,
    add_uv_sphere,
    apply_transforms,
    export_glb,
    ensure_dir,
)


def _create_bone(edit_bones, name, head, tail, parent=None, connect=False):
    b = edit_bones.new(name)
    b.head = head
    b.tail = tail
    if parent is not None:
        b.parent = parent
        b.use_connect = connect
    return b


def _bind_part_to_bone(mesh_obj, arm_obj, bone_name):
    """Attach a rigid/semi-rigid mesh segment cleanly to one armature bone with weight 1.0."""
    vg = mesh_obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh_obj.data.vertices))), 1.0, "REPLACE")
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mesh_obj.parent = arm_obj


def _key_rot(pose_bones, bone_name, frame, rx=0.0, ry=0.0, rz=0.0):
    pb = pose_bones.get(bone_name)
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((rx, ry, rz), "XYZ")
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _key_loc(pose_bones, bone_name, frame, x=0.0, y=0.0, z=0.0):
    pb = pose_bones.get(bone_name)
    if pb is None:
        return
    pb.location = (x, y, z)
    pb.keyframe_insert(data_path="location", frame=frame)


def _make_action(arm_obj, name, frame_end, key_fn):
    action = bpy.data.actions.new(name=name)
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    # Reset pose
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    key_fn(arm_obj.pose.bones)
    action.use_fake_user = True
    # Push onto NLA strip so glTF exports all actions reliably
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, action)
    strip.action_frame_start = 1
    strip.action_frame_end = frame_end
    return action


def _idle_keys(pb):
    for f, breath, sway in ((1, 0.0, 0.0), (20, 0.035, 0.025), (40, 0.0, 0.0)):
        _key_loc(pb, "Hips", f, 0.0, 0.0, 0.015 * math.sin(f / 40.0 * 2 * math.pi))
        _key_rot(pb, "Chest", f, breath, 0.0, 0.0)
        _key_rot(pb, "Head", f, -breath * 0.6, sway, 0.0)
        _key_rot(pb, "UpperArm.L", f, 0.05, 0.0, -0.06 - sway * 0.3)
        _key_rot(pb, "UpperArm.R", f, 0.05, 0.0, 0.06 + sway * 0.3)


def _stride_keys(pb, frames, leg_amp, knee_amp, arm_amp, bounce, lean):
    q = frames // 4
    pts = [
        (1, 0.0, 0.0),
        (1 + q, 1.0, 0.5),
        (1 + 2 * q, 0.0, 1.0),
        (1 + 3 * q, -1.0, 0.5),
        (frames, 0.0, 0.0),
    ]
    for f, phase, bob_phase in pts:
        # Blender bone forward/back swing around local X
        _key_loc(pb, "Hips", f, 0.0, 0.0, bounce * (1.0 - abs(phase)))
        _key_rot(pb, "Chest", f, lean, -0.08 * phase, 0.0)
        _key_rot(pb, "Head", f, -lean * 0.5, 0.05 * phase, 0.0)
        _key_rot(pb, "Thigh.L", f, leg_amp * phase, 0.0, 0.0)
        _key_rot(pb, "Thigh.R", f, -leg_amp * phase, 0.0, 0.0)
        _key_rot(pb, "Shin.L", f, -knee_amp * max(0.0, -phase), 0.0, 0.0)
        _key_rot(pb, "Shin.R", f, -knee_amp * max(0.0, phase), 0.0, 0.0)
        _key_rot(pb, "UpperArm.L", f, -arm_amp * phase, 0.0, -0.08)
        _key_rot(pb, "UpperArm.R", f, arm_amp * phase, 0.0, 0.08)
        _key_rot(pb, "Forearm.L", f, 0.25 + 0.25 * max(0.0, phase), 0.0, 0.0)
        _key_rot(pb, "Forearm.R", f, 0.25 + 0.25 * max(0.0, -phase), 0.0, 0.0)


def _jump_keys(pb):
    for f, hips_z, thigh_l, thigh_r, shin, arm in (
        (1, 0.0, 0.15, 0.15, -0.30, 0.3),
        (10, 0.14, 0.55, 0.35, -0.75, 0.9),
        (20, 0.0, 0.15, 0.15, -0.30, 0.3),
    ):
        _key_loc(pb, "Hips", f, 0.0, 0.0, hips_z)
        _key_rot(pb, "Chest", f, 0.12, 0.0, 0.0)
        _key_rot(pb, "Thigh.L", f, thigh_l, 0.0, 0.0)
        _key_rot(pb, "Thigh.R", f, thigh_r, 0.0, 0.0)
        _key_rot(pb, "Shin.L", f, shin, 0.0, 0.0)
        _key_rot(pb, "Shin.R", f, shin, 0.0, 0.0)
        _key_rot(pb, "UpperArm.L", f, arm, 0.0, -0.25)
        _key_rot(pb, "UpperArm.R", f, arm, 0.0, 0.25)


def build_character(name, jacket_color, pants_color, skin_color, hair_color, out_glb, blend_path):
    clear_scene()
    mat_jacket = make_pbr_material("Mat_Jacket", base_color=jacket_color, roughness=0.68)
    mat_pants = make_pbr_material("Mat_Pants", base_color=pants_color, roughness=0.78)
    mat_skin = make_pbr_material("Mat_Skin", base_color=skin_color, roughness=0.58)
    mat_hair = make_pbr_material("Mat_Hair", base_color=hair_color, roughness=0.72)
    mat_shoe = make_pbr_material("Mat_Shoe", base_color=(0.12, 0.12, 0.13, 1.0), roughness=0.55)
    mat_belt = make_pbr_material("Mat_Belt", base_color=(0.20, 0.13, 0.09, 1.0), roughness=0.45)

    # Create Armature (~1.78m tall, facing -Y -> Godot +Z)
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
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

    # Build sculpted body segments & bind to bones
    parts = [
        ("Pelvis", add_box("Pelvis", (0.34, 0.22, 0.16), (0, 0, 0.96), material=mat_pants, bevel=0.04), "Hips"),
        ("Belt", add_box("Belt", (0.36, 0.24, 0.05), (0, 0, 1.04), material=mat_belt, bevel=0.01), "Hips"),
        ("Torso", add_box("Torso", (0.40, 0.24, 0.42), (0, 0, 1.25), material=mat_jacket, bevel=0.06), "Chest"),
        ("Collar", add_cylinder("Collar", 0.085, 0.095, 0.08, 12, (0, 0, 1.48), material=mat_skin), "Head"),
        ("HeadMesh", add_uv_sphere("HeadMesh", 0.135, 16, 12, (0, 0, 1.63), (0.92, 1.02, 1.08), material=mat_skin), "Head"),
        ("HairCap", add_uv_sphere("HairCap", 0.142, 14, 10, (0, 0.025, 1.68), (0.95, 1.04, 0.72), material=mat_hair), "Head"),
        ("UA_L", add_cylinder("UA_L", 0.068, 0.056, 0.32, 10, (0.26, 0, 1.27), (0, 0.12, 0), material=mat_jacket), "UpperArm.L"),
        ("FA_L", add_cylinder("FA_L", 0.055, 0.046, 0.29, 10, (0.29, 0, 0.98), (0, 0.06, 0), material=mat_skin), "Forearm.L"),
        ("Hand_L", add_uv_sphere("Hand_L", 0.048, 10, 8, (0.30, 0, 0.82), (0.8, 0.9, 1.15), material=mat_skin), "Forearm.L"),
        ("UA_R", add_cylinder("UA_R", 0.068, 0.056, 0.32, 10, (-0.26, 0, 1.27), (0, -0.12, 0), material=mat_jacket), "UpperArm.R"),
        ("FA_R", add_cylinder("FA_R", 0.055, 0.046, 0.29, 10, (-0.29, 0, 0.98), (0, -0.06, 0), material=mat_skin), "Forearm.R"),
        ("Hand_R", add_uv_sphere("Hand_R", 0.048, 10, 8, (-0.30, 0, 0.82), (0.8, 0.9, 1.15), material=mat_skin), "Forearm.R"),
        ("Thigh_L", add_cylinder("Thigh_L", 0.088, 0.072, 0.45, 12, (0.11, 0, 0.72), material=mat_pants), "Thigh.L"),
        ("Shin_L", add_cylinder("Shin_L", 0.070, 0.056, 0.42, 12, (0.11, 0, 0.29), material=mat_pants), "Shin.L"),
        ("Shoe_L", add_box("Shoe_L", (0.11, 0.24, 0.09), (0.11, -0.04, 0.045), material=mat_shoe, bevel=0.025), "Shin.L"),
        ("Thigh_R", add_cylinder("Thigh_R", 0.088, 0.072, 0.45, 12, (-0.11, 0, 0.72), material=mat_pants), "Thigh.R"),
        ("Shin_R", add_cylinder("Shin_R", 0.070, 0.056, 0.42, 12, (-0.11, 0, 0.29), material=mat_pants), "Shin.R"),
        ("Shoe_R", add_box("Shoe_R", (0.11, 0.24, 0.09), (-0.11, -0.04, 0.045), material=mat_shoe, bevel=0.025), "Shin.R"),
    ]

    mesh_objs = [p[1] for p in parts]
    apply_transforms(mesh_objs)
    for _, obj, bone_name in parts:
        _bind_part_to_bone(obj, arm_obj, bone_name)

    # Create baked skeletal animation actions
    _make_action(arm_obj, "Idle", 40, _idle_keys)
    _make_action(arm_obj, "Walk", 29, lambda pb: _stride_keys(pb, 29, 0.52, 0.55, 0.48, 0.035, 0.06))
    _make_action(arm_obj, "Run", 21, lambda pb: _stride_keys(pb, 21, 0.85, 0.95, 0.78, 0.075, 0.16))
    _make_action(arm_obj, "Jump", 20, _jump_keys)
    arm_obj.animation_data.action = bpy.data.actions.get("Idle")

    ensure_dir(os.path.dirname(blend_path))
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    return export_glb(out_glb, [arm_obj] + mesh_objs, apply_modifiers=False, export_animations=True)


def generate_all_characters(models_dir, blend_dir):
    results = {}
    results["player_character"] = build_character(
        "Player",
        jacket_color=(0.14, 0.24, 0.38, 1.0),
        pants_color=(0.13, 0.14, 0.16, 1.0),
        skin_color=(0.76, 0.58, 0.45, 1.0),
        hair_color=(0.12, 0.09, 0.07, 1.0),
        out_glb=os.path.join(models_dir, "player_character.glb"),
        blend_path=os.path.join(blend_dir, "player_character.blend"),
    )
    results["npc_character"] = build_character(
        "NPC",
        jacket_color=(0.56, 0.24, 0.18, 1.0),
        pants_color=(0.24, 0.26, 0.28, 1.0),
        skin_color=(0.68, 0.50, 0.38, 1.0),
        hair_color=(0.18, 0.13, 0.09, 1.0),
        out_glb=os.path.join(models_dir, "npc_character.glb"),
        blend_path=os.path.join(blend_dir, "npc_character.blend"),
    )
    return results
