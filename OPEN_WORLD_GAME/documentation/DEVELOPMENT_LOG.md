# Development Log — *Meridian Coast*

## 2026-12-23 — Milestone 0.1.0 (Initial Autonomous Setup & Phase 1–4 Prototype)
- **System inspection:** Windows 11 Home Build 26300 (64-bit), Intel Core 5 210H (8C/12T), 15.63 GB RAM, NVIDIA GeForce RTX 4050 Laptop GPU (6141 MiB VRAM, driver 581.83), 333.59 GB free on `C:`. Shell running non-admin (`IsAdmin: False`).
- **Pre-installed tools detected:** Git 2.56.1, winget v1.30.320, .NET runtime. Python in PATH was Microsoft Store stub only.
- **Zero-cost portable toolchain setup:** Initiated official downloads to `C:\Users\wwwva\Tools\` (no elevation required):
  - Godot 4.8-stable + full Windows/Android export templates
  - Blender 5.3.1 portable x64
  - Eclipse Temurin OpenJDK 17
  - Python 3.12.10 (per-user via winget)
  - Android SDK command-line tools (`17093898`)
- **Project scaffold:** Created complete `OPEN_WORLD_GAME/` directory hierarchy, `.gitignore`, `README.md`, and core documentation.
- **Blender Python pipeline:** Authored `common_utils.py`, `generate_textures.py`, `generate_environment.py`, `generate_vehicle.py`, `generate_character.py`, `build_all_assets.py`.
- **Godot 4.8 project:** Authored `project.godot`, `export_presets.cfg`, shaders (`water.gdshader`, `wet_road.gdshader`), autoloads (`GameState.gd`, `QualityManager.gd`, `AudioSynth.gd`), gameplay (`ThirdPersonPlayer.gd`, `NPCPedestrian.gd`, `DrivableVehicle.gd`, `WorldBuilder.gd`, `DayNightCycle.gd`, `WeatherSystem.gd`, `WorldStreamer.gd`, `LanMultiplayer.gd`), and UI (`HUD.gd`, `PauseMenu.gd`, `TouchControls.gd`).
- **Automation & QA:** Created PowerShell scripts in `tools/` and automated tests in `tests/`.
- **Verified results:**
  - Blender 5.3.1 headless pipeline completed in `9.49s` (`10` PBR textures, `12` `.glb` assets, `all_valid=True`).
  - Godot 4.8 import scan (`23/23` assets) & `godot_smoke_test.gd` passed with zero errors.
  - Deep test `verify_animations_and_physics.gd` verified `["Idle", "Jump", "Run", "Walk"]`, grounded player, and tuned Meridian GT Coupe acceleration (`4.49 m` straight-line in 80 ticks, `24.6 km/h`).
  - Fixed 4 real bugs (`BUG-001`–`BUG-004`): GDScript strict type inference in `WeatherSystem.gd` and `TouchControls.gd`, sluggish vehicle physics tuning in `DrivableVehicle.gd`, and Android `build-tools/36.1.0` requirement for Godot 4.8.
  - Exported Windows release `MeridianCoast.exe` (`101.44 MB`).
  - Exported, aligned, and signed Android debug APK `MeridianCoast.apk` (`27.98 MB`).
- *Next:* Visual interactive playthrough on Windows GPU, connect physical Android device for APK testing, then proceed to Phase 5 (multi-km heightmap terrain + `WorldStreamer` chunking, interiors, traffic AI).

## 2026-12-24 — Milestone 0.2.0 (*Raja Raja Cholan I — Real Tamil Nadu OpenStreetMap Edition*)
- **Zero-cost legal data pivot:** Documented why Google Maps was NOT scraped (ToS + paid API restrictions) and integrated **live OpenStreetMap Overpass API (ODbL)** data fetcher (`tools/fetch_tn_osm.py`) + statewide 38-district atlas (`tools/build_tn_atlas.py`).
- **Real Tamil Nadu map data fetched & cached:**
  - `thanjavur` (Brihadeeswarar Temple): 88 roads, 515 buildings/houses, 7 water bodies, 17 POIs
  - `gangaikonda_cholapuram`: 21 roads, 6 buildings, 1 water tank, 3 POIs
  - `madurai` (Meenakshi Amman Temple): 105 roads, 93 buildings/houses, 1 tank, 23 POIs
  - `kanchipuram` (Ekambareswarar Core): 45 roads, 580 buildings/houses, 4 water tanks, 17 POIs
  - `chennai_mylapore` (Kapaleeshwarar): 93 roads, 297 buildings/houses, 4 water bodies, 11 POIs
  - `mamallapuram` (Shore Temple): 34 roads, 11 buildings, 1 water body, 31 POIs
  - Full state atlas (`tn_atlas.json`): 38 districts, 7 National Highway corridors, 4 major rivers, 11 historic temples.
- **New Blender 5.3.1 Chola & Tamil Nadu assets** (`blender/scripts/generate_chola_assets.py`): `raja_raja_cholan.glb`, `chola_guard.glb`, `brihadeeswarar_temple.glb`, `gangaikonda_temple.glb`, `gopuram_chola.glb`, `gopuram_colorful.glb`, `coconut_palm.glb`, `chola_chariot_chassis.glb`, `chola_chariot_wheel.glb`.
- **Godot 4.8 systems:** Built `TNZoneBuilder.gd` (batched OSM roads/buildings/water + 3D Tamil+English place labels + monuments), `TamilNaduMap.gd` (interactive 38-district map & fast travel on `M`), live GPS HUD (`Nirmala UI` / `Noto Sans Tamil`), Royal Chola Chariot driving, and Chola Guard NPCs.
- **Added `include_filter="*.json"`** in `export_presets.cfg` so all map data packs into standalone `.exe`/`.apk`.
- **Automated test (`tests/test_chola_tn.gd`):** `TN_TEST_EXIT=0` — all animations, real OSM nodes, live GPS, 38-district atlas, Chola Chariot driving (`2.49 m` in 60 ticks, `18.5 km/h`), and all 6 fast-travel zones verified.
- **Previous v0.1.0 builds preserved** (`MeridianCoast.exe` & `MeridianCoast.apk`); new builds exported as `RajaRajaCholanTN.exe` & `RajaRajaCholanTN.apk`.
