"""Blender 5.3.1 headless automation script for PONNIYIN PERARASAN (பொன்னியின் பேரரசன்).
Generates a historically informed Chola-era Thanjavur village scene, saves .blend files,
exports validated .glb assets to godot/assets/models/, and logs stats to asset_manifest.json.
"""
import json
import math
import os
import sys
import time

# Reuse shared cross-version bpy helpers from sibling OPEN_WORLD_GAME pipeline
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SHARED_BPY = os.path.join(REPO_ROOT, "OPEN_WORLD_GAME", "blender", "scripts")
if SHARED_BPY not in sys.path:
    sys.path.insert(0, SHARED_BPY)

import bpy
import bmesh
from mathutils import Euler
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


def _slash_keys(pb):
    """Crisp overhead-diagonal royal sword slash action for combat."""
    frames = [
        (1,  0.0,  0.0,  0.0,  0.0,  0.0),
        (5, -0.18, 0.35, -1.65, -0.45, -0.35),  # Windup
        (9,  0.22, -0.45, -0.25, 0.55, 0.25),   # Fast strike through
        (14, 0.08, -0.15,  0.15, 0.25, 0.10),   # Follow-through
        (18, 0.0,  0.0,  0.0,  0.0,  0.0),      # Recover
    ]
    for f, chest_x, chest_z, uar_x, uar_z, far_x in frames:
        for nm, rot in (
            ("Chest", (chest_x, chest_z, 0.0)),
            ("UpperArm.R", (uar_x, 0.0, uar_z)),
            ("Forearm.R", (far_x, 0.0, 0.0)),
            ("UpperArm.L", (0.15, 0.0, -0.25)),
        ):
            b = pb.get(nm)
            if b:
                b.rotation_mode = "XYZ"
                b.rotation_euler = Euler(rot, "XYZ")
                b.keyframe_insert(data_path="rotation_euler", frame=f)


