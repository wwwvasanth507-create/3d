"""Generate modular realistic environment assets (buildings, houses, trees, props)."""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix
from common_utils import (
    clear_scene,
    make_pbr_material,
    add_box,
    add_cylinder,
    add_uv_sphere,
    apply_transforms,
    join_objects,
    assign_box_uvs,
    smooth_shade,
    export_glb,
    ensure_dir,
)


def _save_blend(path):
    ensure_dir(os.path.dirname(path))
    bpy.ops.wm.save_as_mainfile(filepath=path)


def build_tower_a(tex, out_glb, blend_dir):
    """Modern 6-story glass & concrete commercial tower."""
    clear_scene()
    mat_facade = make_pbr_material("Mat_GlassFacade", albedo_tex=tex["facade_glass"], roughness=0.22, metallic=0.25, uv_scale=(0.35, 0.35))
    mat_concrete = make_pbr_material("Mat_Concrete", albedo_tex=tex["concrete_albedo"], roughness_tex=tex["concrete_rough"], uv_scale=(0.25, 0.25))
    mat_dark = make_pbr_material("Mat_DarkMetal", base_color=(0.12, 0.14, 0.16, 1.0), metallic=0.75, roughness=0.35)
    mat_lobby = make_pbr_material("Mat_LobbyGlass", base_color=(0.14, 0.24, 0.32, 1.0), metallic=0.4, roughness=0.12)

    parts = []
    # Ground lobby plinth
    parts.append(add_box("Plinth", (14.4, 14.4, 4.4), (0, 0, 2.2), material=mat_concrete, bevel=0.05, uv_scale=0.18))
    parts.append(add_box("LobbyGlass", (12.8, 12.8, 3.6), (0, 0, 1.85), material=mat_lobby, uv_scale=0.25))
    # Awning canopy
    parts.append(add_box("Canopy", (15.4, 15.4, 0.32), (0, 0, 4.55), material=mat_dark, bevel=0.04))
    # Main tower shaft (24m total)
    parts.append(add_box("Shaft", (13.4, 13.4, 18.0), (0, 0, 13.7), material=mat_facade, bevel=0.04, uv_scale=0.18))
    # Structural corner pilasters
    for sx in (-6.75, 6.75):
        for sy in (-6.75, 6.75):
            parts.append(add_box(f"Pilaster_{sx}_{sy}", (0.8, 0.8, 22.8), (sx, sy, 11.4), material=mat_concrete, bevel=0.04))
    # Horizontal cornice bands
    for z in (10.5, 16.5, 22.8):
        parts.append(add_box(f"Band_{z}", (14.1, 14.1, 0.45), (0, 0, z), material=mat_concrete, bevel=0.03))
    # Parapet walls
    parts.append(add_box("ParapetN", (14.1, 0.5, 1.1), (0, 6.8, 23.55), material=mat_concrete))
    parts.append(add_box("ParapetS", (14.1, 0.5, 1.1), (0, -6.8, 23.55), material=mat_concrete))
    parts.append(add_box("ParapetE", (0.5, 14.1, 1.1), (6.8, 0, 23.55), material=mat_concrete))
    parts.append(add_box("ParapetW", (0.5, 14.1, 1.1), (-6.8, 0, 23.55), material=mat_concrete))
    # Rooftop mechanical penthouse & HVAC
    parts.append(add_box("Penthouse", (5.2, 4.2, 2.8), (-2.2, 1.8, 24.4), material=mat_concrete, bevel=0.05))
    parts.append(add_box("HVAC1", (2.4, 1.8, 1.2), (3.4, -2.5, 23.6), material=mat_dark, bevel=0.04))
    parts.append(add_box("HVAC2", (2.0, 1.4, 1.0), (3.2, 2.4, 23.5), material=mat_dark, bevel=0.04))

    apply_transforms(parts)
    merged = join_objects(parts, "BuildingTowerA")
    _save_blend(os.path.join(blend_dir, "building_tower_a.blend"))
    return export_glb(out_glb, [merged])


