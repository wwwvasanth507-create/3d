"""Validate exported Blender assets and manifest before Godot import/build."""
import json
import os
import sys

def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    manifest_path = os.path.join(root, "blender", "assets", "asset_manifest.json")
    if not os.path.isfile(manifest_path):
        print(f"[FAIL] Missing manifest: {manifest_path}")
        return 1

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    errors = []
    assets = manifest.get("assets", {})
    if len(assets) < 8:
        errors.append(f"Expected >= 8 assets, found {len(assets)}")

    for name, info in assets.items():
        path = info.get("path", "")
        if not os.path.isfile(path):
            errors.append(f"Asset missing on disk: {name} -> {path}")
            continue
        if info.get("bytes", 0) < 512:
            errors.append(f"Asset suspiciously small: {name} ({info.get('bytes')} bytes)")
        if info.get("triangles", 0) <= 0:
            errors.append(f"Asset has zero triangles: {name}")
        if info.get("triangles", 0) > 120000:
            errors.append(f"Asset exceeds poly budget: {name} ({info.get('triangles')} tris)")

    textures = manifest.get("textures", {})
    for tname, tpath in textures.items():
        if not os.path.isfile(tpath):
            errors.append(f"Texture missing: {tname} -> {tpath}")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        return 1

    print(f"[PASS] Validated {len(assets)} .glb assets and {len(textures)} PBR textures.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