def build_rajaraja_player(out_glb, blend_path):
    """Rajaraja Chola I (Arulmozhi Varman) with Chola crown, silk angavastram, veshti,
    layered gold jewelry, ceremonial sword & Idle/Walk/Run/Jump/Slash actions."""
    clear_scene()
    mat_skin = make_pbr_material("Mat_RajaSkin", base_color=(0.56, 0.36, 0.23, 1.0), roughness=0.52)
    mat_gold = make_pbr_material("Mat_RajaGold", base_color=(0.95, 0.74, 0.22, 1.0), metallic=0.92, roughness=0.20)
    mat_crimson = make_pbr_material("Mat_RajaCrimson", base_color=(0.64, 0.08, 0.11, 1.0), roughness=0.62)
    mat_ivory = make_pbr_material("Mat_RajaIvory", base_color=(0.94, 0.90, 0.80, 1.0), roughness=0.68)
    mat_hair = make_pbr_material("Mat_RajaHair", base_color=(0.07, 0.05, 0.04, 1.0), roughness=0.72)
    mat_steel = make_pbr_material("Mat_RajaSteel", base_color=(0.84, 0.87, 0.91, 1.0), metallic=0.96, roughness=0.14)
    mat_ruby = make_pbr_material("Mat_RajaRuby", base_color=(0.88, 0.08, 0.14, 1.0), roughness=0.12)

    arm_data = bpy.data.armatures.new("Rajaraja_Armature")
    arm_obj = bpy.data.objects.new("Rajaraja_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    b_hips = _create_bone(eb, "Hips", (0, 0, 0.96), (0, 0, 1.12))
    b_chest = _create_bone(eb, "Chest", (0, 0, 1.12), (0, 0, 1.50), b_hips, True)
    _create_bone(eb, "Head", (0, 0, 1.50), (0, 0, 1.84), b_chest, True)
    b_ual = _create_bone(eb, "UpperArm.L", (0.26, 0, 1.46), (0.31, 0, 1.15), b_chest)
    _create_bone(eb, "Forearm.L", (0.31, 0, 1.15), (0.33, 0, 0.86), b_ual, True)
    b_uar = _create_bone(eb, "UpperArm.R", (-0.26, 0, 1.46), (-0.31, 0, 1.15), b_chest)
    _create_bone(eb, "Forearm.R", (-0.31, 0, 1.15), (-0.33, 0, 0.86), b_uar, True)
    b_thl = _create_bone(eb, "Thigh.L", (0.12, 0, 0.96), (0.12, 0, 0.50), b_hips)
    _create_bone(eb, "Shin.L", (0.12, 0, 0.50), (0.12, 0, 0.08), b_thl, True)
    b_thr = _create_bone(eb, "Thigh.R", (-0.12, 0, 0.96), (-0.12, 0, 0.50), b_hips)
    _create_bone(eb, "Shin.R", (-0.12, 0, 0.50), (-0.12, 0, 0.08), b_thr, True)
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = [
        (add_box("Torso", (0.43, 0.25, 0.42), (0, 0, 1.29), material=mat_skin, bevel=0.06), "Chest"),
        (add_box("Angavastram", (0.46, 0.28, 0.14), (0, -0.01, 1.32), (0, 0.48, 0), material=mat_crimson, bevel=0.025), "Chest"),
        (add_box("AngavastramGold", (0.47, 0.29, 0.03), (0, -0.01, 1.38), (0, 0.48, 0), material=mat_gold), "Chest"),
        (add_box("RoyalCape", (0.44, 0.06, 0.62), (0, 0.16, 1.18), (0.12, 0, 0), material=mat_crimson, bevel=0.02), "Chest"),
        (add_cylinder("Haram1", 0.13, 0.11, 0.045, 16, (0, -0.03, 1.47), (0.28, 0, 0), material=mat_gold), "Chest"),
        (add_cylinder("Haram2", 0.17, 0.15, 0.038, 16, (0, -0.07, 1.39), (0.38, 0, 0), material=mat_gold), "Chest"),
        (add_uv_sphere("ChestGem", 0.032, 10, 8, (0, -0.14, 1.36), material=mat_ruby), "Chest"),
        (add_box("PelvisVeshti", (0.38, 0.26, 0.20), (0, 0, 0.97), material=mat_ivory, bevel=0.045), "Hips"),
        (add_box("Kamarbandh", (0.40, 0.28, 0.08), (0, 0, 1.07), material=mat_crimson, bevel=0.02), "Hips"),
        (add_box("BeltBuckle", (0.12, 0.06, 0.10), (0, -0.14, 1.07), material=mat_gold, bevel=0.015), "Hips"),
        (add_box("SashDrop", (0.11, 0.06, 0.42), (0, -0.15, 0.84), material=mat_crimson, bevel=0.015), "Hips"),
        (add_cylinder("Neck", 0.082, 0.092, 0.09, 12, (0, 0, 1.52), material=mat_skin), "Head"),
        (add_uv_sphere("HeadMesh", 0.138, 16, 12, (0, 0, 1.67), (0.92, 1.02, 1.08), material=mat_skin), "Head"),
        (add_uv_sphere("HairBack", 0.145, 14, 10, (0, 0.045, 1.67), (0.94, 0.95, 0.85), material=mat_hair), "Head"),
        (add_cylinder("CrownBand", 0.152, 0.146, 0.085, 18, (0, 0, 1.76), material=mat_gold), "Head"),
        (add_uv_sphere("CrownGem", 0.028, 10, 8, (0, -0.152, 1.77), material=mat_ruby), "Head"),
        (add_cylinder("CrownTier1", 0.138, 0.108, 0.13, 16, (0, 0, 1.85), material=mat_gold), "Head"),
        (add_cylinder("CrownTier2", 0.102, 0.068, 0.11, 14, (0, 0, 1.96), material=mat_gold), "Head"),
        (add_cylinder("CrownTier3", 0.062, 0.028, 0.09, 12, (0, 0, 2.05), material=mat_gold), "Head"),
        (add_uv_sphere("CrownFinial", 0.030, 10, 8, (0, 0, 2.11), material=mat_gold), "Head"),
        (add_cylinder("UA_L", 0.072, 0.060, 0.33, 10, (0.28, 0, 1.30), (0, 0.12, 0), material=mat_skin), "UpperArm.L"),
        (add_cylinder("FA_L", 0.058, 0.048, 0.30, 10, (0.31, 0, 1.00), (0, 0.06, 0), material=mat_skin), "Forearm.L"),
        (add_cylinder("UA_R", 0.072, 0.060, 0.33, 10, (-0.28, 0, 1.30), (0, -0.12, 0), material=mat_skin), "UpperArm.R"),
        (add_cylinder("FA_R", 0.058, 0.048, 0.30, 10, (-0.31, 0, 1.00), (0, -0.06, 0), material=mat_skin), "Forearm.R"),
        # Royal Chola sword (Udayaval)
        (add_cylinder("SwordHilt", 0.024, 0.024, 0.18, 10, (-0.34, -0.06, 0.84), (1.15, 0, 0), material=mat_gold), "Forearm.R"),
        (add_box("SwordGuard", (0.15, 0.04, 0.04), (-0.34, -0.15, 0.80), (1.15, 0, 0), material=mat_gold), "Forearm.R"),
        (add_box("SwordBlade", (0.048, 0.016, 0.82), (-0.34, -0.52, 0.65), (1.15, 0, 0), material=mat_steel), "Forearm.R"),
        (add_cylinder("Thigh_L", 0.112, 0.098, 0.46, 12, (0.12, 0, 0.73), material=mat_ivory), "Thigh.L"),
        (add_cylinder("Shin_L", 0.095, 0.088, 0.42, 12, (0.12, 0, 0.30), material=mat_ivory), "Shin.L"),
        (add_cylinder("Zari_L", 0.092, 0.092, 0.06, 12, (0.12, 0, 0.13), material=mat_gold), "Shin.L"),
        (add_box("Sandal_L", (0.12, 0.25, 0.06), (0.12, -0.04, 0.03), material=mat_gold, bevel=0.015), "Shin.L"),
        (add_cylinder("Thigh_R", 0.112, 0.098, 0.46, 12, (-0.12, 0, 0.73), material=mat_ivory), "Thigh.R"),
        (add_cylinder("Shin_R", 0.095, 0.088, 0.42, 12, (-0.12, 0, 0.30), material=mat_ivory), "Shin.R"),
        (add_cylinder("Zari_R", 0.092, 0.092, 0.06, 12, (-0.12, 0, 0.13), material=mat_gold), "Shin.R"),
        (add_box("Sandal_R", (0.12, 0.25, 0.06), (-0.12, -0.04, 0.03), material=mat_gold, bevel=0.015), "Shin.R"),
    ]
    objs = [p[0] for p in parts]
    apply_transforms(objs)
    for obj, bn in parts:
        _bind_part_to_bone(obj, arm_obj, bn)

    _make_action(arm_obj, "Idle", 40, _idle_keys)
    _make_action(arm_obj, "Walk", 29, lambda pb: _stride_keys(pb, 29, 0.48, 0.50, 0.42, 0.03, 0.05))
    _make_action(arm_obj, "Run", 21, lambda pb: _stride_keys(pb, 21, 0.80, 0.88, 0.68, 0.07, 0.14))
    _make_action(arm_obj, "Jump", 20, _jump_keys)
    _make_action(arm_obj, "Slash", 18, _slash_keys)
    arm_obj.animation_data.action = bpy.data.actions.get("Idle")

    ensure_dir(os.path.dirname(blend_path))
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    return export_glb(out_glb, [arm_obj] + objs, apply_modifiers=False, export_animations=True)


def build_chola_house_thinnai(out_glb, blend_dir):
    """Authentic reconstructed Chola-era house ([B]): raised thinnai veranda, carved wood pillars,
    lime-plastered walls, pitched terracotta tile roof, dark teak doorway."""
    clear_scene()
    mat_wall = make_pbr_material("Mat_LimePlaster", base_color=(0.86, 0.78, 0.65, 1.0), roughness=0.86)
    mat_base = make_pbr_material("Mat_RedEarthPlinth", base_color=(0.54, 0.34, 0.24, 1.0), roughness=0.90)
    mat_roof = make_pbr_material("Mat_Terracotta", base_color=(0.58, 0.23, 0.14, 1.0), roughness=0.76)
    mat_wood = make_pbr_material("Mat_TeakWood", base_color=(0.28, 0.16, 0.09, 1.0), roughness=0.66)

    parts = [
        add_box("Plinth", (8.8, 7.6, 0.65), (0, 0, 0.325), material=mat_base, bevel=0.04),
        add_box("ThinnaiDeck", (8.8, 2.2, 0.55), (0, -4.9, 0.275), material=mat_base, bevel=0.04),
        add_box("Walls", (8.2, 6.8, 3.3), (0, 0, 2.3), material=mat_wall, bevel=0.03),
        add_box("Door", (1.3, 0.16, 2.2), (0, -3.45, 1.75), material=mat_wood),
    ]
    # Raised seating ledges on the Thinnai veranda
    parts.append(add_box("ThinnaiL", (2.8, 1.5, 0.45), (-2.6, -4.5, 0.78), material=mat_wall))
    parts.append(add_box("ThinnaiR", (2.8, 1.5, 0.45), (2.6, -4.5, 0.78), material=mat_wall))
    for px in (-3.9, -1.35, 1.35, 3.9):
        parts.append(add_cylinder(f"Pillar_{px}", 0.13, 0.11, 2.8, 10, (px, -5.65, 1.95), material=mat_wood))
    # Pitched terracotta gable roof
    mesh = bpy.data.meshes.new("Roof_Mesh")
    roof = bpy.data.objects.new("Roof", mesh)
    bpy.context.collection.objects.link(roof)
    bm = bmesh.new()
    rx, ry, z0, z1 = 4.9, 4.3, 3.85, 6.2
    v0 = bm.verts.new((-rx, -ry, z0)); v1 = bm.verts.new((rx, -ry, z0))
    v2 = bm.verts.new((rx, ry, z0)); v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0, z1)); v5 = bm.verts.new((rx, 0, z1))
    bm.faces.new((v0, v1, v5, v4)); bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4)); bm.faces.new((v1, v2, v5)); bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh); bm.free()
    assign_box_uvs(roof, 0.4); roof.data.materials.append(mat_roof)
    parts.append(roof)
    parts.append(add_box("VerandaSlope", (9.2, 2.8, 0.20), (0, -4.8, 3.25), (0.24, 0, 0), material=mat_roof))

    apply_transforms(parts)
    merged = join_objects(parts, "CholaHouseThinnai")
    ensure_dir(blend_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "chola_house_thinnai.blend"))
    return export_glb(out_glb, [merged])


