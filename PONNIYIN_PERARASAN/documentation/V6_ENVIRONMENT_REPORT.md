# V6 Environment, Market, Vegetation & Water Report

**Source Pipelines:** `blender/scripts/build_chola_houses_v5.py`, `godot/world/CholaVillageWorld.gd`, `godot/shaders/water_kaveri.gdshader`, `godot/shaders/terrain_chola.gdshader`

---

## 1. Environment Asset Metrics (Observed GLB Outputs)
- **`market_stall.glb`:** `3,220,024 B` | `997 verts` | `924 tris` | `6 materials` (upgraded from a solid block to open teak trestle construction stocked with brass bowls, ceramic jars, and linen rolls — visible in `07_village_building_closeup.png`).
- **`grass_tuft.glb`:** `8,464 B` | `154 verts` | `66 tris` | `1 material` (rebuilt with root-to-tip botanical vertex color gradient `Col` and subtle organic curvature — visible in `08_ground_material_closeup.png`).
- **Modular Houses & Props:** `chola_house_thinnai`, `chola_house_b`, `chola_house_c`, `stone_wall`, `ghat_steps`, `bullock_cart`, `stele` paired with 14 Poly Haven CC0 1K models (`boulder_01`, `brass_diya_lantern`, `ceramic_pot`, `island_tree`, etc.) and 20 CC0 2K PBR texture sets.

---

## 2. Kaveri River & Terrain Upgrades
1. **Screen-Space Refracting Water (`water_kaveri.gdshader`):** Added `hint_screen_texture` underwater refraction plus shallow seabed caustic sparkle, producing visible stone step refraction beneath the shoreline in `09_river_and_shoreline.png` without hiding boundaries behind fog.
2. **Village Variation & Lighting Presets:** Verified bright daytime (`01–03`, `12_daylight_scene.png`) and golden evening (`04–11`) solar angles, atmospheric haze, oil lamp warm point lights, and natural shadow casting across compound walls, thatched/clay roofs, and dirt carts.
