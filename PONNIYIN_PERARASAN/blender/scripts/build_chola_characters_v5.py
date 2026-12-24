"""V5 Photorealistic-Direction Character Builder using MakeHuman/MPFB2 CC0 Humanoids (Blender 5.3.1).

Replaces V1-V4 primitive sphere/tube characters with genuine sculpted anatomical geometry:
  - MPFB2 hm08 CC0 sculpted base anatomy (~13,380 clean body quads, real eyelids, nostrils,
    collarbones, pectorals, deltoids, kneecaps, articulated 5-finger hands & toes)
  - 2048x2048 Cycles AO-baked skin maps (Diffuse+AO, Normal, Roughness)
  - MPFB2 CC0 High-poly glossy eyes, alpha-clipped Eyebrows, Eyelashes, Teeth & Hair
    (Ponytail01, Short01..03, Braid01)
  - Shrinkwrap-tailored + Solidified Chola draped Veshti (2K CC0 rough_linen), crimson/gold royal
    Angavastram & Uttariya (2K CC0 crepe_satin), brown_leather (2K CC0) scabbard, forged diamond
    Udayaval sword mounted precisely to hand_r bone, and carved Paduka wooden/gold sandals
  - Vertex weights transferred seamlessly from basemesh via DATA_TRANSFER onto all garments
  - Dedicated `Jaw` child bone parented to `head` weighted over lips/chin for real audio lip-sync
  - World-space quaternion animation solver on `game_engine` skeleton (21 anims for Rajaraja, 7 for NPCs)
  - Exports hero `LOD0` (~19k-26k tris) plus mobile/distance `LOD1` (~6k-8k tris) variants
"""
import math
import os
import sys
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from bl_ext.blender_org.mpfb.services import AssetService, HumanService, TargetService
from pbr_utils import (
    add_box_pbr,
    add_cyl_pbr,
    add_lathed_profile,
    add_lofted_tube,
    add_sphere_pbr,
    apply_and_join,
    assign_box_uvs,
    clear_scene,
    ensure_dir,
    export_glb_clean,
    make_pbr_tex_mat,
)
from build_chola_characters_v2 import _bead_necklace

ROOT = Path(r"c:\githubrepos\3d\PONNIYIN_PERARASAN")
CC0_TEX = ROOT / "godot" / "assets" / "textures" / "cc0_2k"
CHAR_TEX = ROOT / "godot" / "assets" / "textures" / "chars_v5"
MODELS_OUT = ROOT / "godot" / "assets" / "models"
BLEND_OUT = ROOT / "blender" / "characters"


def _make_cc0_mat(name: str, cc0_id: str | None = None, tint=None, roughness=0.65, metallic=0.0, normal_str=1.0, uv_scale=(2.0, 2.0), base_col=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Prefer pre-tinted 1K JPG sets in chars_v5/ for fast clean glTF 2.0 export (zero MixRGB baking!)
    char_diff = CHAR_TEX / f"{cc0_id}_diff.jpg" if cc0_id else None
    tdir = CC0_TEX / cc0_id if cc0_id else None
    if char_diff and char_diff.exists():
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        for sfx, cs, target in [("diff", "sRGB", "Base Color"), ("Rough", "Non-Color", "Roughness"), ("nor_gl", "Non-Color", "Normal")]:
            p = CHAR_TEX / f"{cc0_id}_{sfx}.jpg"
            if not p.exists():
                continue
            img = bpy.data.images.load(str(p), check_existing=True)
            img.colorspace_settings.name = cs
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = img
            nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
            if sfx == "nor_gl":
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nm.inputs["Strength"].default_value = normal_str
                nt.links.new(n.outputs["Color"], nm.inputs["Color"])
                nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            else:
                nt.links.new(n.outputs["Color"], bsdf.inputs[target])
    elif tdir and tdir.exists():
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        for sfx, cs, target in [("Diffuse", "sRGB", "Base Color"), ("Rough", "Non-Color", "Roughness"), ("nor_gl", "Non-Color", "Normal")]:
            p = tdir / f"{cc0_id}_{sfx}.jpg"
            if not p.exists():
                continue
            img = bpy.data.images.load(str(p), check_existing=False)
            img.colorspace_settings.name = cs
            if img.size[0] > 512:
                img.scale(512, int(img.size[1] * 512 / max(1, img.size[0])))
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = img
            nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
            if sfx == "nor_gl":
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nm.inputs["Strength"].default_value = normal_str
                nt.links.new(n.outputs["Color"], nm.inputs["Color"])
                nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            else:
                nt.links.new(n.outputs["Color"], bsdf.inputs[target])
    else:
        if base_col:
            bsdf.inputs["Base Color"].default_value = base_col
    return mat


def _apply_baked_skin(bm_obj, profile_name: str):
    mat = bpy.data.materials.new(f"Mat_SkinV5_{profile_name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    for suffix, cs, target in [
        ("diff", "sRGB", "Base Color"),
        ("rgh", "Non-Color", "Roughness"),
        ("nor", "Non-Color", "Normal"),
    ]:
        p = CHAR_TEX / f"{profile_name}_skin_{suffix}.jpg"
        if not p.exists():
            p = CHAR_TEX / f"{profile_name}_skin_{suffix}.png"
        if not p.exists():
            continue
        img = bpy.data.images.load(str(p), check_existing=False)
        img.colorspace_settings.name = cs
        max_d = 2048 if profile_name == "rajaraja" else 1024
        if img.size[0] > max_d:
            img.scale(max_d, int(img.size[1] * max_d / max(1, img.size[0])))
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        if suffix == "nor":
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.85
            nt.links.new(n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(n.outputs["Color"], bsdf.inputs[target])

    bm_obj.data.materials.clear()
    bm_obj.data.materials.append(mat)
    return mat


def _tune_mpfb_addon_mats(eye_obj, brow_obj, lash_obj, hair_obj, hair_key: str, brow_key: str, is_elder: bool):
    # High-poly eye: preserve brown_eye.png Alpha with BLEND so translucent cornea reveals brown iris & veins!
    for m in eye_obj.data.materials:
        if not m or not m.use_nodes:
            continue
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if bsdf and tex:
            bsdf.inputs["Roughness"].default_value = 0.05
            bsdf.inputs["Specular IOR Level"].default_value = 0.88
            for lk in list(nt.links):
                if lk.to_node == bsdf and lk.to_socket.name == "Base Color":
                    nt.links.remove(lk)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    hair_map = {
        "Ponytail01": "hair_ponytail_black.png",
        "Short01": "hair_short01_black.png",
        "Short02": "hair_short02_black.png",
        "Short03": "hair_short03_silver.png" if is_elder else "hair_short02_black.png",
        "Braid01": "hair_braid01_black.png",
    }
    brow_img_name = "brow002_black.png" if "002" in brow_key else "brow_black.png"
    for obj, img_fn, rgh, thr in [
        (brow_obj, brow_img_name, 0.68, 0.25),
        (lash_obj, "lash_black.png", 0.58, 0.28),
        (hair_obj, hair_map.get(hair_key, "hair_ponytail_black.png"), 0.56, 0.28),
    ]:
        tinted_p = CHAR_TEX / img_fn
        tinted_img = bpy.data.images.load(str(tinted_p), check_existing=True) if tinted_p.exists() else None
        for m in obj.data.materials:
            if not m or not m.use_nodes:
                continue
            if hasattr(m, "blend_method"):
                m.blend_method = "CLIP"
                m.alpha_threshold = thr
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and "diffuse" in (n.image.name if n.image else "").lower()), None)
            if tex is None:
                tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if bsdf and tex:
                if tinted_img:
                    tex.image = tinted_img
                bsdf.inputs["Roughness"].default_value = rgh
                bsdf.inputs["Specular IOR Level"].default_value = 0.24
                for lk in list(nt.links):
                    if lk.to_node == bsdf and lk.to_socket.name == "Base Color":
                        nt.links.remove(lk)
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])