def build_inscription_stele(out_glb, blend_dir):
    """Carved granite Kalvettu inscription stele (Mission 001 [A] historical anchor)."""
    clear_scene()
    mat_granite = make_pbr_material("Mat_SteleGranite", base_color=(0.44, 0.41, 0.37, 1.0), roughness=0.84)
    mat_chisel = make_pbr_material("Mat_ChiselBand", base_color=(0.68, 0.56, 0.32, 1.0), roughness=0.62)
    parts = [
        add_box("SteleBase", (2.1, 1.2, 0.45), (0, 0, 0.225), material=mat_granite, bevel=0.05),
        add_box("SteleBody", (1.45, 0.42, 2.35), (0, 0, 1.62), material=mat_granite, bevel=0.06),
        add_box("StelePlaque", (1.18, 0.46, 1.55), (0, 0, 1.68), material=mat_chisel, bevel=0.02),
        add_uv_sphere("SteleCrown", 0.55, 12, 8, (0, 0, 2.86), (1.35, 0.42, 0.65), material=mat_granite),
    ]
    apply_transforms(parts)
    merged = join_objects(parts, "InscriptionStele")
    ensure_dir(blend_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "chola_inscription_stele.blend"))
    return export_glb(out_glb, [merged])


def build_training_post(out_glb, blend_dir):
    """Wooden martial sparring post wrapped in rope/straw for basic sword combat practice."""
    clear_scene()
    mat_wood = make_pbr_material("Mat_PostWood", base_color=(0.34, 0.20, 0.11, 1.0), roughness=0.78)
    mat_rope = make_pbr_material("Mat_StrawRope", base_color=(0.72, 0.58, 0.32, 1.0), roughness=0.92)
    parts = [
        add_box("Base", (1.1, 1.1, 0.18), (0, 0, 0.09), material=mat_wood, bevel=0.03),
        add_cylinder("Pole", 0.16, 0.14, 1.85, 10, (0, 0, 1.0), material=mat_wood),
        add_cylinder("Wrap1", 0.20, 0.20, 0.52, 12, (0, 0, 1.25), material=mat_rope),
        add_box("CrossArm", (0.95, 0.14, 0.14), (0, 0, 1.38), material=mat_wood, bevel=0.02),
    ]
    apply_transforms(parts)
    merged = join_objects(parts, "TrainingPost")
    ensure_dir(blend_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "training_post.blend"))
    return export_glb(out_glb, [merged])


