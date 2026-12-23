# System Architecture — *Meridian Coast*

## 1. End-to-End Automated Pipeline

```text
Blender Python (bpy headless)
  ├─ generate_terrain.py       → Terrain heightmap mesh + collision-ready road corridor
  ├─ generate_environment.py   → Modular city buildings, village house, streetlights, props, pine trees, rocks
  ├─ generate_vehicle.py       → Drivable sports coupe (chassis + 4 separate wheel nodes)
  ├─ generate_character.py     → Rigged humanoid character (Armature + idle/walk/run/jump actions)
  └─ build_all_assets.py       → Orchestrates generation, validates triangle counts/bounds, exports .glb + asset_manifest.json
                │
                ▼ (glTF 2.0 binary .glb)
Godot 4.8 Project (OPEN_WORLD_GAME/godot/)
  ├─ project.godot             → InputMap, autoloads, rendering presets, physics layers
  ├─ scenes/MainWorld.tscn     → World root, Sky/Sun/Environment, Streaming chunks, Player, Vehicle, NPC, HUD
  ├─ characters/               → ThirdPersonPlayer.gd, NPCPedestrian.gd
  ├─ vehicles/                 → DrivableVehicle.gd (VehicleBody3D + VehicleWheel3D + headlights/brake lights/HUD speed)
  ├─ world/                    → WorldBuilder.gd, DayNightCycle.gd, WeatherSystem.gd, WorldStreamer.gd
  ├─ scripts/                  → GameState.gd (Save/Load), QualityManager.gd, AudioSynth.gd
  ├─ ui/                       → HUD.gd, PauseMenu.gd, TouchControls.gd
  └─ multiplayer/              → LanMultiplayer.gd (Phase 7 ENet scaffolding — disabled by default in single-player)
                │
                ▼ (Godot headless CLI export)
Builds & Automated QA
  ├─ tools/run_tests.ps1       → Validates Blender manifest, Godot headless scene load, GDScript parse & logic tests
  ├─ tools/build_windows.ps1   → Exports builds/windows/MeridianCoast.exe
  └─ tools/build_android.ps1   → Exports builds/android/MeridianCoast.apk (debug-signed for testing)
```

## 2. Physics Layer Convention
| Layer | Name | Purpose |
|---|---|---|
| 1 | `World` | Terrain, roads, sidewalks, buildings, props, trees |
| 2 | `Player` | Third-person player capsule |
| 3 | `Vehicle` | Drivable vehicle chassis & wheels |
| 4 | `NPC` | Pedestrians & interactive characters |
| 5 | `Interact` | Trigger zones (vehicle door, NPC greeting) |

## 3. Performance Architecture (RTX 4050 6GB + Android)
- **Single-source glTF assets** instanced via `PackedScene` / `MeshInstance3D` reuse and `MultiMeshInstance3D` for trees/foliage.
- **Explicit LOD & visibility ranges** (`visibility_range_end`) on props, trees, and buildings.
- **Chunked `WorldStreamer`** design: world partitioned into 128m × 128m cells loaded within active radius around player/camera.
- **Wet-road & water shaders** written cleanly in Godot Shading Language with zero external paid textures.
- **Quality Presets** (`QualityManager.gd`):
  - `Low (Mobile/Low-Spec)`: Reduced shadows, disabled SSAO/SSR, 0.75× render scale, fewer rain particles, 30 FPS cap option.
  - `Medium`: Standard shadows, 0.9× render scale, moderate view distance.
  - `High (PC Default)`: 2048–4096 shadows, SSAO, ACES tonemapping, full weather particles, 60 FPS target.
  - `Ultra (RTX 4050)`: High shadows, glow, volumetric fog (lightweight), 1.0× scale, extended LOD distances.

## 4. Zero-Cost Backend Roadmap (Phase 7)
- **Stage 1 (LAN):** Built-in Godot `ENetMultiplayerPeer` (UDP, zero server cost, works on local Wi-Fi/hotspot).
- **Stage 2 (Dedicated Server):** Godot 4 headless dedicated server binary + optional self-hosted PostgreSQL / SQLite for player profiles.
- **Important Free-Tier Notice:** Any future public internet multiplayer requires either port-forwarding on a home PC, a free-tier cloud VM (strict RAM/bandwidth/sleep limits), or LAN/relay solutions. No paid hosting is configured.
