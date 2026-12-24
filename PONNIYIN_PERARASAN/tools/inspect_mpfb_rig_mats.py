import bpy
from bl_ext.blender_org.mpfb.services import HumanService, AssetService, MaterialService, TargetService

bpy.ops.wm.read_factory_settings(use_empty=True)
mac = TargetService.get_default_macro_info_dict()
mac["gender"] = 1.0
mac["muscle"] = 0.78
mac["weight"] = 0.42
mac["age"] = 0.52
mac["height"] = 0.62
mac["race"] = {"asian": 0.56, "caucasian": 0.20, "african": 0.24}
bm = HumanService.create_human(macro_detail_dict=mac)
arm = HumanService.add_builtin_rig(bm, "game_engine")

eyes = AssetService.get_asset_list("eyes")
brows = AssetService.get_asset_list("eyebrows")
lashes = AssetService.get_asset_list("eyelashes")
hair = AssetService.get_asset_list("hair")
eye_obj = HumanService.add_mhclo_asset(eyes["High-poly"]["full_path"], bm, "Eyes")
brow_obj = HumanService.add_mhclo_asset(brows["Eyebrow004"]["full_path"], bm, "Eyebrows")
lash_obj = HumanService.add_mhclo_asset(lashes["Eyelashes01"]["full_path"], bm, "Eyelashes")
hair_obj = HumanService.add_mhclo_asset(hair["Ponytail01"]["full_path"], bm, "Hair")

for nm, obj in [("EYES", eye_obj), ("BROW", brow_obj), ("LASH", lash_obj), ("HAIR", hair_obj)]:
    print(f"OBJ {nm}: verts={len(obj.data.vertices)} polys={len(obj.data.polygons)} vgroups={len(obj.vertex_groups)} mats={[m.name for m in obj.data.materials]}")
    for m in obj.data.materials:
        if m and m.node_tree:
            imgs = [n.image.filepath for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
            print(f"  MAT {m.name} nodes={[(n.type, n.name) for n in m.node_tree.nodes]} imgs={imgs}")

print("HAND_R_WORLD:", arm.matrix_world @ arm.data.bones["hand_r"].head_local, "tail:", arm.matrix_world @ arm.data.bones["hand_r"].tail_local)
print("HEAD_WORLD:", arm.matrix_world @ arm.data.bones["head"].head_local, "tail:", arm.matrix_world @ arm.data.bones["head"].tail_local)
print("PELVIS_WORLD:", arm.matrix_world @ arm.data.bones["pelvis"].head_local)
for bn in ("pelvis", "spine_01", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "thigh_r", "calf_r", "foot_r", "head"):
    b = arm.data.bones[bn]
    print(f"BONE {bn:12s}: head=({b.head_local.x:.3f},{b.head_local.y:.3f},{b.head_local.z:.3f}) y_axis={tuple(round(v,2) for v in b.matrix_local.to_3x3().col[1])} x_axis={tuple(round(v,2) for v in b.matrix_local.to_3x3().col[0])}")