def build_tower_b(tex, out_glb, blend_dir):
    """Warm 4-story mid-rise urban apartment/office block."""
    clear_scene()
    mat_warm = make_pbr_material("Mat_WarmFacade", albedo_tex=tex["facade_warm"], roughness=0.72, uv_scale=(0.35, 0.35))
    mat_concrete = make_pbr_material("Mat_Concrete", albedo_tex=tex["concrete_albedo"], roughness_tex=tex["concrete_rough"], uv_scale=(0.25, 0.25))
    mat_trim = make_pbr_material("Mat_Trim", base_color=(0.22, 0.20, 0.19, 1.0), roughness=0.6)
    mat_shop = make_pbr_material("Mat_ShopAwning", base_color=(0.18, 0.34, 0.28, 1.0), roughness=0.65)

    parts = []
    parts.append(add_box("Base", (12.6, 10.6, 3.8), (0, 0, 1.9), material=mat_concrete, bevel=0.04))
    parts.append(add_box("AwningFront", (11.8, 1.8, 0.28), (0, -6.0, 3.4), rotation=(0.18, 0, 0), material=mat_shop))
    parts.append(add_box("MainBody", (12.2, 10.2, 11.4), (0, 0, 9.5), material=mat_warm, bevel=0.03, uv_scale=0.18))
    parts.append(add_box("RoofCap", (13.0, 11.0, 0.65), (0, 0, 15.5), material=mat_concrete, bevel=0.05))
    parts.append(add_box("Skylight", (4.0, 3.0, 0.7), (0.8, 0.5, 16.1), material=mat_trim, bevel=0.04))
    # Front balconies
    for z in (6.5, 10.3, 14.0):
        for x in (-3.2, 3.2):
            parts.append(add_box(f"BalcSlab_{x}_{z}", (2.6, 1.2, 0.18), (x, -5.55, z), material=mat_concrete))
            parts.append(add_box(f"BalcRail_{x}_{z}", (2.6, 0.12, 0.85), (x, -6.08, z + 0.45), material=mat_trim))

    apply_transforms(parts)
    merged = join_objects(parts, "BuildingTowerB")
    _save_blend(os.path.join(blend_dir, "building_tower_b.blend"))
    return export_glb(out_glb, [merged])


def build_village_house(tex, out_glb, blend_dir):
    """Hillside residential house with pitched roof, porch pillars, chimney, windows."""
    clear_scene()
    mat_wall = make_pbr_material("Mat_HouseWall", base_color=(0.79, 0.74, 0.66, 1.0), roughness=0.78)
    mat_roof = make_pbr_material("Mat_RoofTile", base_color=(0.44, 0.21, 0.16, 1.0), roughness=0.68)
    mat_wood = make_pbr_material("Mat_WoodTrim", base_color=(0.28, 0.18, 0.11, 1.0), roughness=0.62)
    mat_win = make_pbr_material("Mat_Window", base_color=(0.14, 0.21, 0.28, 1.0), metallic=0.25, roughness=0.14)
    mat_stone = make_pbr_material("Mat_Foundation", albedo_tex=tex["concrete_albedo"], roughness=0.88, uv_scale=(0.4, 0.4))

    parts = []
    # Foundation + front porch deck
    parts.append(add_box("Foundation", (9.2, 7.6, 0.6), (0, 0, 0.3), material=mat_stone))
    parts.append(add_box("Porch", (9.2, 2.2, 0.45), (0, -4.8, 0.225), material=mat_stone))
    # Walls
    parts.append(add_box("Walls", (8.8, 7.2, 4.0), (0, 0, 2.6), material=mat_wall, bevel=0.03))
    # Pitched gable roof
    mesh = bpy.data.meshes.new("Roof_Mesh")
    roof = bpy.data.objects.new("Roof", mesh)
    bpy.context.collection.objects.link(roof)
    bm = bmesh.new()
    rx, ry, z0, z1 = 5.1, 4.4, 4.5, 7.1
    v0 = bm.verts.new((-rx, -ry, z0))
    v1 = bm.verts.new((rx, -ry, z0))
    v2 = bm.verts.new((rx, ry, z0))
    v3 = bm.verts.new((-rx, ry, z0))
    v4 = bm.verts.new((-rx, 0.0, z1))
    v5 = bm.verts.new((rx, 0.0, z1))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))
    bm.to_mesh(mesh)
    bm.free()
    assign_box_uvs(roof, 0.35)
    roof.data.materials.append(mat_roof)
    parts.append(roof)
    # Porch overhang + pillars
    parts.append(add_box("PorchRoof", (9.1, 2.5, 0.22), (0, -4.75, 3.2), rotation=(0.14, 0, 0), material=mat_roof))
    for px in (-4.1, -1.5, 1.5, 4.1):
        parts.append(add_box(f"Pillar_{px}", (0.24, 0.24, 2.8), (px, -5.6, 1.8), material=mat_wood))
    # Door & windows
    parts.append(add_box("Door", (1.2, 0.16, 2.2), (0, -3.65, 1.7), material=mat_wood))
    for wx in (-2.7, 2.7):
        parts.append(add_box(f"WinF_{wx}", (1.5, 0.15, 1.3), (wx, -3.65, 2.35), material=mat_win))
        parts.append(add_box(f"WinB_{wx}", (1.5, 0.15, 1.3), (wx, 3.65, 2.35), material=mat_win))
    for wy in (-1.6, 1.6):
        parts.append(add_box(f"WinE_{wy}", (0.15, 1.4, 1.3), (4.45, wy, 2.35), material=mat_win))
        parts.append(add_box(f"WinW_{wy}", (0.15, 1.4, 1.3), (-4.45, wy, 2.35), material=mat_win))
    # Chimney
    parts.append(add_box("Chimney", (0.9, 0.9, 2.6), (2.8, 1.8, 6.7), material=mat_stone, bevel=0.03))

    apply_transforms(parts)
    merged = join_objects(parts, "VillageHouse")
    _save_blend(os.path.join(blend_dir, "building_village_house.blend"))
    return export_glb(out_glb, [merged])