def _build_scalp_hair_cap(bm_obj, arm, is_elder: bool):
    """Creates a clean fitted hair cap over hm08's scalp vertex group so crown dome has full natural hair."""
    sc_idx = bm_obj.vertex_groups.find("scalp")
    if sc_idx < 0:
        return None
    scalp_verts = {v.index for v in bm_obj.data.vertices if any(g.group == sc_idx and g.weight > 0.35 for g in v.groups)}
    if not scalp_verts:
        return None
    me = bmesh.new()
    me.from_mesh(bm_obj.data)
    me.verts.ensure_lookup_table()
    # Keep ONLY polygons wholly inside scalp region
    del_faces = [f for f in me.faces if not all(v.index in scalp_verts for v in f.verts)]
    bmesh.ops.delete(me, geom=del_faces, context="FACES")
    bmesh.ops.delete(me, geom=[v for v in me.verts if not v.link_faces], context="VERTS")
    me.verts.ensure_lookup_table()
    me.normal_update()
    for v in me.verts:
        v.co = v.co + v.normal * 0.0012
    bmesh.ops.dissolve_degenerate(me, dist=0.0005, edges=me.edges)
    mesh = bpy.data.meshes.new("ScalpCapV5_Mesh")
    me.to_mesh(mesh)
    me.free()
    cap = bpy.data.objects.new("ScalpCapV5", mesh)
    bpy.context.collection.objects.link(cap)
    for f in cap.data.polygons:
        f.use_smooth = True
    mat_cap = _make_cc0_mat("Mat_ScalpCapV5", base_col=(0.45, 0.44, 0.43, 1.0) if is_elder else (0.042, 0.032, 0.024, 1.0), roughness=0.66)
    cap.data.materials.append(mat_cap)
    return _bind_rigid(cap, arm, "head")


def _strip_mpfb_helpers(bm_obj):
    """Delete MakeHuman helper-skirt / joint-cube invisible vertices cleanly before export."""
    for mod in list(bm_obj.modifiers):
        if mod.type == "MASK":
            bm_obj.modifiers.remove(mod)
    hg_idx = {g.index for g in bm_obj.vertex_groups if "helper" in g.name.lower() or "joint" in g.name.lower()}
    to_del = [v.index for v in bm_obj.data.vertices if any(g.group in hg_idx and g.weight > 0.1 for g in v.groups)]
    if to_del:
        me = bmesh.new()
        me.from_mesh(bm_obj.data)
        me.verts.ensure_lookup_table()
        bmesh.ops.delete(me, geom=[me.verts[i] for i in to_del], context="VERTS")
        me.to_mesh(bm_obj.data)
        me.free()
    for f in bm_obj.data.polygons:
        f.use_smooth = True


def _add_jaw_bone_and_weights(arm, bm_obj):
    # Find lip/mouth Z from bm lips vertex group
    lip_gi = bm_obj.vertex_groups.find("lips")
    lip_zs = [v.co.z for v in bm_obj.data.vertices if lip_gi >= 0 and any(g.group == lip_gi and g.weight > 0.2 for g in v.groups)]
    lip_mid_z = (sum(lip_zs) / len(lip_zs)) if lip_zs else 1.545

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    jaw = eb.new("Jaw")
    jaw.parent = eb["head"]
    jaw.head = (0.0, -0.032, lip_mid_z - 0.005)
    jaw.tail = (0.0, -0.098, lip_mid_z - 0.025)
    bpy.ops.object.mode_set(mode="OBJECT")

    jaw_vg = bm_obj.vertex_groups.new(name="Jaw")
    head_vg = bm_obj.vertex_groups.get("head")
    for v in bm_obj.data.vertices:
        if v.co.y < -0.032 and abs(v.co.x) < 0.055 and (lip_mid_z - 0.068) < v.co.z < (lip_mid_z - 0.002):
            w = min(0.85, max(0.25, (lip_mid_z - v.co.z) / 0.055))
            jaw_vg.add([v.index], w, "REPLACE")
            if head_vg:
                head_vg.add([v.index], 1.0 - w, "REPLACE")
    return lip_mid_z