def build_oil_lamp(out_glb, blend_dir):
    """Traditional South Indian bronze standing Kuthuvilakku lamp."""
    clear_scene()
    mat_bronze = make_pbr_material("Mat_LampBronze", base_color=(0.76, 0.56, 0.22, 1.0), metallic=0.88, roughness=0.28)
    mat_flame = make_pbr_material("Mat_Flame", base_color=(1.0, 0.85, 0.42, 1.0), emission_color=(1.0, 0.72, 0.22, 1.0), emission_strength=6.5)
    parts = [
        add_cylinder("Foot", 0.34, 0.12, 0.22, 12, (0, 0, 0.11), material=mat_bronze),
        add_cylinder("Stem", 0.07, 0.055, 1.35, 10, (0, 0, 0.86), material=mat_bronze),
        add_cylinder("Bowl", 0.12, 0.30, 0.18, 14, (0, 0, 1.56), material=mat_bronze),
        add_uv_sphere("Flame", 0.09, 8, 6, (0, 0, 1.72), (0.8, 0.8, 1.6), material=mat_flame),
    ]
    apply_transforms(parts)
    merged = join_objects(parts, "OilLampVilakku")
    ensure_dir(blend_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "oil_lamp_vilakku.blend"))
    return export_glb(out_glb, [merged])


