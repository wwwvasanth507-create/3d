"""Master headless Blender pipeline: generates PBR textures, environment, vehicle, and characters."""
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from common_utils import write_manifest, ensure_dir
from generate_textures import generate_all_textures
from generate_environment import generate_all_environment
from generate_vehicle import generate_vehicle_assets
from generate_character import generate_all_characters


def main():
    t0 = time.time()
    project_root = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
    godot_tex_dir = os.path.join(project_root, "godot", "assets", "textures")
    godot_models_dir = os.path.join(project_root, "godot", "assets", "models")
    blend_env_dir = os.path.join(project_root, "blender", "environments")
    blend_veh_dir = os.path.join(project_root, "blender", "vehicles")
    blend_char_dir = os.path.join(project_root, "blender", "characters")
    manifest_path = os.path.join(project_root, "blender", "assets", "asset_manifest.json")

    for d in (godot_tex_dir, godot_models_dir, blend_env_dir, blend_veh_dir, blend_char_dir):
        ensure_dir(d)

    print(f"[PIPELINE] Blender version: {bpy.app.version_string}")
    print("[PIPELINE] Generating tileable PBR textures...")
    tex = generate_all_textures(godot_tex_dir, size=512)
    print(f"[PIPELINE] Generated {len(tex)} textures.")

    print("[PIPELINE] Generating modular environment assets...")
    env_stats = generate_all_environment(tex, godot_models_dir, blend_env_dir)

    print("[PIPELINE] Generating vehicle assets...")
    veh_stats = generate_vehicle_assets(godot_models_dir, blend_veh_dir)

    print("[PIPELINE] Generating rigged animated characters...")
    char_stats = generate_all_characters(godot_models_dir, blend_char_dir)

    all_assets = {}
    all_assets.update(env_stats)
    all_assets.update(veh_stats)
    all_assets.update(char_stats)

    manifest = {
        "blender_version": bpy.app.version_string,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "elapsed_seconds": round(time.time() - t0, 2),
        "textures": tex,
        "assets": all_assets,
        "all_valid": all(v.get("valid", False) for v in all_assets.values()),
    }
    write_manifest(manifest_path, manifest)

    print(f"[PIPELINE] Manifest written: {manifest_path}")
    for k, v in all_assets.items():
        status = "OK" if v.get("valid") else "FAIL"
        print(f"  [{status}] {k}: {v['triangles']} tris, {v['bytes']} bytes, bbox={v['bbox_size']}")
    print(f"[PIPELINE] Completed in {manifest['elapsed_seconds']}s | all_valid={manifest['all_valid']}")
    if not manifest["all_valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
