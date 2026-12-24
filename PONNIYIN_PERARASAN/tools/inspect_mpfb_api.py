import bpy, os, glob
import bl_ext.blender_org.mpfb as mpfb
from bl_ext.blender_org.mpfb.services import HumanService, AssetService, RigService, MaterialService

print("MPFB_PATH=", os.path.dirname(mpfb.__file__))
mpfb_dir = os.path.dirname(mpfb.__file__)
for root_sub in ("data", "assets"):
    p = os.path.join(mpfb_dir, root_sub)
    if os.path.exists(p):
        print("SUBDIR:", root_sub, sorted(os.listdir(p))[:40])

print("HumanService:", [x for x in dir(HumanService) if not x.startswith("_")])
print("RigService:", [x for x in dir(RigService) if not x.startswith("_")])
print("AssetService:", [x for x in dir(AssetService) if not x.startswith("_")])
print("MaterialService:", [x for x in dir(MaterialService) if not x.startswith("_")])

# Check what standard skins/eyes/rigs ship bundled inside data/
for pat in ("*.png", "*.jpg", "*.mhclo", "*.mhmat", "*.json", "*.target"):
    found = glob.glob(os.path.join(mpfb_dir, "**", pat), recursive=True)
    print(f"FILES {pat}: count={len(found)} sample={[os.path.relpath(f, mpfb_dir) for f in found[:8]]}")
