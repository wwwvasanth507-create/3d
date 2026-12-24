"""Shared PBR material & anatomical mesh helpers for Ponniyin Perarasan V1 (Blender 5.3.1)."""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds.new("World")


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p


def get_pbr_dir():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "godot", "assets", "textures", "pbr"))


def _set_input(node, names, val):
    if isinstance(names, str):
        names = [names]
    for nm in names:
        if nm in node.inputs:
            node.inputs[nm].default_value = val
            return True
    return False


def make_pbr_tex_mat(
    name,
    tex_set_name=None,
    base_color=(0.6, 0.6, 0.6, 1.0),
    tint_color=None,
    metallic=0.0,
    roughness=0.65,
    normal_strength=1.0,
    uv_scale=(1.0, 1.0),
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
    coat_weight=0.0,
):
    """Create a glTF-exportable Principled BSDF material backed by our 1024px albedo/normal/roughness PNGs."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_input(bsdf, "Base Color", base_color)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Alpha", alpha)
    if coat_weight > 0.0:
        _set_input(bsdf, ["Coat Weight", "Clearcoat"], coat_weight)
    if emission_color is not None and emission_strength > 0.0:
        _set_input(bsdf, ["Emission Color", "Emission"], emission_color)
        _set_input(bsdf, "Emission Strength", emission_strength)

    if tex_set_name:
        pbr_dir = get_pbr_dir()
        alb_p = os.path.join(pbr_dir, f"{tex_set_name}_albedo.png")
        nrm_p = os.path.join(pbr_dir, f"{tex_set_name}_normal.png")
        rgh_p = os.path.join(pbr_dir, f"{tex_set_name}_roughness.png")

        tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-860, 0)
        mp = nodes.new("ShaderNodeMapping"); mp.location = (-660, 0)
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        links.new(tc.outputs["UV"], mp.inputs["Vector"])

        if os.path.isfile(alb_p):
            img_a = bpy.data.images.load(alb_p, check_existing=True)
            img_a.colorspace_settings.name = "sRGB"
            tex_a = nodes.new("ShaderNodeTexImage"); tex_a.image = img_a; tex_a.location = (-380, 240)
            links.new(mp.outputs["Vector"], tex_a.inputs["Vector"])
            if tint_color is not None:
                mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.inputs["B"].default_value = tint_color
                mix.location = (-60, 240)
                links.new(tex_a.outputs["Color"], mix.inputs["A"])
                links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
            else:
                links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        if os.path.isfile(rgh_p):
            img_r = bpy.data.images.load(rgh_p, check_existing=True)
            img_r.colorspace_settings.name = "Non-Color"
            tex_r = nodes.new("ShaderNodeTexImage"); tex_r.image = img_r; tex_r.location = (-380, -40)
            links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
            links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

        if os.path.isfile(nrm_p):
            img_n = bpy.data.images.load(nrm_p, check_existing=True)
            img_n.colorspace_settings.name = "Non-Color"
            tex_n = nodes.new("ShaderNodeTexImage"); tex_n.image = img_n; tex_n.location = (-380, -340)
            links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
            nmap = nodes.new("ShaderNodeNormalMap"); nmap.location = (-60, -300)
            nmap.inputs["Strength"].default_value = normal_strength
            links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def assign_box_uvs(obj, scale=0.45):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv[li].uv = (v.x * scale, v.y * scale)
            elif ax >= ay and ax >= az:
                uv[li].uv = (v.y * scale, v.z * scale)
            else:
                uv[li].uv = (v.x * scale, v.z * scale)


def assign_planar_y_uvs(obj):
    """Map object front face (-Y facing) cleanly across [0..1] UV for inscription plaques."""
    mesh = obj.data
    xs = [v.co.x for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    dx = max(max_x - min_x, 1e-4)
    dz = max(max_z - min_z, 1e-4)
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv[li].uv = ((v.x - min_x) / dx, (v.z - min_z) / dz)


def smooth_obj(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_lofted_tube(name, rings_spec, segments=16, cap_ends=True, material=None, smooth=True, uv_scale_v=1.0, fold_amp=0.0, fold_freq=8):
    """Create a smooth organic lofted anatomical mesh from [(center_xyz, rx, ry, rot_z_optional), ...]."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    n_rings = len(rings_spec)
    for ri, spec in enumerate(rings_spec):
        cx, cy, cz = spec[0]
        rx, ry = spec[1], spec[2]
        ring = []
        for si in range(segments):
            ang = si * (2.0 * math.pi / segments)
            fold = 1.0 + (fold_amp * math.sin(ang * fold_freq + ri * 0.5) if fold_amp > 0.0 else 0.0)
            vx = cx + math.cos(ang) * rx * fold
            vy = cy + math.sin(ang) * ry * fold
            ring.append(bm.verts.new((vx, vy, cz)))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for ri in range(n_rings - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        v0 = (ri / max(1, n_rings - 1)) * uv_scale_v
        v1 = ((ri + 1) / max(1, n_rings - 1)) * uv_scale_v
        for si in range(segments):
            ns = (si + 1) % segments
            u0 = si / float(segments)
            u1 = (si + 1) / float(segments)
            f = bm.faces.new((r0[si], r0[ns], r1[ns], r1[si]))
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    if cap_ends and segments >= 3:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        smooth_obj(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def add_lathed_profile(name, profile_rz, segments=20, location=(0, 0, 0), material=None, smooth=True):
    """Revolve a [(radius, z), ...] profile around Z for crowns, lamps, pots, pillars, kalasams."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        ring = []
        for si in range(segments):
            ang = si * (2.0 * math.pi / segments)
            ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z)))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    nr = len(rings)
    for ri in range(nr - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        v0 = ri / max(1, nr - 1)
        v1 = (ri + 1) / max(1, nr - 1)
        for si in range(segments):
            ns = (si + 1) % segments
            f = bm.faces.new((r0[si], r0[ns], r1[ns], r1[si]))
            f.loops[0][uv_layer].uv = (si / float(segments), v0)
            f.loops[1][uv_layer].uv = ((si + 1) / float(segments), v0)
            f.loops[2][uv_layer].uv = ((si + 1) / float(segments), v1)
            f.loops[3][uv_layer].uv = (si / float(segments), v1)

    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    if smooth:
        smooth_obj(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def add_box_pbr(name, size, location=(0, 0, 0), rotation=(0, 0, 0), material=None, bevel=0.0, uv_scale=0.35):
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
    assign_box_uvs(obj, scale=uv_scale)
    if material:
        obj.data.materials.append(material)
    return obj


def add_cyl_pbr(name, r1, r2, depth, segments=16, location=(0, 0, 0), rotation=(0, 0, 0), material=None, smooth=True, uv_scale=0.5):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    obj.rotation_euler = rotation
    if smooth:
        smooth_obj(obj)
    assign_box_uvs(obj, scale=uv_scale)
    if material:
        obj.data.materials.append(material)
    return obj


def add_sphere_pbr(name, radius, segs=18, rings=12, location=(0, 0, 0), scale=(1, 1, 1), material=None, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    obj.scale = scale
    if smooth:
        smooth_obj(obj)
    assign_box_uvs(obj, scale=0.8)
    if material:
        obj.data.materials.append(material)
    return obj


def apply_and_join(objs, name):
    meshes = [o for o in objs if o.type == "MESH"]
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    res = bpy.context.view_layer.objects.active
    res.name = name
    res.data.name = name + "_Mesh"
    return res


def export_glb_clean(filepath, objects, apply_modifiers=True, export_animations=False):
    ensure_dir(os.path.dirname(filepath))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    kwargs = dict(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=apply_modifiers,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_animations=export_animations,
    )
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    filtered = {k: v for k, v in kwargs.items() if k in props}
    if export_animations and "export_animation_mode" in props:
        filtered["export_animation_mode"] = "ACTIONS"
    bpy.ops.export_scene.gltf(**filtered)

    verts = 0
    tris = 0
    for o in objects:
        if o.type == "MESH":
            verts += len(o.data.vertices)
            tris += sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)
    sz = os.path.getsize(filepath) if os.path.isfile(filepath) else 0
    return {"file": os.path.basename(filepath), "vertices": verts, "triangles": tris, "bytes": sz, "valid": sz > 512 and tris > 0}
