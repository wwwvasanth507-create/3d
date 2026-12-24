# Test Report — Milestone 0.1.0 (*Meridian Coast*)

**Date:** 2026-12-23
**Engine:** Godot `4.8.stable.official.6b1d9928d` | **3D Tool:** Blender `5.3.1`

## 1. Automated Asset Pipeline (`build_assets.ps1` + `validate_assets.py`)
- **Result:** PASS (`all_valid=True`, completed in `9.49s`)
- **Textures generated:** 10 tileable 512×512 PBR PNG maps (`asphalt`, `grass`, `concrete`, `sidewalk`, `facade_glass`, `facade_warm`, `bark`)
- **Models exported & verified:** 12 `.glb` files

| Asset | Triangles | Bytes | Dimensions (m) | Status |
|---|---:|---:|---|---|
| `building_tower_a.glb` | 840 | 225,024 | 15.4 × 15.4 × 25.8 | PASS |
| `building_tower_b.glb` | 396 | 213,964 | 13.0 × 12.4 × 16.5 | PASS |
| `building_village_house.glb` | 320 | 110,500 | 10.2 × 10.4 × 8.0 | PASS |
| `streetlight.glb` | 220 | 14,212 | 0.5 × 2.3 × 7.1 | PASS |
| `tree_pine.glb` | 196 | 98,428 | 4.9 × 5.0 × 8.7 | PASS |
| `tree_broadleaf.glb` | 684 | 110,488 | 5.2 × 4.7 × 7.6 | PASS |
| `rock_boulder.glb` | 120 | 94,200 | 3.0 × 2.6 × 1.4 | PASS |
| `bench_park.glb` | 372 | 24,456 | 1.9 × 0.6 × 0.9 | PASS |
| `car_chassis.glb` | 1,908 | 95,416 | 2.1 × 4.7 × 1.2 | PASS |
| `car_wheel.glb` | 240 | 15,216 | 0.3 × 0.7 × 0.7 | PASS |
| `player_character.glb` | 1,548 | 151,936 | 0.8 × 0.3 × 1.8 | PASS |
| `npc_character.glb` | 1,548 | 151,916 | 0.8 × 0.3 × 1.8 | PASS |

## 2. Godot Headless Import & Smoke Test (`run_tests.ps1`)
- **Result:** PASS (exit code `0`, 23/23 assets imported cleanly)
- `MainWorld.tscn` instantiation & all 15 subsystem nodes present: **PASS**
- `player_character.glb`, `car_chassis.glb`, `car_wheel.glb` loaded: **PASS**
- Vehicle enter & exit state transitions: **PASS**
- Dynamic Weather (`Clear` → `Rain` → `Clear`): **PASS**
- Day/Night cycle & automatic night headlights: **PASS**
- Quality presets (`Low`, `Medium`, `High`, `Ultra`): **PASS**
- JSON Save/Load roundtrip (`cash` persistence verified): **PASS**
- NPC pedestrian group count (`3` citizens): **PASS**

## 3. Deep Animation & Vehicle Physics Test (`verify_animations_and_physics.gd`)
- **Result:** PASS (exit code `0`)
- Imported skeletal animations in `player_character.glb`: `["Idle", "Jump", "Run", "Walk"]`: **PASS**
- Player grounded spawn (`y = 0.070`, `grounded = true`): **PASS**
- Meridian GT Coupe forward throttle test (80 physics ticks):
  - Before tuning: `moved 1.50 m`, `fwd_dot = 1.42`, `9.1 km/h` (sluggish, low ride height)
  - After tuning: **`moved 4.49 m`, `fwd_dot = 4.49`, `24.6 km/h`** (straight-line, punchy acceleration): **PASS**

## 4. Build Verification
- **Windows Desktop Release (`MeridianCoast.exe`):** Exported & embedded PCK (`101.44 MB`), exit code `0` — **PASS**
- **Android Debug APK (`MeridianCoast.apk`):** Exported, aligned, signed (`apksigner`), verified (`27.98 MB`), exit code `0` — **PASS**

## 5. Pending / Untested (Explicitly Disclosed)
- **Visual interactive playthrough on Windows GPU:** Headless execution verified; manual/visual inspection of camera framing, car visual height, lighting aesthetics, and rain shader look should be performed by launching `MeridianCoast.exe`.
- **Physical Android phone test:** APK built and signed, awaiting a USB-connected Android device for installation, touch control verification, FPS profiling, and thermal testing.
- **Public multiplayer:** Only LAN ENet scaffolding (`LanMultiplayer.gd`) exists; NOT tested across multiple devices yet.

---

## 6. Milestone 0.2.0 — *Raja Raja Cholan I & Real Tamil Nadu OSM* (`test_chola_tn.gd`)
- **Result:** PASS (`TN_TEST_EXIT=0`)
- **9 new Blender 5.3.1 Chola assets** imported cleanly into Godot 4.8: `raja_raja_cholan.glb`, `chola_guard.glb`, `brihadeeswarar_temple.glb`, `gangaikonda_temple.glb`, `gopuram_chola.glb`, `gopuram_colorful.glb`, `coconut_palm.glb`, `chola_chariot_chassis.glb`, `chola_chariot_wheel.glb`.
- **Raja Raja Cholan I animations:** `["Idle", "Jump", "Run", "Walk"]` — **PASS**
- **Thanjavur real OSM layers:** `OSMRoadNetwork`, `OSMBuildingsWalls`, `OSMBuildingsRoofs`, `OSMWaterTanks`, `TempleCourtyard` — **PASS**
- **Live real-world GPS readout:** `10.7820 N, 79.1318 E` — **PASS**
- **Full Tamil Nadu atlas (`tn_atlas.json`):** 38 districts, 7 highways, 4 rivers, 11 temples — **PASS**
- **Royal Chola Chariot drive test (60 ticks):** `moved 2.49 m`, `18.5 km/h` — **PASS**
- **6-Zone Fast Travel:** `thanjavur`, `gangaikonda_cholapuram`, `madurai`, `kanchipuram`, `chennai_mylapore`, `mamallapuram` — **ALL 6 BUILT CLEANLY**
- **Data source licensing & limits:** See [TAMIL_NADU_DATA_SOURCES.md](TAMIL_NADU_DATA_SOURCES.md).
