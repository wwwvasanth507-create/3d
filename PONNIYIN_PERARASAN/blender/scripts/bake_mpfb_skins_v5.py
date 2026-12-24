"""Bake 2048x2048 UV-matched MakeHuman/MPFB2 PBR skin texture sets (Diffuse+AO, Normal, Roughness).

Replaces flat uniform solid colors with authentic anatomical micro-pores, baked Cycles AO crevice shading
(eye sockets, nasal folds, collarbones, pectoral line, fingers, ears), and natural lip/nail/eyelid tonal warmth.
Output saved to: godot/assets/textures/chars_v5/<profile>_{diff,nor,rgh}.png
"""
from pathlib import Path
import numpy as np
import bpy
from bl_ext.blender_org.mpfb.services import HumanService, MaterialService, TargetService

ROOT = Path(r"c:\githubrepos\3d\PONNIYIN_PERARASAN")
OUT = ROOT / "godot" / "assets" / "textures" / "chars_v5"
OUT.mkdir(parents=True, exist_ok=True)
S = 2048

PROFILES = {
    "rajaraja": {
        "skin": (0.34, 0.165, 0.092, 1.0),
        "lips": (0.24, 0.092, 0.068, 1.0),
        "eyelid": (0.22, 0.105, 0.062, 1.0),
        "nails": (0.48, 0.31, 0.25, 1.0),
        "roughness": 0.39,
        "muscle": 0.78,
        "age": 0.50,
    },
    "soldier": {
        "skin": (0.29, 0.135, 0.072, 1.0),
        "lips": (0.21, 0.080, 0.058, 1.0),
        "eyelid": (0.19, 0.090, 0.052, 1.0),
        "nails": (0.44, 0.28, 0.22, 1.0),
        "roughness": 0.42,
        "muscle": 0.85,
        "age": 0.54,
    },
    "elder": {
        "skin": (0.33, 0.162, 0.094, 1.0),
        "lips": (0.22, 0.095, 0.075, 1.0),
        "eyelid": (0.21, 0.100, 0.062, 1.0),
        "nails": (0.46, 0.32, 0.26, 1.0),
        "roughness": 0.48,
        "muscle": 0.42,
        "age": 0.82,
    },
    "villager": {
        "skin": (0.26, 0.118, 0.064, 1.0),
        "lips": (0.20, 0.078, 0.058, 1.0),
        "eyelid": (0.18, 0.082, 0.048, 1.0),
        "nails": (0.43, 0.27, 0.21, 1.0),
        "roughness": 0.44,
        "muscle": 0.65,
        "age": 0.50,
    },
}


def bake_profile(name: str, cfg: dict):
    diff_p = OUT / f"{name}_skin_diff.png"
    ao_p = OUT / f"{name}_skin_ao_tmp.png"
    nor_p = OUT / f"{name}_skin_nor.png"
    rgh_p = OUT / f"{name}_skin_rgh.png"
    if diff_p.exists() and nor_p.exists() and rgh_p.exists():
        print(f"  [SKIP] {name}_skin_* already cached", flush=True)
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mac = TargetService.get_default_macro_info_dict()
    mac["gender"] = 1.0
    mac["muscle"] = cfg["muscle"]
    mac["age"] = cfg["age"]
    mac["weight"] = 0.42
    mac["race"] = {"asian": 0.56, "caucasian": 0.20, "african": 0.24}
    bm = HumanService.create_human(macro_detail_dict=mac)
    mat = MaterialService.create_v2_skin_material(f"SkinBake_{name}", bm)

    cg = mat.node_tree.nodes["colorgroup"]
    cg.inputs["SkinColor"].default_value = cfg["skin"]
    cg.inputs["SkinOverride"].default_value = 1.0
    cg.inputs["LipsColor"].default_value = cfg["lips"]
    cg.inputs["LipsOverride"].default_value = 1.0
    cg.inputs["EyelidColor"].default_value = cfg["eyelid"]
    cg.inputs["EyelidOverride"].default_value = 1.0
    cg.inputs["FingernailsColor"].default_value = cfg["nails"]
    cg.inputs["FingernailsOverride"].default_value = 1.0
    for gname in ("bodygroup", "facegroup", "earsgroup"):
        if gname in mat.node_tree.nodes:
            mat.node_tree.nodes[gname].inputs["Roughness"].default_value = cfg["roughness"]

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    bpy.ops.object.select_all(action="DESELECT")
    bm.select_set(True)
    bpy.context.view_layer.objects.active = bm

    def _bake(kind: str, out_path: Path, pass_filter=None, color_space="sRGB", samples=4):
        scene.cycles.samples = samples
        img = bpy.data.images.new(f"{name}_{kind}", S, S, alpha=False)
        img.colorspace_settings.name = color_space
        tn = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tn.image = img
        mat.node_tree.nodes.active = tn
        kw = {"type": kind, "use_clear": True, "margin": 8}
        if pass_filter:
            kw["pass_filter"] = pass_filter
        bpy.ops.object.bake(**kw)
        img.filepath_raw = str(out_path)
        img.file_format = "PNG"
        img.save()
        mat.node_tree.nodes.remove(tn)
        return img

    img_d = _bake("DIFFUSE", diff_p, pass_filter={"COLOR"}, color_space="sRGB", samples=2)
    img_a = _bake("AO", ao_p, color_space="Non-Color", samples=8)
    _bake("NORMAL", nor_p, color_space="Non-Color", samples=2)
    _bake("ROUGHNESS", rgh_p, color_space="Non-Color", samples=2)

    # Gently multiply anatomical crevice AO into Diffuse using native bpy pixels + numpy!
    buf_d = np.empty(S * S * 4, dtype=np.float32)
    buf_a = np.empty(S * S * 4, dtype=np.float32)
    img_d.pixels.foreach_get(buf_d)
    img_a.pixels.foreach_get(buf_a)
    ao_gray = buf_a[0::4]
    for c in range(3):
        buf_d[c::4] = np.clip(buf_d[c::4] * (0.76 + 0.24 * ao_gray), 0.0, 1.0)
    img_d.pixels.foreach_set(buf_d)
    img_d.save()
    ao_p.unlink(missing_ok=True)
    print(f"  [BAKED 2K] {name}: diff/nor/rgh -> {OUT}", flush=True)


def main():
    print("=== Baking 2048x2048 MPFB2 Skin Maps ===")
    for nm, cfg in PROFILES.items():
        bake_profile(nm, cfg)
    print("V5_SKIN_BAKE_OK")


if __name__ == "__main__":
    main()
