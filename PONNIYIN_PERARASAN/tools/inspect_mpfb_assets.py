import inspect, json, os
import bl_ext.blender_org.mpfb as mpfb
from bl_ext.blender_org.mpfb.services import AssetService, HumanService, TargetService

print("Asset roots:", AssetService.get_asset_roots())
for sub in ("skins", "eyes", "eyebrows", "eyelashes", "hair", "teeth", "tongue", "clothes"):
    items = AssetService.get_asset_list(sub)
    print(f"ASSET[{sub}]: count={len(items)} sample={list(items.keys())[:10] if isinstance(items, dict) else items[:10]}")

print("DESER_DEFAULTS:", HumanService.get_default_deserialization_settings())
print("TargetService methods:", [x for x in dir(TargetService) if not x.startswith("_")][:30])
print("add_mhclo_asset sig:", inspect.signature(HumanService.add_mhclo_asset))
print("load_targets:", [x for x in dir(TargetService) if "target" in x.lower() or "macro" in x.lower()][:25])