def save_master_scene(env_dir):
    """Assemble and save a full lighting/camera master .blend scene proving headless scene construction."""
    clear_scene()
    scene = bpy.context.scene
    mat_ground = make_pbr_material("Mat_DeltaSoil", base_color=(0.36, 0.39, 0.22, 1.0), roughness=0.92)
    add_box("DeltaGround", (120, 120, 0.5), (0, 0, -0.25), material=mat_ground)
    # Sun light + Camera
    bpy.ops.object.light_add(type="SUN", location=(20, -25, 35), rotation=(0.8, 0.2, 0.6))
    bpy.context.active_object.data.energy = 3.2
    bpy.ops.object.camera_add(location=(16, -24, 12), rotation=(1.1, 0, 0.55))
    scene.camera = bpy.context.active_object
    out_blend = os.path.join(env_dir, "thanjavur_village_scene.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return out_blend


def main():
    t0 = time.time()
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    models_dir = os.path.join(proj_root, "godot", "assets", "models")
    b_char = os.path.join(proj_root, "blender", "characters")
    b_env = os.path.join(proj_root, "blender", "environments")
    manifest_path = os.path.join(proj_root, "blender", "models", "asset_manifest.json")
    for d in (models_dir, b_char, b_env, os.path.dirname(manifest_path)):
        ensure_dir(d)

    print(f"[PP] Blender version: {bpy.app.version_string}")
    results = {}
    results["rajaraja_chola"] = build_rajaraja_player(os.path.join(models_dir, "rajaraja_chola.glb"), os.path.join(b_char, "rajaraja_chola.blend"))
    results["chola_house_thinnai"] = build_chola_house_thinnai(os.path.join(models_dir, "chola_house_thinnai.glb"), b_env)
    results["chola_inscription_stele"] = build_inscription_stele(os.path.join(models_dir, "chola_inscription_stele.glb"), b_env)
    results["training_post"] = build_training_post(os.path.join(models_dir, "training_post.glb"), b_env)
    results["oil_lamp_vilakku"] = build_oil_lamp(os.path.join(models_dir, "oil_lamp_vilakku.glb"), b_env)
    master = save_master_scene(b_env)

    manifest = {
        "blender_version": bpy.app.version_string,
        "master_scene": master,
        "elapsed_seconds": round(time.time() - t0, 2),
        "assets": results,
        "all_valid": all(v.get("valid") for v in results.values()),
    }
    write_manifest(manifest_path, manifest)
    for k, v in results.items():
        print(f"  [{'OK' if v.get('valid') else 'FAIL'}] {k}: {v['triangles']} tris, {v['bytes']} bytes")
    print(f"[PP] Master scene saved: {master} | all_valid={manifest['all_valid']} | {manifest['elapsed_seconds']}s")
    if not manifest["all_valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