def _conformed_garment(obj, bm_obj, arm, offset=0.008, thickness=0.004, use_shrinkwrap=True):
    """Shrinkwrap-conforms a garment over hm08 skin + thickens + transfers exact bone weights."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    if use_shrinkwrap:
        sw = obj.modifiers.new("FitSkin", "SHRINKWRAP")
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        sw.wrap_mode = "ABOVE_SURFACE"
        sw.target = bm_obj
        sw.offset = offset
        bpy.ops.object.modifier_apply(modifier="FitSkin")

    sm = obj.modifiers.new("Relax", "SMOOTH")
    sm.factor = 0.45
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier="Relax")

    if thickness > 0.0:
        sol = obj.modifiers.new("ClothThick", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0
        bpy.ops.object.modifier_apply(modifier="ClothThick")

    for f in obj.data.polygons:
        f.use_smooth = True

    # Copy exact skeleton deformation weights from bm_obj!
    for g in bm_obj.vertex_groups:
        if not g.name.startswith(("helper", "Helper", "Joint", "joint")) and g.name not in obj.vertex_groups:
            obj.vertex_groups.new(name=g.name)
    dt = obj.modifiers.new("CopyWeights", "DATA_TRANSFER")
    dt.object = bm_obj
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.modifier_apply(modifier="CopyWeights")

    obj.parent = arm
    am = obj.modifiers.new("Armature", "ARMATURE")
    am.object = arm
    return obj


def _bind_rigid(obj, arm, bone_name):
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    obj.parent = arm
    am = obj.modifiers.new("Armature", "ARMATURE")
    am.object = arm
    return obj


def _build_tailored_veshti(bm_obj, arm, mat_veshti, is_king):
    """Draped pleated Chola veshti wrap skirt cleanly covering calves and anchored snugly at waist."""
    hip_z = max(v.co.z for v in bm_obj.data.vertices if 0.85 < v.co.z < 1.12 and abs(v.co.x) < 0.22) + 0.015
    ankle_z = 0.135
    rings = []
    n_rings = 20
    for i in range(n_rings):
        t = i / float(n_rings - 1)
        z = ankle_z + t * (hip_z - ankle_z)
        if t >= 0.86:
            # Tuck cleanly inward against waist so zero open rim shows!
            k = (t - 0.86) / 0.14
            rx = 0.195 - 0.030 * k
            ry = 0.155 - 0.025 * k
        else:
            rx = 0.264 - 0.068 * (t / 0.86)
            ry = 0.242 - 0.078 * (t / 0.86)
        rings.append(((0.0, -0.035, z), rx, ry))
    skirt = add_lofted_tube("CholaVeshtiV5", rings, segments=64, cap_ends=False, material=mat_veshti, uv_scale_v=1.5, fold_amp=0.006, fold_freq=10)
    # Add authentic front center-pleated Kosavam fan ridges so Veshti reads as draped cloth instead of a plain tube
    for v in skirt.data.vertices:
        if v.co.y < -0.04 and abs(v.co.x) < 0.14 and v.co.z < hip_z - 0.08:
            fan = math.sin(v.co.x * 58.0) * 0.011 * (1.0 - max(0.0, (v.co.z - ankle_z) / max(hip_z - ankle_z, 0.1)) * 0.45)
            v.co.y -= abs(fan) + 0.005
    # Clean analytical bone weights prevent center thigh pinch & backface intersect!
    for bn in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"):
        skirt.vertex_groups.new(name=bn)
    hip_top = hip_z - 0.10
    for vi, v in enumerate(skirt.data.vertices):
        z = v.co.z
        x = v.co.x
        if z >= hip_top:
            skirt.vertex_groups["pelvis"].add([vi], 1.0, "REPLACE")
        else:
            w_l = min(1.0, max(0.0, (x + 0.06) / 0.12))
            w_r = 1.0 - w_l
            leg_mix = min(1.0, (hip_top - z) / 0.22)
            if leg_mix < 1.0:
                skirt.vertex_groups["pelvis"].add([vi], 1.0 - leg_mix, "REPLACE")
            if z > 0.48:
                skirt.vertex_groups["thigh_l"].add([vi], w_l * leg_mix, "REPLACE")
                skirt.vertex_groups["thigh_r"].add([vi], w_r * leg_mix, "REPLACE")
            else:
                knee_mix = min(1.0, (0.48 - z) / 0.20)
                skirt.vertex_groups["thigh_l"].add([vi], w_l * leg_mix * (1.0 - knee_mix * 0.92), "REPLACE")
                skirt.vertex_groups["calf_l"].add([vi], w_l * leg_mix * (knee_mix * 0.92), "REPLACE")
                skirt.vertex_groups["thigh_r"].add([vi], w_r * leg_mix * (1.0 - knee_mix * 0.92), "REPLACE")
                skirt.vertex_groups["calf_r"].add([vi], w_r * leg_mix * (knee_mix * 0.92), "REPLACE")
    skirt.parent = arm
    am = skirt.modifiers.new("Armature", "ARMATURE")
    am.object = arm
    return skirt


def _build_royal_angavastram(bm_obj, arm, mat_silk):
    """Unbroken draped Chola royal silk upper-body sash conforming cleanly along chest & left shoulder."""
    clav_z = arm.data.bones["clavicle_l"].head_local.z
    # Spine path: right hip -> across sternum -> over left shoulder trapezius -> down upper back
    spine_pts = [
        Vector((-0.14, -0.14, clav_z - 0.44)),
        Vector((-0.07, -0.16, clav_z - 0.30)),
        Vector((0.02, -0.17, clav_z - 0.16)),
        Vector((0.10, -0.13, clav_z - 0.04)),
        Vector((0.15, -0.01, clav_z + 0.045)),
        Vector((0.13, 0.11, clav_z - 0.10)),
        Vector((0.08, 0.14, clav_z - 0.28)),
    ]
    rings = []
    n_sub = 26
    for i in range(n_sub):
        ft = i / float(n_sub - 1) * (len(spine_pts) - 1)
        idx = min(len(spine_pts) - 2, int(ft))
        frac = ft - idx
        p = spine_pts[idx].lerp(spine_pts[idx + 1], frac)
        hit, loc, norm, _ = bm_obj.closest_point_on_mesh(p)
        pos = (loc + norm * 0.0085) if hit else p
        rings.append(((pos.x, pos.y, pos.z), 0.088, 0.0060))
    sash = add_lofted_tube("AngavastramV5", rings, segments=22, material=mat_silk, uv_scale_v=2.8, fold_amp=0.08, fold_freq=7)
    _conformed_garment(sash, bm_obj, arm, offset=0.0115, thickness=0.0025, use_shrinkwrap=True)
    return sash


def _build_udayaval_on_hand(arm, mat_steel, mat_gold, mat_leather):
    b = arm.data.bones["hand_r"]
    hp = b.head_local
    # Transform rest grip direction cleanly so when Idle poses upperarm down, blade clears right thigh outward!
    rest_arm_dir = (arm.data.bones["upperarm_r"].tail_local - arm.data.bones["upperarm_r"].head_local).normalized()
    arm_q = rest_arm_dir.rotation_difference(Vector((-0.24, -0.04, -0.97)).normalized())
    blade_rest_dir = (arm_q.inverted() @ Vector((-0.15, -0.74, -0.66)).normalized()).normalized()
    up_q = Vector((0, 0, -1)).rotation_difference(blade_rest_dir)
    ang = up_q.to_euler()
    grip_mid = hp + (b.tail_local - hp) * 0.45
    parts = [
        add_cyl_pbr("V5Sw_Grip", 0.014, 0.015, 0.13, 14, grip_mid, ang, material=mat_leather),
        add_lathed_profile("V5Sw_Pommel", [(0.013, 0), (0.022, 0.016), (0.017, 0.032), (0.005, 0.048)], 14, grip_mid - blade_rest_dir * 0.072, material=mat_gold),
        add_box_pbr("V5Sw_Guard", (0.140, 0.026, 0.020), grip_mid + blade_rest_dir * 0.075, ang, material=mat_gold, bevel=0.007),
        add_box_pbr("V5Sw_Blade", (0.038, 0.007, 0.72), grip_mid + blade_rest_dir * 0.44, ang, material=mat_steel, bevel=0.003),
        add_box_pbr("V5Sw_Rib", (0.011, 0.012, 0.66), grip_mid + blade_rest_dir * 0.42, ang, material=mat_steel, bevel=0.002),
    ]
    parts[1].rotation_euler = (ang.x + math.pi, ang.y, ang.z)
    return _bind_rigid(apply_and_join(parts, "UdayavalSwordV5"), arm, "hand_r")


def _aim_bone_world(arm, pb, target_dir_world: Vector, twist_deg: float = 0.0):
    """Exact rest-direction -> world-direction quaternion rotation (zero sign ambiguity!)."""
    b = arm.data.bones[pb.name]
    rest_dir = (b.tail_local - b.head_local).normalized()
    w_rot = rest_dir.rotation_difference(target_dir_world.normalized()).to_matrix()
    if abs(twist_deg) > 0.01:
        w_rot = Quaternion(target_dir_world.normalized(), math.radians(twist_deg)).to_matrix() @ w_rot
    rest_m3 = b.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (rest_m3.inverted() @ w_rot @ rest_m3).to_quaternion()


def _pose_world(arm, pb, world_euler_deg: tuple[float, float, float]):
    """Applies a clean anatomical world-space XYZ Euler rotation relative to bone rest."""
    rest_m3 = arm.data.bones[pb.name].matrix_local.to_3x3()
    w_rot = Euler([math.radians(a) for a in world_euler_deg], "XYZ").to_matrix()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (rest_m3.inverted() @ w_rot @ rest_m3).to_quaternion()


def _kf_all(pb, frame, loc=None):
    pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert(data_path="location", frame=frame)


def _anim_reset(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))


def _natural_base_pose(arm):
    """Lowers A-pose arms naturally alongside thighs (zero groin inward cross!) & straightens stance."""
    pb = arm.pose.bones
    _aim_bone_world(arm, pb["upperarm_l"], Vector((0.24, -0.04, -0.97)))
    _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.24, -0.04, -0.97)))
    # Keep lowerarms relaxed naturally slightly forward alongside outer hips (gentle local elbow bend!)
    for bn, rx in [("lowerarm_l", -0.22), ("lowerarm_r", -0.26)]:
        pb[bn].rotation_mode = "QUATERNION"
        pb[bn].rotation_quaternion = Euler((rx, 0.0, 0.0), "XYZ").to_quaternion()
    _aim_bone_world(arm, pb["thigh_l"], Vector((0.04, -0.02, -0.998)))
    _aim_bone_world(arm, pb["thigh_r"], Vector((-0.04, -0.02, -0.998)))
    _aim_bone_world(arm, pb["calf_l"], Vector((0.0, 0.04, -0.999)))
    _aim_bone_world(arm, pb["calf_r"], Vector((0.0, 0.04, -0.999)))
    if "Jaw" in pb:
        _pose_world(arm, pb["Jaw"], (-3.2, 0.0, 0.0))


def _add_v5_action(arm, name: str, frames: int, fn):
    act = bpy.data.actions.new(name=name)
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    _anim_reset(arm)
    fn(arm, frames)
    bpy.ops.object.mode_set(mode="OBJECT")
    return act


def _anim_idle_v5(arm, n=48):
    pb = arm.pose.bones
    for f in (1, n // 2, n):
        _anim_reset(arm)
        _natural_base_pose(arm)
        br = 1.6 if f == n // 2 else 0.0
        _pose_world(arm, pb["spine_02"], (-br, 0, 0))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.18 + br * 0.008, -0.05, -0.98)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.18 - br * 0.008, -0.05, -0.98)))
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f)


def _anim_stride_v5(arm, n=29, hip_deg=26.0, knee_deg=34.0, arm_deg=24.0, bob=0.028):
    pb = arm.pose.bones
    steps = max(1, n - 1)
    for idx in range(0, n, 2):
        f = idx + 1
        ph = (idx / float(steps)) * 2.0 * math.pi
        s = math.sin(ph)
        c = math.cos(ph)
        _anim_reset(arm)
        _natural_base_pose(arm)
        _pose_world(arm, pb["pelvis"], (3, 0, s * 4.0))
        pb["pelvis"].location = Vector((0, 0, abs(c) * bob))
        _pose_world(arm, pb["spine_02"], (-4, 0, -s * 5.0))
        _aim_bone_world(arm, pb["thigh_l"], Vector((0.04, -math.sin(math.radians(s * hip_deg)), -math.cos(math.radians(s * hip_deg)))))
        _aim_bone_world(arm, pb["thigh_r"], Vector((-0.04, -math.sin(math.radians(-s * hip_deg)), -math.cos(math.radians(-s * hip_deg)))))
        kl = max(0.0, -c) * knee_deg
        kr = max(0.0, c) * knee_deg
        _aim_bone_world(arm, pb["calf_l"], Vector((0.0, math.sin(math.radians(kl)), -math.cos(math.radians(kl)))))
        _aim_bone_world(arm, pb["calf_r"], Vector((0.0, math.sin(math.radians(kr)), -math.cos(math.radians(kr)))))
        _pose_world(arm, pb["foot_l"], (s * 10.0, 0, 0))
        _pose_world(arm, pb["foot_r"], (-s * 10.0, 0, 0))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.18, math.sin(math.radians(s * arm_deg)), -0.96)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.18, math.sin(math.radians(-s * arm_deg)), -0.96)))
        for b in ("pelvis", "spine_02", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"):
            _kf_all(pb[b], f, pb[b].location if b == "pelvis" else None)


def _anim_jump_v5(arm, n=20):
    pb = arm.pose.bones
    for f, p_z, th, kn, ar in [(1, 0.0, 12, -22, -10), (n // 2, 0.14, 34, -46, -44), (n, 0.0, 8, -14, 0)]:
        _anim_reset(arm); _natural_base_pose(arm)
        pb["pelvis"].location = Vector((0, 0, p_z))
        _pose_world(arm, pb["thigh_l"], (th, 4.5, 0)); _pose_world(arm, pb["thigh_r"], (th, -4.5, 0))
        _pose_world(arm, pb["calf_l"], (kn, -4.5, 0)); _pose_world(arm, pb["calf_r"], (kn, 4.5, 0))
        _pose_world(arm, pb["upperarm_l"], (ar, -26, 0)); _pose_world(arm, pb["upperarm_r"], (ar, 26, 0))
        for b in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r", "upperarm_l", "upperarm_r"):
            _kf_all(pb[b], f, pb[b].location if b == "pelvis" else None)


def _anim_slash_v5(arm, n=18, rev=False):
    pb = arm.pose.bones
    kfs = [(1, 0, 10, 20), (n // 3, -24 if not rev else 24, 58, -32), (n * 2 // 3, 28 if not rev else -28, 34, 48), (n, 0, 10, 20)]
    for f, yaw, arm_x, arm_y in kfs:
        _anim_reset(arm); _natural_base_pose(arm)
        _pose_world(arm, pb["spine_02"], (-6, 0, yaw))
        _pose_world(arm, pb["upperarm_r"], (arm_x, 22 + arm_y * 0.4, yaw * 0.5))
        _pose_world(arm, pb["lowerarm_r"], (-45, -10, 0))
        _pose_world(arm, pb["hand_r"], (-12, 0, 0))
        for b in ("spine_02", "upperarm_r", "lowerarm_r", "hand_r"):
            _kf_all(pb[b], f)


def _anim_speak_v5(arm, n=48):
    pb = arm.pose.bones
    for f, hd, sp, lw_l, lw_r in [
        (1, 0, 0, -24, -18),
        (n // 3, 4.5, 2.5, -56, -24),
        (2 * n // 3, -3.5, -2.0, -34, -46),
        (n, 0, 0, -24, -18),
    ]:
        _anim_reset(arm); _natural_base_pose(arm)
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.15, -0.10, -0.98)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.16, -0.06, -0.98)))
        _pose_world(arm, pb["head"], (2.5, 0, hd))
        _pose_world(arm, pb["spine_02"], (0, 0, sp))
        pb["lowerarm_l"].rotation_mode = "QUATERNION"
        pb["lowerarm_l"].rotation_quaternion = Euler((math.radians(lw_l), 0.0, 0.0), "XYZ").to_quaternion()
        pb["lowerarm_r"].rotation_mode = "QUATERNION"
        pb["lowerarm_r"].rotation_quaternion = Euler((math.radians(lw_r), 0.0, 0.0), "XYZ").to_quaternion()
        if "Jaw" in pb:
            _pose_world(arm, pb["Jaw"], (6.5 if f in (n // 3, 2 * n // 3) else -2.0, 0, 0))
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r") + (("Jaw",) if "Jaw" in pb else ()):
            _kf_all(pb[b], f)


def _anim_listen_v5(arm, n=48):
    pb = arm.pose.bones
    for f, nod in [(1, 0), (n // 2, 5.5), (n, 0)]:
        _anim_reset(arm); _natural_base_pose(arm)
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.16, -0.05, -0.98)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.16, -0.05, -0.98)))
        _pose_world(arm, pb["head"], (nod, 2.0, 2.0))
        _pose_world(arm, pb["spine_02"], (-1.5, 0, 0))
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f)


def _anim_simple_pose(arm, n, setup_fn):
    for f, w in [(1, 0.0), (n // 2, 1.0), (n, 0.0)]:
        _anim_reset(arm); _natural_base_pose(arm)
        setup_fn(arm, w)
        for b in arm.pose.bones:
            if b.name in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
                _kf_all(b, f, b.location if b.name == "pelvis" else None)


def _anim_push_cart_v5(arm, n=29):
    pb = arm.pose.bones
    steps = max(1, n - 1)
    for idx in range(0, n, 2):
        f = idx + 1
        ph = (idx / float(steps)) * 2.0 * math.pi
        s = math.sin(ph)
        c = math.cos(ph)
        _anim_reset(arm)
        _natural_base_pose(arm)
        _pose_world(arm, pb["pelvis"], (7.5, 0, s * 2.5))
        pb["pelvis"].location = Vector((0, 0, -0.025 + abs(c) * 0.015))
        _pose_world(arm, pb["spine_02"], (9.0, 0, -s * 2.0))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.22, -0.92, -0.26)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.22, -0.92, -0.26)))
        for bn in ("lowerarm_l", "lowerarm_r"):
            pb[bn].rotation_mode = "QUATERNION"
            pb[bn].rotation_quaternion = Euler((-0.28, 0.0, 0.0), "XYZ").to_quaternion()
        _aim_bone_world(arm, pb["thigh_l"], Vector((0.04, -math.sin(math.radians(s * 20.0)), -math.cos(math.radians(s * 20.0)))))
        _aim_bone_world(arm, pb["thigh_r"], Vector((-0.04, -math.sin(math.radians(-s * 20.0)), -math.cos(math.radians(-s * 20.0)))))
        kl = max(0.0, -c) * 26.0
        kr = max(0.0, c) * 26.0
        _aim_bone_world(arm, pb["calf_l"], Vector((0.0, math.sin(math.radians(kl)), -math.cos(math.radians(kl)))))
        _aim_bone_world(arm, pb["calf_r"], Vector((0.0, math.sin(math.radians(kr)), -math.cos(math.radians(kr)))))
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f, pb[b].location if b == "pelvis" else None)


def _anim_sword_idle_v5(arm, n=48):
    pb = arm.pose.bones
    for f in (1, n // 2, n):
        _anim_reset(arm)
        _natural_base_pose(arm)
        br = 1.8 if f == n // 2 else 0.0
        _pose_world(arm, pb["pelvis"], (0, 0, -10.0))
        _pose_world(arm, pb["spine_02"], (-2.0 - br, 0, 8.0))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.34, -0.58, -0.74)))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.26, -0.34, -0.90)))
        pb["lowerarm_r"].rotation_mode = "QUATERNION"
        pb["lowerarm_r"].rotation_quaternion = Euler((-0.62, 0.0, 0.0), "XYZ").to_quaternion()
        pb["lowerarm_l"].rotation_mode = "QUATERNION"
        pb["lowerarm_l"].rotation_quaternion = Euler((-0.44, 0.0, 0.0), "XYZ").to_quaternion()
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f)


def _anim_farm_work_v5(arm, n=44):
    pb = arm.pose.bones
    for f, bend, arm_f in [(1, 12.0, -0.52), (n // 2, 24.0, -0.78), (n, 12.0, -0.52)]:
        _anim_reset(arm)
        _natural_base_pose(arm)
        _pose_world(arm, pb["spine_02"], (bend, 0, 0))
        _pose_world(arm, pb["head"], (bend * 0.4, 0, 0))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.12, arm_f, -0.82)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.12, arm_f, -0.82)))
        pb["lowerarm_l"].rotation_mode = "QUATERNION"
        pb["lowerarm_l"].rotation_quaternion = Euler((-0.55, 0.0, 0.0), "XYZ").to_quaternion()
        pb["lowerarm_r"].rotation_mode = "QUATERNION"
        pb["lowerarm_r"].rotation_quaternion = Euler((-0.55, 0.0, 0.0), "XYZ").to_quaternion()
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f)


def _anim_carry_hold_v5(arm, n=29):
    pb = arm.pose.bones
    steps = max(1, n - 1)
    for idx in range(0, n, 2):
        f = idx + 1
        ph = (idx / float(steps)) * 2.0 * math.pi
        s = math.sin(ph)
        c = math.cos(ph)
        _anim_reset(arm)
        _natural_base_pose(arm)
        _pose_world(arm, pb["pelvis"], (2.0, 0, s * 3.0))
        pb["pelvis"].location = Vector((0, 0, abs(c) * 0.022))
        _pose_world(arm, pb["spine_02"], (-2.0, 0, -s * 2.5))
        _aim_bone_world(arm, pb["upperarm_l"], Vector((0.16, -0.45, -0.88)))
        _aim_bone_world(arm, pb["upperarm_r"], Vector((-0.16, -0.45, -0.88)))
        for bn in ("lowerarm_l", "lowerarm_r"):
            pb[bn].rotation_mode = "QUATERNION"
            pb[bn].rotation_quaternion = Euler((-1.05, 0.0, 0.0), "XYZ").to_quaternion()
        _aim_bone_world(arm, pb["thigh_l"], Vector((0.04, -math.sin(math.radians(s * 22.0)), -math.cos(math.radians(s * 22.0)))))
        _aim_bone_world(arm, pb["thigh_r"], Vector((-0.04, -math.sin(math.radians(-s * 22.0)), -math.cos(math.radians(-s * 22.0)))))
        kl = max(0.0, -c) * 28.0
        kr = max(0.0, c) * 28.0
        _aim_bone_world(arm, pb["calf_l"], Vector((0.0, math.sin(math.radians(kl)), -math.cos(math.radians(kl)))))
        _aim_bone_world(arm, pb["calf_r"], Vector((0.0, math.sin(math.radians(kr)), -math.cos(math.radians(kr)))))
        for b in ("pelvis", "spine_01", "spine_02", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
            _kf_all(pb[b], f, pb[b].location if b == "pelvis" else None)


def build_char_v5(name, glb_name, blend_name, role="king", full_anims=False):
    clear_scene()
    is_king = role.startswith("king")
    is_female = (role == "water_carrier")
    is_elder = (role == "elder")

    skin_prof = "soldier" if role == "guard" else ("elder" if is_elder else ("villager" if role in ("farmer", "villager", "water_carrier") else "rajaraja"))
    mac = TargetService.get_default_macro_info_dict()
    mac["gender"] = 0.0 if is_female else 1.0
    mac["muscle"] = 0.45 if is_female else (0.42 if is_elder else (0.85 if role == "guard" else 0.78))
    mac["weight"] = 0.65 if role == "merchant" else (0.38 if role in ("farmer", "water_carrier", "elder") else 0.44)
    mac["age"] = 0.82 if is_elder else 0.52
    mac["height"] = 0.48 if is_female else (0.58 if is_king or role == "guard" else 0.52)
    mac["race"] = {"asian": 0.56, "caucasian": 0.20, "african": 0.24}

    bm = HumanService.create_human(macro_detail_dict=mac)
    # Permanently bake all macro shape keys into mesh vertices BEFORE rigging/mhclo/helper-strip!
    bpy.ops.object.select_all(action="DESELECT")
    bm.select_set(True)
    bpy.context.view_layer.objects.active = bm
    if bm.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)

    arm = HumanService.add_builtin_rig(bm, "game_engine")
    arm.name = name + "_Rig"

    eyes_map = AssetService.get_asset_list("eyes")
    brows_map = AssetService.get_asset_list("eyebrows")
    lash_map = AssetService.get_asset_list("eyelashes")
    hair_map = AssetService.get_asset_list("hair")
    teeth_map = AssetService.get_asset_list("teeth")

    brow_key = "Eyebrow004" if not is_female else "Eyebrow002"
    eye_obj = HumanService.add_mhclo_asset(eyes_map["High-poly"]["full_path"], bm, "Eyes")
    brow_obj = HumanService.add_mhclo_asset(brows_map[brow_key]["full_path"], bm, "Eyebrows")
    lash_obj = HumanService.add_mhclo_asset(lash_map["Eyelashes01"]["full_path"], bm, "Eyelashes")
    teeth_obj = HumanService.add_mhclo_asset(teeth_map["Teeth base"]["full_path"], bm, "Teeth")
    hair_key = "Braid01" if is_female else ("Short02" if role == "guard" else ("Short03" if is_elder else ("Short01" if role in ("farmer", "villager", "merchant") else "Ponytail01")))
    hair_obj = HumanService.add_mhclo_asset(hair_map[hair_key]["full_path"], bm, "Hair")

    _tune_mpfb_addon_mats(eye_obj, brow_obj, lash_obj, hair_obj, hair_key, brow_key, is_elder)
    _strip_mpfb_helpers(bm)
    scalp_cap = _build_scalp_hair_cap(bm, arm, is_elder)
    _apply_baked_skin(bm, skin_prof)
    lip_mid_z = _add_jaw_bone_and_weights(arm, bm)

    # CC0 2K Poly Haven cloth/leather + royal ornaments materials
    veshti_key = {
        "king": "linen_white",
        "king_ceremonial": "linen_white",
        "king_battle": "linen_white",
        "guard": "linen_white",
        "elder": "linen_elder",
        "merchant": "linen_merchant",
        "farmer": "linen_rustic",
        "villager": "linen_rustic",
        "water_carrier": "linen_sari",
    }.get(role, "linen_white")
    mat_veshti = _make_cc0_mat(f"Mat_VeshtiV5_{role}", veshti_key, roughness=0.78, normal_str=1.0, uv_scale=(3.2, 3.2))
    mat_silk = _make_cc0_mat(f"Mat_SilkV5_{role}", "silk_royal", roughness=0.42, metallic=0.06, normal_str=0.85, uv_scale=(3.8, 3.8))
    mat_leather = _make_cc0_mat("Mat_LeatherV5", "leather_scab", roughness=0.58, normal_str=0.95, uv_scale=(2.5, 2.5))
    mat_gold = make_pbr_tex_mat("Mat_GoldV5", "chola_gold", metallic=0.92, roughness=0.20, normal_strength=0.8)
    mat_bronze = make_pbr_tex_mat("Mat_BronzeV5", "bronze_dark", metallic=0.86, roughness=0.28, normal_strength=0.9)
    mat_steel = make_pbr_tex_mat("Mat_SteelV5", "damascus_steel", metallic=0.95, roughness=0.16, normal_strength=0.75)
    mat_wood = _make_cc0_mat("Mat_PadukaWoodV5", "brown_planks_04", roughness=0.62, normal_str=0.9, uv_scale=(2.5, 2.5))
    mat_ruby = _make_cc0_mat("Mat_RubyV5", base_col=(0.65, 0.04, 0.06, 1.0), roughness=0.10)
    mat_hair_facial = _make_cc0_mat("Mat_FacialHairV5", base_col=(0.45, 0.44, 0.43, 1.0) if is_elder else (0.04, 0.03, 0.025, 1.0), roughness=0.72)

    all_meshes = [bm, eye_obj, brow_obj, lash_obj, teeth_obj, hair_obj]
    if scalp_cap:
        all_meshes.append(scalp_cap)
    all_meshes.append(_build_tailored_veshti(bm, arm, mat_veshti, is_king))

    # Measure facial hair & necklaces directly from baked hm08 vertices!
    vs = [v.co for v in bm.data.vertices]
    head_top_z = max(v.z for v in vs)
    fore_z = head_top_z - 0.085
    fore_pts = [v for v in vs if abs(v.z - fore_z) < 0.015]
    fore_y_mid = (min(v.y for v in fore_pts) + max(v.y for v in fore_pts)) * 0.5
    fore_rx = max(abs(v.x) for v in fore_pts)
    fore_ry = abs(min(v.y for v in fore_pts) - fore_y_mid)
    head_y_ratio = max(1.18, (fore_ry * 1.15) / max(fore_rx * 1.14, 0.01))

    mouth_front_y = min(v.y for v in vs if abs(v.z - lip_mid_z) < 0.018 and abs(v.x) < 0.03)
    if role in ("king", "king_ceremonial", "king_battle", "guard", "merchant", "elder"):
        # Continuous sculpted royal mustache hugging upper philtrum arch flush (no floating dashes!)
        m_pts = [
            (-0.025, 0.0016, lip_mid_z + 0.0014),
            (-0.017, 0.0036, lip_mid_z + 0.0052),
            (-0.008, 0.0044, lip_mid_z + 0.0068),
            (0.0,    0.0034, lip_mid_z + 0.0060),
            (0.008,  0.0044, lip_mid_z + 0.0068),
            (0.017,  0.0036, lip_mid_z + 0.0052),
            (0.025,  0.0016, lip_mid_z + 0.0014),
        ]
        m_rings = []
        for idx_m, (mx, mr, mz) in enumerate(m_pts):
            # Sample skin surface right at (mx, mz) so mustache hugs lip anatomy tightly!
            near_m = [v for v in vs if abs(v.x - mx) < 0.005 and abs(v.z - mz) < 0.005 and v.y < -0.04]
            my = (min(v.y for v in near_m) - 0.0005) if near_m else (mouth_front_y + 0.004)
            m_rings.append(((mx, my, mz), mr, mr * 0.68))
        mu_arch = add_lofted_tube("MustacheArchV5", m_rings, segments=10, cap_ends=True, material=mat_hair_facial, uv_scale_v=1.0)
        all_meshes.append(_bind_rigid(mu_arch, arm, "head"))
    if role == "elder":
        chin_y = min(v.y for v in vs if (lip_mid_z - 0.048) < v.z < (lip_mid_z - 0.015) and abs(v.x) < 0.025)
        go = add_sphere_pbr("GoateeV5", 0.012, 12, 8, (0, chin_y + 0.009, lip_mid_z - 0.032), (0.65, 0.28, 0.55), material=mat_hair_facial)
        all_meshes.append(_bind_rigid(go, arm, "Jaw"))

    # Paduka wooden/gold sandals fitted tightly under foot bones
    for side, bn in ((1, "foot_l"), (-1, "foot_r")):
        b = arm.data.bones[bn]
        fx = b.head_local.x
        fy = (b.head_local.y + b.tail_local.y) * 0.5 - 0.01
        sole = add_box_pbr(f"PadukaSoleV5_{side}", (0.086, 0.23, 0.016), (fx, fy, 0.008), material=mat_wood if is_king else mat_leather, bevel=0.006)
        strap = add_box_pbr(f"PadukaStrapV5_{side}", (0.082, 0.034, 0.024), (fx, fy - 0.03, 0.024), material=mat_gold if is_king else mat_leather, bevel=0.006)
        all_meshes.append(_bind_rigid(apply_and_join([sole, strap], f"PadukaV5_{side}"), arm, bn))

    if is_king:
        angavastram = _build_royal_angavastram(bm, arm, mat_silk)
        all_meshes.append(angavastram)
        hip_top_z = max(v.z for v in vs if 0.85 < v.z < 1.12 and abs(v.x) < 0.22) + 0.02
        kamar = add_lofted_tube("KamarbandhV5", [((0, -0.035, hip_top_z - 0.11), 0.206, 0.168), ((0, -0.035, hip_top_z - 0.05), 0.194, 0.158), ((0, -0.035, hip_top_z + 0.025), 0.178, 0.144)], segments=40, cap_ends=False, material=mat_silk, uv_scale_v=1.8, fold_amp=0.008, fold_freq=6)
        _conformed_garment(kamar, bm, arm, offset=0.016, thickness=0.0, use_shrinkwrap=True)
        all_meshes.append(kamar)

        waist_front_y = min(v.y for v in vs if 0.92 < v.z < 1.02 and abs(v.x) < 0.06)
        clasp_y = min(waist_front_y - 0.024, -0.220)
        # Carved embossed Odiyanam floral gold belt buckle w/ ruby inset + pleated dual silk sash cascade
        clasp_parts = [
            add_cyl_pbr("OdiyanamOuter", 0.052, 0.048, 0.016, 16, (0, clasp_y, hip_top_z - 0.045), (math.pi / 2, 0, 0), material=mat_gold),
            add_cyl_pbr("OdiyanamRim", 0.038, 0.038, 0.020, 14, (0, clasp_y - 0.004, hip_top_z - 0.045), (math.pi / 2, 0, 0), material=mat_gold),
            add_sphere_pbr("OdiyanamRuby", 0.018, 10, 8, (0, clasp_y - 0.011, hip_top_z - 0.045), (1.0, 0.55, 1.0), material=mat_ruby),
        ]
        all_meshes.append(_bind_rigid(apply_and_join(clasp_parts, "OdiyanamBuckleV5"), arm, "pelvis"))
        sash_parts = []
        for s_off, z_bot, w_bot, yaw_s in ((0.015, 0.46, 0.068, 0.04), (-0.055, 0.36, 0.044, -0.14)):
            s_rings = [
                ((s_off, clasp_y - 0.038, hip_top_z - z_bot), w_bot, 0.006),
                ((s_off * 0.8, clasp_y - 0.022, hip_top_z - z_bot * 0.55), w_bot * 0.78, 0.007),
                ((s_off * 0.4, clasp_y - 0.006, hip_top_z - 0.065), 0.028, 0.007),
            ]
            sr_obj = add_lofted_tube(f"SashCascade_{s_off}", s_rings, segments=18, cap_ends=True, material=mat_silk, uv_scale_v=1.6, fold_amp=0.04, fold_freq=5)
            sr_obj.rotation_euler = (0, yaw_s, 0)
            sash_parts.append(sr_obj)
        all_meshes.append(_bind_rigid(apply_and_join(sash_parts, "SashDropV5"), arm, "pelvis"))
        # Traditional Makara-Kundala royal gold ear ornaments on left & right earlobes
        for esx in (-1, 1):
            kundala = add_cyl_pbr(f"MakaraKundala_{esx}", 0.014, 0.010, 0.008, 12, (esx * (fore_rx + 0.006), fore_y_mid + 0.015, lip_mid_z + 0.036), (0, math.pi / 2, 0), material=mat_gold)
            all_meshes.append(_bind_rigid(kundala, arm, "head"))

        # Continuous unbroken gold collar chains hugging neck base & riding cleanly OVER skin + Angavastram (joined 1 mesh!)
        clav_z = arm.data.bones["clavicle_l"].head_local.z
        haram_parts = []
        for nm_h, n_pts, rx, ry, z_top, z_drop, r_bead, has_pendant in [
            ("HaramU_V5", 44, 0.106, 0.102, clav_z + 0.026, 0.072, 0.0065, False),
            ("HaramL_V5", 48, 0.132, 0.125, clav_z + 0.022, 0.124, 0.0082, True),
        ]:
            ring_pts = []
            for bi in range(n_pts):
                ang = (bi / float(n_pts)) * 2.0 * math.pi
                bx = math.sin(ang) * rx
                by = -math.cos(ang) * ry - 0.018
                front_t = max(0.0, -by / max(ry, 0.01))
                bz = z_top - z_drop * (front_t ** 1.32)
                hit_b, loc_b, norm_b, _ = bm.closest_point_on_mesh(Vector((bx, by, bz)))
                p_out = (loc_b + norm_b * 0.018) if hit_b else Vector((bx, by, bz))
                if by < 0:
                    near_ch = [v for v in vs if abs(v.x - p_out.x) < 0.024 and abs(v.z - p_out.z) < 0.024 and v.y < 0.0]
                    if near_ch:
                        p_out.y = min(p_out.y, min(v.y for v in near_ch) - 0.012)
                if angavastram:
                    hit_s, loc_s, norm_s, _ = angavastram.closest_point_on_mesh(p_out)
                    if hit_s and (loc_s - p_out).length < 0.026:
                        p_out = loc_s + norm_s * 0.010
                ring_pts.append(((p_out.x, p_out.y, p_out.z), r_bead, r_bead))
            for bi in range(n_pts):
                c0 = ring_pts[bi][0]
                is_c = (bi == 0 and has_pendant)
                haram_parts.append(add_sphere_pbr(f"{nm_h}_{bi}", 0.017 if is_c else r_bead * 1.15, 8, 6, c0, material=(mat_ruby if is_c else mat_gold)))
                if is_c:
                    haram_parts.append(add_sphere_pbr("HaramL_GoldRim", 0.022, 10, 6, (c0[0], c0[1] + 0.004, c0[2]), (1.0, 0.48, 1.15), material=mat_gold))
        all_meshes.append(_bind_rigid(apply_and_join(haram_parts, "HaramJoinedV5"), arm, "spine_03"))

        # Keyura gold upper-armlets + Kankana wrist bracelets
        for side_bn, u_bn, l_bn in (("L", "upperarm_l", "lowerarm_l"), ("R", "upperarm_r", "lowerarm_r")):
            ub = arm.data.bones[u_bn]
            uc = ub.head_local.lerp(ub.tail_local, 0.42)
            udir = (ub.tail_local - ub.head_local).normalized()
            keyura = add_cyl_pbr(f"Keyura_{side_bn}", 0.056, 0.054, 0.036, 18, tuple(uc), material=mat_gold)
            keyura.rotation_mode = "QUATERNION"
            keyura.rotation_quaternion = udir.to_track_quat("Z", "Y")
            all_meshes.append(_bind_rigid(keyura, arm, u_bn))
            lb = arm.data.bones[l_bn]
            lc = lb.head_local.lerp(lb.tail_local, 0.88)
            ldir = (lb.tail_local - lb.head_local).normalized()
            kankana = add_cyl_pbr(f"Kankana_{side_bn}", 0.038, 0.038, 0.024, 16, tuple(lc), material=mat_gold)
            kankana.rotation_mode = "QUATERNION"
            kankana.rotation_quaternion = ldir.to_track_quat("Z", "Y")
            all_meshes.append(_bind_rigid(kankana, arm, l_bn))

        # Elliptical Crown / Royal Patta with raised gold filigree rim & faceted ruby bezel!
        if role == "king":
            patta_p = [
                add_lathed_profile("PattaBase", [(fore_rx * 1.15, fore_z - 0.012), (fore_rx * 1.19, fore_z + 0.008), (fore_rx * 1.14, fore_z + 0.026)], 36, (0, fore_y_mid, 0), material=mat_gold),
                add_lathed_profile("PattaRimB", [(fore_rx * 1.17, fore_z - 0.015), (fore_rx * 1.21, fore_z - 0.010), (fore_rx * 1.17, fore_z - 0.005)], 36, (0, fore_y_mid, 0), material=mat_gold),
                add_lathed_profile("PattaRimT", [(fore_rx * 1.17, fore_z + 0.023), (fore_rx * 1.21, fore_z + 0.028), (fore_rx * 1.16, fore_z + 0.032)], 36, (0, fore_y_mid, 0), material=mat_gold),
            ]
            patta = apply_and_join(patta_p, "RoyalPattaV5")
            patta.scale = (1.0, head_y_ratio, 1.0)
            ruby_y = fore_y_mid - fore_rx * 1.20 * head_y_ratio - 0.002
            bezel = add_cyl_pbr("PattaBezelV5", 0.019, 0.017, 0.009, 8, (0, ruby_y + 0.002, fore_z + 0.008), (math.pi / 2, 0, 0), material=mat_gold)
            gem = add_sphere_pbr("PattaRubyV5", 0.0125, 12, 8, (0, ruby_y - 0.003, fore_z + 0.008), (1.0, 0.65, 1.15), material=mat_ruby)
            all_meshes.append(_bind_rigid(patta, arm, "head"))
            all_meshes.append(_bind_rigid(bezel, arm, "head"))
            all_meshes.append(_bind_rigid(gem, arm, "head"))
        elif role == "king_ceremonial":
            cr_prof = [(fore_rx * 1.12, fore_z - 0.01), (fore_rx * 1.16, fore_z + 0.018), (fore_rx * 0.98, fore_z + 0.065), (fore_rx * 0.72, fore_z + 0.12), (fore_rx * 0.35, fore_z + 0.165), (0.01, fore_z + 0.185)]
            cr = add_lathed_profile("KarandaMakutaV5", cr_prof, 32, (0, fore_y_mid, 0), material=mat_gold)
            cr.scale = (1.0, head_y_ratio, 1.0)
            all_meshes.append(_bind_rigid(cr, arm, "head"))
        else:
            band = add_lathed_profile("BattleBandV5", [(fore_rx * 1.12, fore_z - 0.012), (fore_rx * 1.16, fore_z + 0.016), (fore_rx * 1.10, fore_z + 0.036)], 28, (0, fore_y_mid, 0), material=mat_bronze)
            band.scale = (1.0, head_y_ratio, 1.0)
            all_meshes.append(_bind_rigid(band, arm, "head"))
            cuirass = add_lofted_tube("BattleCuirassV5", [((0, -0.04, 1.04), 0.17, 0.13), ((0, -0.04, 1.24), 0.21, 0.14), ((0, -0.03, 1.38), 0.22, 0.13)], segments=24, material=mat_bronze)
            _conformed_garment(cuirass, bm, arm, offset=0.014, thickness=0.006)
            all_meshes.append(cuirass)

        # Tilak kumkum mark on forehead
        m_til = _make_cc0_mat("Mat_TilakV5", base_col=(0.66, 0.06, 0.05, 1.0), roughness=0.60)
        all_meshes.append(_bind_rigid(add_box_pbr("TilakV5", (0.007, 0.008, 0.028), (0, min(p.y for p in fore_pts) - 0.002, fore_z - 0.024), material=m_til, bevel=0.002), arm, "head"))

        # Forged Udayaval Sword + Joined Leather Scabbard
        all_meshes.append(_build_udayaval_on_hand(arm, mat_steel, mat_gold, mat_leather))
        pel_x_l = max(v.x for v in vs if 0.90 < v.z < 1.05 and v.x < 0.22)
        scab_parts = [
            add_box_pbr("ScabBody", (0.046, 0.026, 0.68), (0, 0, 0), material=mat_leather, bevel=0.007),
            add_box_pbr("ScabLocket", (0.056, 0.034, 0.058), (0, 0, 0.31), material=mat_gold, bevel=0.005),
            add_sphere_pbr("ScabChape", 0.022, 10, 8, (0, 0, -0.35), (1.0, 0.65, 1.2), material=mat_gold),
        ]
        scab = apply_and_join(scab_parts, "JoinedScabbardV5")
        scab.location = (pel_x_l + 0.03, -0.02, 0.76)
        scab.rotation_euler = (0.46, -0.06, -0.05)
        all_meshes.append(_bind_rigid(scab, arm, "pelvis"))

    elif role == "guard":
        hp = [(fore_rx * 1.24, fore_z - 0.025), (fore_rx * 1.28, fore_z + 0.018), (fore_rx * 1.12, fore_z + 0.072), (fore_rx * 0.72, fore_z + 0.122), (0.02, fore_z + 0.148)]
        oh = add_lathed_profile("OfficerHelmV5", hp, 28, (0, fore_y_mid, 0), material=mat_bronze)
        oh.scale = (1.0, head_y_ratio, 1.0)
        all_meshes.append(_bind_rigid(oh, arm, "head"))
        all_meshes.append(_bind_rigid(add_box_pbr("OfficerCrestV5", (0.022, 0.11, 0.075), (0, fore_y_mid, fore_z + 0.15), material=mat_silk, bevel=0.007), arm, "head"))
        cuir = add_lofted_tube("GuardCuirassV5", [((0, -0.04, 1.10), 0.17, 0.13), ((0, -0.04, 1.29), 0.21, 0.14), ((0, -0.03, 1.42), 0.22, 0.13)], segments=22, material=mat_bronze)
        _conformed_garment(cuir, bm, arm, offset=0.020, thickness=0.008)
        all_meshes.append(cuir)
        hl = arm.data.bones["hand_l"].head_local
        hr = arm.data.bones["hand_r"].head_local
        all_meshes.append(_bind_rigid(add_cyl_pbr("ShieldV5", 0.26, 0.26, 0.032, 22, (hl.x + 0.06, hl.y, hl.z), (0, math.pi / 2, 0), material=mat_bronze), arm, "hand_l"))
        all_meshes.append(_bind_rigid(add_cyl_pbr("SpearV5", 0.016, 0.014, 2.25, 10, (hr.x - 0.02, hr.y - 0.02, 1.12), material=_make_cc0_mat("Mat_SpearWood", "dark_wooden_planks")), arm, "hand_r"))
        all_meshes.append(_bind_rigid(add_cyl_pbr("SpearTipV5", 0.036, 0.004, 0.26, 10, (hr.x - 0.02, hr.y - 0.02, 2.34), material=mat_steel), arm, "hand_r"))

    elif role == "elder":
        mat_sh = _make_cc0_mat("Mat_ElderShawlV5", "linen_elder", roughness=0.82)
        all_meshes.append(_build_royal_angavastram(bm, arm, mat_sh))
        hr = arm.data.bones["hand_r"].head_local
        all_meshes.append(_bind_rigid(add_cyl_pbr("StaffV5", 0.018, 0.014, 1.55, 10, (hr.x - 0.02, hr.y - 0.02, 0.77), material=mat_wood), arm, "hand_r"))

    elif role == "merchant":
        mat_tb = _make_cc0_mat("Mat_TurbanV5", "linen_amber", roughness=0.84)
        tb = add_lathed_profile("TurbanV5", [(fore_rx * 1.12, fore_z), (fore_rx * 1.28, fore_z + 0.045), (fore_rx * 1.20, fore_z + 0.095), (fore_rx * 0.78, fore_z + 0.125)], 24, (0, fore_y_mid, 0), material=mat_tb)
        tb.scale = (1.0, head_y_ratio, 1.0)
        all_meshes.append(_bind_rigid(tb, arm, "head"))

    elif role == "farmer":
        mat_hb = _make_cc0_mat("Mat_HeadwrapV5", "linen_amber", roughness=0.86)
        hw = add_lathed_profile("HeadWrapV5", [(fore_rx * 1.12, fore_z), (fore_rx * 1.18, fore_z + 0.025), (fore_rx * 1.10, fore_z + 0.050)], 22, (0, fore_y_mid, 0), material=mat_hb)
        hw.scale = (1.0, head_y_ratio, 1.0)
        all_meshes.append(_bind_rigid(hw, arm, "head"))

    elif role == "water_carrier":
        mat_pot = _make_cc0_mat("Mat_PotV5", "clay_plaster", tint=(0.68, 0.34, 0.20, 1.0), roughness=0.72)
        pp = [(0.075, 0), (0.18, 0.14), (0.17, 0.28), (0.085, 0.37), (0.115, 0.42)]
        all_meshes.append(_bind_rigid(add_lathed_profile("CarryPotV5", pp, 18, (0, fore_y_mid * 0.5, head_top_z + 0.015), material=mat_pot), arm, "head"))

    # Add anatomical world-space animations matching Rajaraja (24 anims) & Living NPC (9 anims)!
    _add_v5_action(arm, "Idle", 48, _anim_idle_v5)
    _add_v5_action(arm, "Walk", 29, lambda a, nf: _anim_stride_v5(a, nf, 26.0, 34.0, 24.0, 0.028))
    _add_v5_action(arm, "Run", 21, lambda a, nf: _anim_stride_v5(a, nf, 44.0, 56.0, 42.0, 0.062))
    _add_v5_action(arm, "Jump", 20, _anim_jump_v5)
    _add_v5_action(arm, "Interact", 28, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["upperarm_l"], (w * 34, -28, 0))))
    _add_v5_action(arm, "Speak", 48, _anim_speak_v5)
    _add_v5_action(arm, "Listen", 48, _anim_listen_v5)
    _add_v5_action(arm, "FarmWork", 44, _anim_farm_work_v5)
    _add_v5_action(arm, "CarryHold", 29, _anim_carry_hold_v5)
    if full_anims:
        _add_v5_action(arm, "TurnL", 16, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["pelvis"], (0, 0, w * 32))))
        _add_v5_action(arm, "TurnR", 16, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["pelvis"], (0, 0, -w * 32))))
        _add_v5_action(arm, "StartMove", 12, lambda a, nf: _anim_stride_v5(a, nf, 16.0, 22.0, 14.0, 0.015))
        _add_v5_action(arm, "StopMove", 12, lambda a, nf: _anim_stride_v5(a, nf, 10.0, 12.0, 8.0, 0.010))
        _add_v5_action(arm, "LookAround", 48, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["head"], (0, 0, math.sin(w * math.pi) * 28))))
        _add_v5_action(arm, "SwordDraw", 20, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["upperarm_r"], (w * 48, 12, w * 30))))
        _add_v5_action(arm, "SwordIdle", 48, _anim_sword_idle_v5)
        _add_v5_action(arm, "SwordSheath", 20, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["upperarm_r"], ((1.0 - w) * 32, -w * 18, (1.0 - w) * 22))))
        _add_v5_action(arm, "PushCart", 29, _anim_push_cart_v5)
        _add_v5_action(arm, "Slash", 18, lambda a, nf: _anim_slash_v5(a, nf, False))
        _add_v5_action(arm, "Slash2", 18, lambda a, nf: _anim_slash_v5(a, nf, True))
        _add_v5_action(arm, "Block", 24, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["upperarm_r"], (w * 42, -10, w * 24))))
        _add_v5_action(arm, "Parry", 16, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["upperarm_r"], (w * 52, -20, -w * 16))))
        _add_v5_action(arm, "Dodge", 20, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["spine_02"], (w * 18, w * 18, 0))))
        _add_v5_action(arm, "HitReact", 15, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["spine_02"], (-w * 16, 0, 0))))
        _add_v5_action(arm, "Death", 24, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["pelvis"], (-w * 82, 0, 0))))
        _add_v5_action(arm, "Recover", 20, lambda a, nf: _anim_simple_pose(a, nf, lambda r, w: _pose_world(r, r.pose.bones["spine_02"], (16 * (1 - w), 0, 0))))

    arm.animation_data.action = bpy.data.actions.get("Idle")
    ensure_dir(str(BLEND_OUT))
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT / blend_name))
    res0 = export_glb_clean(str(MODELS_OUT / glb_name), [arm] + all_meshes, apply_modifiers=False, export_animations=True)

    # Export decimated LOD1 (~45% triangles) cleanly BEFORE Armature deformation!
    bpy.context.view_layer.update()
    for m_obj in [bm, hair_obj]:
        bpy.ops.object.select_all(action="DESELECT")
        m_obj.select_set(True)
        bpy.context.view_layer.objects.active = m_obj
        dm = m_obj.modifiers.new("DeciLOD1", "DECIMATE")
        dm.ratio = 0.48
        bpy.ops.object.modifier_move_to_index(modifier="DeciLOD1", index=0)
        bpy.ops.object.modifier_apply(modifier="DeciLOD1")
    lod1_path = MODELS_OUT / glb_name.replace(".glb", "_lod1.glb")
    export_glb_clean(str(lod1_path), [arm] + all_meshes, apply_modifiers=False, export_animations=True)
    return res0


def main():
    only_hero = "--only-hero" in sys.argv
    jobs = [
        ("RajarajaEveryday", "rajaraja_chola.glb", "rajaraja_everyday_v5.blend", "king", True),
        ("RajarajaCeremonial", "rajaraja_ceremonial.glb", "rajaraja_ceremonial_v5.blend", "king_ceremonial", True),
        ("RajarajaBattle", "rajaraja_battle.glb", "rajaraja_battle_v5.blend", "king_battle", True),
        ("CaptainVeerapandi", "chola_guard.glb", "captain_veerapandi_v5.blend", "guard", False),
        ("ElderKandan", "npc_character.glb", "elder_kandan_v5.blend", "elder", False),
        ("MerchantV5", "npc_merchant.glb", "npc_merchant_v5.blend", "merchant", False),
        ("VillagerV5", "npc_villager_a.glb", "npc_villager_v5.blend", "villager", False),
        ("FarmerV5", "npc_farmer.glb", "npc_farmer_v5.blend", "farmer", False),
        ("WaterCarrierV5", "npc_water_carrier.glb", "npc_water_carrier_v5.blend", "water_carrier", False),
    ]
    if only_hero:
        jobs = jobs[:1]
    for nm, glb, bl, role, fa in jobs:
        r = build_char_v5(nm, glb, bl, role, fa)
        print(f"  [{'OK' if r['valid'] else 'FAIL'}] {glb} (V5 LOD0): {r['triangles']} tris, {r['bytes']} bytes ({role})", flush=True)


if __name__ == "__main__":
    main()