def build_streetlight(out_glb, blend_dir):
    clear_scene()
    mat_pole = make_pbr_material("Mat_PoleMetal", base_color=(0.18, 0.20, 0.22, 1.0), metallic=0.82, roughness=0.32)
    mat_bulb = make_pbr_material("Mat_LampLens", base_color=(1.0, 0.92, 0.75, 1.0), emission_color=(1.0, 0.88, 0.62, 1.0), emission_strength=4.5, roughness=0.1)

    parts = []
    parts.append(add_cylinder("Base", 0.26, 0.18, 0.8, 12, (0, 0, 0.4), material=mat_pole))
    parts.append(add_cylinder("Pole", 0.12, 0.08, 6.4, 12, (0, 0, 3.9), material=mat_pole))
    parts.append(add_box("Arm", (0.14, 1.8, 0.12), (0, -0.85, 7.05), material=mat_pole, bevel=0.02))
    parts.append(add_box("Hood", (0.42, 0.78, 0.14), (0, -1.65, 7.0), material=mat_pole, bevel=0.02))
    parts.append(add_box("Bulb", (0.30, 0.56, 0.08), (0, -1.65, 6.91), material=mat_bulb))

    apply_transforms(parts)
    merged = join_objects(parts, "Streetlight")
    _save_blend(os.path.join(blend_dir, "streetlight.blend"))
    return export_glb(out_glb, [merged])


def build_pine_tree(tex, out_glb, blend_dir):
    clear_scene()
    mat_bark = make_pbr_material("Mat_PineBark", albedo_tex=tex["bark_albedo"], roughness=0.92, uv_scale=(1.2, 1.2))
    mat_needles_a = make_pbr_material("Mat_PineNeedlesA", base_color=(0.10, 0.24, 0.11, 1.0), roughness=0.82)
    mat_needles_b = make_pbr_material("Mat_PineNeedlesB", base_color=(0.13, 0.29, 0.13, 1.0), roughness=0.80)

    parts = []
    parts.append(add_cylinder("Trunk", 0.34, 0.11, 6.8, 10, (0, 0, 3.4), material=mat_bark))
    rng = random.Random(77)
    tiers = [
        (2.8, 2.55, 2.6, mat_needles_a),
        (4.2, 2.15, 2.4, mat_needles_b),
        (5.5, 1.72, 2.2, mat_needles_a),
        (6.7, 1.28, 2.0, mat_needles_b),
        (7.8, 0.80, 1.8, mat_needles_a),
    ]
    for i, (z, rad, h, mat) in enumerate(tiers):
        c = add_cylinder(f"Tier_{i}", rad, 0.06, h, 9, (0, 0, z), rotation=(0, 0, rng.uniform(0, math.pi)), material=mat, smooth=False)
        # Organic vertex wobble
        for v in c.data.vertices:
            if v.co.z < 0:
                ang = math.atan2(v.co.y, v.co.x)
                v.co.x *= 1.0 + 0.14 * math.sin(ang * 3.0 + i)
                v.co.y *= 1.0 + 0.14 * math.cos(ang * 2.0 - i)
                v.co.z += rng.uniform(-0.18, 0.08)
        parts.append(c)

    apply_transforms(parts)
    merged = join_objects(parts, "TreePine")
    _save_blend(os.path.join(blend_dir, "tree_pine.blend"))
    return export_glb(out_glb, [merged])


