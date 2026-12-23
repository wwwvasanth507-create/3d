"""Shared Blender Python (bpy) utilities compatible with Blender 4.x and 5.x."""
import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix


def clear_scene():
    """Reset the Blender scene cleanly without touching user preferences."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.context.scene.world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def set_bsdf_input(bsdf, names, value):
    """Safely assign a Principled BSDF socket across Blender 4.x/5.x versions."""
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return True
    return False


def make_pbr_material(
    name,
    base_color=(0.7, 0.7, 0.7, 1.0),
    metallic=0.0,
    roughness=0.5,
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
    albedo_tex=None,
    roughness_tex=None,
    uv_scale=(1.0, 1.0),
):
    """Create a glTF-friendly Principled BSDF material with optional embedded PNG textures."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf_input(bsdf, "Base Color", base_color)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Alpha", alpha)

    if alpha < 0.999:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if emission_color is not None and emission_strength > 0.0:
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], emission_color)
        set_bsdf_input(bsdf, "Emission Strength", emission_strength)

    mapping = None
    if albedo_tex or roughness_tex:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-700, 0)
        mapping = nodes.new("ShaderNodeMapping")
        mapping.location = (-500, 0)
        mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    if albedo_tex and os.path.isfile(albedo_tex):
        img = bpy.data.images.load(albedo_tex, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        tex_node = nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        tex_node.location = (-220, 180)
        links.new(mapping.outputs["Vector"], tex_node.inputs["Vector"])
        links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if roughness_tex and os.path.isfile(roughness_tex):
        img_r = bpy.data.images.load(roughness_tex, check_existing=True)
        img_r.colorspace_settings.name = "Non-Color"
        tex_r = nodes.new("ShaderNodeTexImage")
        tex_r.image = img_r
        tex_r.location = (-220, -140)
        links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
        links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def assign_box_uvs(obj, scale=1.0):
    """Assign clean world-space triplanar/box UVs so tiled PBR textures look crisp."""
    if obj.type != "MESH" or not obj.data.polygons:
        return
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv_layer[li].uv = (v.x * scale, v.y * scale)
            elif ax >= ay and ax >= az:
                uv_layer[li].uv = (v.y * scale, v.z * scale)
            else:
                uv_layer[li].uv = (v.x * scale, v.z * scale)


def smooth_shade(obj, angle_deg=None):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = True


def flat_shade(obj):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = False


def add_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0), material=None, bevel=0.0, uv_scale=0.35):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    if uv_scale is not None:
        assign_box_uvs(obj, scale=uv_scale)
    if material:
        obj.data.materials.append(material)
    return obj


def add_cylinder(name, radius_bottom, radius_top, depth, segments=16, location=(0, 0, 0), rotation=(0, 0, 0), material=None, smooth=True, uv_scale=0.5):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    if smooth:
        smooth_shade(obj)
    assign_box_uvs(obj, scale=uv_scale)
    if material:
        obj.data.materials.append(material)
    return obj


def add_uv_sphere(name, radius, segments=16, ring_count=10, location=(0, 0, 0), scale=(1, 1, 1), material=None, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=ring_count, radius=radius)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.scale = scale
    if smooth:
        smooth_shade(obj)
    assign_box_uvs(obj, scale=0.8)
    if material:
        obj.data.materials.append(material)
    return obj


def apply_transforms(objs, loc=False, rot=True, scale=True):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.transform_apply(location=loc, rotation=rot, scale=scale)


def join_objects(objs, name):
    """Join a list of mesh objects into a single named mesh object."""
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = name
    result.data.name = name + "_Mesh"
    return result


def compute_stats(objs):
    total_verts = 0
    total_tris = 0
    min_co = Vector((1e9, 1e9, 1e9))
    max_co = Vector((-1e9, -1e9, -1e9))
    has_mesh = False
    for o in objs:
        if o.type != "MESH":
            continue
        has_mesh = True
        mesh = o.data
        total_verts += len(mesh.vertices)
        total_tris += sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_co.x = min(min_co.x, wc.x)
            min_co.y = min(min_co.y, wc.y)
            min_co.z = min(min_co.z, wc.z)
            max_co.x = max(max_co.x, wc.x)
            max_co.y = max(max_co.y, wc.y)
            max_co.z = max(max_co.z, wc.z)
    if not has_mesh:
        return {"vertices": 0, "triangles": 0, "bbox_size": [0, 0, 0], "bbox_min": [0, 0, 0]}
    size = max_co - min_co
    return {
        "vertices": total_verts,
        "triangles": total_tris,
        "bbox_size": [round(size.x, 3), round(size.y, 3), round(size.z, 3)],
        "bbox_min": [round(min_co.x, 3), round(min_co.y, 3), round(min_co.z, 3)],
    }


def export_glb(filepath, objects=None, apply_modifiers=True, export_animations=False):
    """Export scene or selected objects to binary glTF (.glb) compatible with Godot 4."""
    ensure_dir(os.path.dirname(filepath))
    use_selection = objects is not None
    if use_selection:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]

    kwargs = dict(
        filepath=filepath,
        export_format="GLB",
        use_selection=use_selection,
        export_yup=True,
        export_apply=apply_modifiers,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=export_animations,
    )
    # Filter only supported kwargs for cross-version Blender 4.x/5.x safety
    op_props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    filtered = {k: v for k, v in kwargs.items() if k in op_props}
    if export_animations and "export_animation_mode" in op_props:
        filtered["export_animation_mode"] = "ACTIONS"
    bpy.ops.export_scene.gltf(**filtered)

    size_bytes = os.path.getsize(filepath) if os.path.isfile(filepath) else 0
    stats = compute_stats(objects if objects is not None else list(bpy.data.objects))
    stats["file"] = os.path.basename(filepath)
    stats["path"] = filepath
    stats["bytes"] = size_bytes
    stats["valid"] = size_bytes > 512 and stats["triangles"] > 0
    return stats


def write_manifest(manifest_path, entries):
    ensure_dir(os.path.dirname(manifest_path))
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
