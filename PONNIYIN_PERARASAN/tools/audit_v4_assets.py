import bpy, os, glob, json
from pathlib import Path

ROOT = Path(r"c:\githubrepos\3d\PONNIYIN_PERARASAN")
m_dir = ROOT / "godot" / "assets" / "models"
rows = []

for glb in sorted(m_dir.glob("*.glb")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    verts = 0
    tris = 0
    mats = set()
    has_uv = False
    has_norm = False
    tex_res = set()
    anims = [a.name for a in bpy.data.actions]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        m = o.data
        verts += len(m.vertices)
        tris += sum(max(1, len(p.vertices) - 2) for p in m.polygons)
        if m.uv_layers:
            has_uv = True
        for mat in m.materials:
            if mat:
                mats.add(mat.name)
                if mat.use_nodes and mat.node_tree:
                    for n in mat.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and n.image:
                            tex_res.add(f"{n.image.size[0]}x{n.image.size[1]}")
                        if n.type == "NORMAL_MAP":
                            has_norm = True
    rows.append({
        "file": glb.name,
        "bytes": glb.stat().st_size,
        "meshes": len(meshes),
        "verts": verts,
        "tris": tris,
        "mats": len(mats),
        "uv": has_uv,
        "norm": has_norm,
        "tex": sorted(tex_res),
        "anims": len(anims),
    })

out_p = ROOT / "documentation" / "v5_asset_audit_raw.json"
out_p.write_text(json.dumps(rows, indent=2), encoding="utf-8")
print(f"AUDITED_COUNT={len(rows)}")
for r in rows:
    print(f"{r['file']:28s} V={r['verts']:6d} T={r['tris']:6d} M={r['mats']:2d} UV={str(r['uv']):5s} N={str(r['norm']):5s} Anim={r['anims']:2d} Tex={r['tex']}")
