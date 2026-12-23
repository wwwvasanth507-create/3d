"""Generate original Meridian GT Coupe vehicle chassis & wheel assets for Godot VehicleBody3D."""
import math
import os
import bpy
import bmesh
from mathutils import Matrix
from common_utils import (
    clear_scene,
    make_pbr_material,
    add_box,
    add_cylinder,
    apply_transforms,
    join_objects,
    assign_box_uvs,
    smooth_shade,
    export_glb,
    ensure_dir,
)


def _create_profile_body(name, material):
    """Create a sculpted aerodynamic coupe body shell along Blender -Y (Godot +Z forward)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    # Cross-section stations: (y_pos, half_width_bottom, half_width_top, z_bottom, z_belt, z_roof)
    # Front is -Y (maps to Godot +Z), Rear is +Y (maps to Godot -Z)
    stations = [
        (-2.28, 0.80, 0.68, 0.24, 0.60, 0.62),  # Front bumper tip
        (-2.05, 0.92, 0.84, 0.22, 0.68, 0.72),  # Front nose
        (-1.35, 0.96, 0.88, 0.22, 0.76, 0.80),  # Front hood/fender
        (-0.82, 0.96, 0.86, 0.22, 0.82, 0.86),  # Windshield base
        (-0.22, 0.95, 0.73, 0.22, 0.84, 1.24),  # A-pillar roof front
        (0.58,  0.96, 0.73, 0.22, 0.86, 1.25),  # B/C roof peak
        (1.22,  0.97, 0.82, 0.23, 0.88, 0.92),  # Rear deck base
        (1.98,  0.93, 0.84, 0.26, 0.86, 0.88),  # Rear fender
        (2.22,  0.84, 0.74, 0.30, 0.82, 0.84),  # Rear tail
    ]

    rings = []
    for y, wb, wt, zb, zm, zr in stations:
        # 6-vertex symmetric cross section loop
        pts = [
            (-wb, y, zb),
            (wb, y, zb),
            (wb, y, zm),
            (wt, y, zr),
            (-wt, y, zr),
            (-wb, y, zm),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        n = len(r0)
        for j in range(n):
            nj = (j + 1) % n
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))

    # Cap front & rear
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.045, segments=2, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()

    smooth_shade(obj)
    assign_box_uvs(obj, 0.5)
    obj.data.materials.append(material)
    return obj


def _build_wheel_mesh(name_prefix="Wheel"):
    mat_tire = make_pbr_material("Mat_Tire", base_color=(0.06, 0.06, 0.07, 1.0), roughness=0.88)
    mat_rim = make_pbr_material("Mat_RimAlloy", base_color=(0.76, 0.79, 0.83, 1.0), metallic=0.92, roughness=0.22)
    mat_disc = make_pbr_material("Mat_BrakeDisc", base_color=(0.35, 0.36, 0.38, 1.0), metallic=0.8, roughness=0.35)

    parts = []
    # Axis along X (left-right axle)
    parts.append(add_cylinder(f"{name_prefix}_Tire", 0.34, 0.34, 0.25, 22, (0, 0, 0), (0, math.pi / 2, 0), material=mat_tire))
    parts.append(add_cylinder(f"{name_prefix}_Rim", 0.23, 0.23, 0.27, 16, (0, 0, 0), (0, math.pi / 2, 0), material=mat_rim))
    parts.append(add_cylinder(f"{name_prefix}_Hub", 0.09, 0.09, 0.29, 10, (0, 0, 0), (0, math.pi / 2, 0), material=mat_disc))
    for i in range(5):
        ang = i * (2.0 * math.pi / 5.0)
        parts.append(add_box(f"{name_prefix}_Spoke{i}", (0.28, 0.045, 0.36), (0, 0, 0), (ang, 0, 0), material=mat_rim))
    apply_transforms(parts)
    return join_objects(parts, name_prefix)


def generate_vehicle_assets(models_dir, blend_dir):
    results = {}
    ensure_dir(blend_dir)

    # 1. Car Chassis (wheel-less for Godot VehicleBody3D + VehicleWheel3D)
    clear_scene()
    mat_paint = make_pbr_material("Mat_CarPaint", base_color=(0.72, 0.11, 0.12, 1.0), metallic=0.78, roughness=0.18)
    mat_glass = make_pbr_material("Mat_CarGlass", base_color=(0.05, 0.08, 0.12, 1.0), metallic=0.45, roughness=0.08)
    mat_trim = make_pbr_material("Mat_CarTrim", base_color=(0.08, 0.09, 0.10, 1.0), metallic=0.35, roughness=0.42)
    mat_head = make_pbr_material("Mat_Headlight", base_color=(0.98, 0.98, 1.0, 1.0), emission_color=(1.0, 0.96, 0.85, 1.0), emission_strength=4.0, roughness=0.1)
    mat_tail = make_pbr_material("Mat_Taillight", base_color=(0.9, 0.08, 0.08, 1.0), emission_color=(1.0, 0.1, 0.08, 1.0), emission_strength=3.5, roughness=0.15)
    mat_exhaust = make_pbr_material("Mat_Exhaust", base_color=(0.68, 0.70, 0.74, 1.0), metallic=0.95, roughness=0.22)

    parts = []
    parts.append(_create_profile_body("BodyShell", mat_paint))
    # Cabin glazing band
    parts.append(add_box("Windshield", (1.42, 0.78, 0.34), (0, -0.50, 1.04), (0.58, 0, 0), material=mat_glass, bevel=0.02))
    parts.append(add_box("RearGlass", (1.36, 0.68, 0.30), (0, 0.90, 1.05), (-0.52, 0, 0), material=mat_glass, bevel=0.02))
    parts.append(add_box("SideGlass", (1.56, 0.92, 0.30), (0, 0.18, 1.04), material=mat_glass, bevel=0.02))
    # Front splitter, grille, rear diffuser
    parts.append(add_box("FrontSplitter", (1.84, 0.42, 0.07), (0, -2.14, 0.24), material=mat_trim, bevel=0.02))
    parts.append(add_box("Grille", (1.10, 0.10, 0.22), (0, -2.26, 0.40), material=mat_trim, bevel=0.02))
    parts.append(add_box("RearDiffuser", (1.68, 0.22, 0.18), (0, 2.18, 0.32), material=mat_trim, bevel=0.02))
    # Side skirts & mirrors
    for sx in (-0.98, 0.98):
        parts.append(add_box(f"SideSkirt_{sx}", (0.10, 2.20, 0.10), (sx, 0.02, 0.26), material=mat_trim, bevel=0.015))
        parts.append(add_box(f"Mirror_{sx}", (0.24, 0.14, 0.10), (sx * 0.95, -0.58, 0.91), material=mat_paint, bevel=0.02))
    # Rear ducktail spoiler
    parts.append(add_box("SpoilerWing", (1.72, 0.28, 0.06), (0, 2.02, 1.02), (0.15, 0, 0), material=mat_trim, bevel=0.015))
    for sx in (-0.56, 0.56):
        parts.append(add_box(f"SpoilerStrut_{sx}", (0.06, 0.18, 0.16), (sx, 2.02, 0.92), material=mat_trim))
    # Headlights & taillights
    for sx in (-0.64, 0.64):
        parts.append(add_box(f"Headlight_{sx}", (0.34, 0.12, 0.12), (sx, -2.18, 0.60), (0, 0, 0.18 if sx > 0 else -0.18), material=mat_head, bevel=0.02))
        parts.append(add_box(f"Taillight_{sx}", (0.42, 0.08, 0.11), (sx, 2.20, 0.72), material=mat_tail, bevel=0.015))
    # Exhaust tips
    for sx in (-0.42, 0.42):
        parts.append(add_cylinder(f"Exhaust_{sx}", 0.055, 0.055, 0.22, 12, (sx, 2.24, 0.31), (math.pi / 2, 0, 0), material=mat_exhaust))

    # Note: Shift chassis up slightly so wheel centers sit at z=0.34 above ground
    apply_transforms(parts)
    chassis = join_objects(parts, "CarChassis")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "sports_coupe_chassis.blend"))
    results["car_chassis"] = export_glb(os.path.join(models_dir, "car_chassis.glb"), [chassis])

    # 2. Standalone Wheel (centered at origin, axle along X, radius 0.34m)
    clear_scene()
    wheel = _build_wheel_mesh("CarWheel")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "sports_coupe_wheel.blend"))
    results["car_wheel"] = export_glb(os.path.join(models_dir, "car_wheel.glb"), [wheel])

    return results