def build_broadleaf_tree(tex, out_glb, blend_dir):
    clear_scene()
    mat_bark = make_pbr_material("Mat_OakBark", albedo_tex=tex["bark_albedo"], roughness=0.90, uv_scale=(1.0, 1.0))
    mat_leaf_a = make_pbr_material("Mat_LeafA", base_color=(0.18, 0.36, 0.12, 1.0), roughness=0.76)
    mat_leaf_b = make_pbr_material("Mat_LeafB", base_color=(0.24, 0.42, 0.14, 1.0), roughness=0.74)

    parts = []
    parts.append(add_cylinder("Trunk", 0.38, 0.22, 4.2, 10, (0, 0, 2.1), material=mat_bark))
    parts.append(add_cylinder("Branch1", 0.16, 0.08, 2.0, 7, (0.65, 0.2, 4.2), rotation=(0.15, 0.65, 0), material=mat_bark))
    parts.append(add_cylinder("Branch2", 0.15, 0.08, 1.9, 7, (-0.55, -0.35, 4.1), rotation=(-0.25, -0.58, 0), material=mat_bark))
    blobs = [
        ((0.0, 0.0, 5.8), 1.95, (1.15, 1.05, 0.9), mat_leaf_a),
        ((1.3, 0.45, 5.1), 1.4, (1.05, 1.0, 0.85), mat_leaf_b),
        ((-1.2, -0.5, 5.0), 1.45, (1.0, 1.1, 0.85), mat_leaf_b),
        ((0.3, -1.1, 5.3), 1.35, (1.1, 0.95, 0.8), mat_leaf_a),
        ((-0.4, 1.05, 5.5), 1.3, (1.0, 1.0, 0.85), mat_leaf_a),
    ]
    for i, (loc, r, sc, mat) in enumerate(blobs):
        parts.append(add_uv_sphere(f"Crown_{i}", r, 10, 7, loc, sc, material=mat, smooth=True))

    apply_transforms(parts)
    merged = join_objects(parts, "TreeBroadleaf")
    _save_blend(os.path.join(blend_dir, "tree_broadleaf.blend"))
    return export_glb(out_glb, [merged])


def build_rock_boulder(tex, out_glb, blend_dir):
    clear_scene()
    mat_rock = make_pbr_material("Mat_Rock", albedo_tex=tex["concrete_albedo"], roughness=0.90, uv_scale=(0.6, 0.6))
    obj = add_uv_sphere("RockBoulder", 1.25, 10, 7, (0, 0, 0.65), (1.3, 1.0, 0.72), material=mat_rock, smooth=False)
    rng = random.Random(314)
    for v in obj.data.vertices:
        disp = 1.0 + 0.18 * math.sin(v.co.x * 3.1) * math.cos(v.co.y * 2.7) + rng.uniform(-0.10, 0.10)
        v.co.x *= disp
        v.co.y *= disp
        v.co.z = max(-0.75, v.co.z * (0.95 + rng.uniform(-0.08, 0.08)))
    assign_box_uvs(obj, 0.5)
    apply_transforms([obj])
    _save_blend(os.path.join(blend_dir, "rock_boulder.blend"))
    return export_glb(out_glb, [obj])


def build_park_bench(out_glb, blend_dir):
    clear_scene()
    mat_wood = make_pbr_material("Mat_BenchWood", base_color=(0.38, 0.22, 0.11, 1.0), roughness=0.66)
    mat_iron = make_pbr_material("Mat_BenchIron", base_color=(0.11, 0.12, 0.13, 1.0), metallic=0.85, roughness=0.38)
    parts = []
    for y in (-0.20, -0.04, 0.12):
        parts.append(add_box(f"Seat_{y}", (1.9, 0.13, 0.05), (0, y, 0.46), material=mat_wood, bevel=0.01))
    for z in (0.68, 0.84):
        parts.append(add_box(f"Back_{z}", (1.9, 0.05, 0.13), (0, 0.28, z), rotation=(0.18, 0, 0), material=mat_wood, bevel=0.01))
    for x in (-0.78, 0.78):
        parts.append(add_box(f"LegF_{x}", (0.07, 0.07, 0.46), (x, -0.18, 0.23), material=mat_iron))
        parts.append(add_box(f"LegB_{x}", (0.07, 0.07, 0.90), (x, 0.24, 0.45), material=mat_iron))
        parts.append(add_box(f"Bar_{x}", (0.07, 0.52, 0.06), (x, 0.04, 0.42), material=mat_iron))
    apply_transforms(parts)
    merged = join_objects(parts, "ParkBench")
    _save_blend(os.path.join(blend_dir, "bench_park.blend"))
    return export_glb(out_glb, [merged])


def generate_all_environment(tex, models_dir, blend_dir):
    results = {}
    results["building_tower_a"] = build_tower_a(tex, os.path.join(models_dir, "building_tower_a.glb"), blend_dir)
    results["building_tower_b"] = build_tower_b(tex, os.path.join(models_dir, "building_tower_b.glb"), blend_dir)
    results["building_village_house"] = build_village_house(tex, os.path.join(models_dir, "building_village_house.glb"), blend_dir)
    results["streetlight"] = build_streetlight(os.path.join(models_dir, "streetlight.glb"), blend_dir)
    results["tree_pine"] = build_pine_tree(tex, os.path.join(models_dir, "tree_pine.glb"), blend_dir)
    results["tree_broadleaf"] = build_broadleaf_tree(tex, os.path.join(models_dir, "tree_broadleaf.glb"), blend_dir)
    results["rock_boulder"] = build_rock_boulder(tex, os.path.join(models_dir, "rock_boulder.glb"), blend_dir)
    results["bench_park"] = build_park_bench(os.path.join(models_dir, "bench_park.glb"), blend_dir)
    return results
