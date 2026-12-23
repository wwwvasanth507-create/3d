# Meridian Coast — Autonomous AAA Open-World Game Project

Original open-world 3D action/driving prototype built with **100% free and open-source tools** (Blender + Godot 4 + GDScript + Python). Zero commercial assets, zero paid plugins, zero paid APIs.

> **Working Title:** *Meridian Coast* (original IP — coastal city, hillside village, pine forest, mountain pass, lakeshore highway)
> **Targets:** Windows PC (primary) & Android smartphones (secondary)
> **Budget:** ₹0

## Directory Structure

```text
OPEN_WORLD_GAME/
├── blender/          # Procedural bpy scripts, .blend sources, materials, rigs
│   ├── scripts/      # Automated generation & glTF export pipeline
│   ├── assets/       # Exported master assets & metadata manifests
│   ├── environments/ # Terrain, roads, city/village buildings, props, trees
│   ├── characters/   # Procedural rigged humanoid characters
│   ├── vehicles/     # Procedural drivable vehicles
│   ├── animations/   # Reusable animation sources
│   └── materials/    # PBR procedural material libraries
├── godot/            # Godot 4.8 project (GDScript, scenes, shaders, UI)
│   ├── scenes/       # Main world, menus, HUD
│   ├── scripts/      # Core systems, save/load, day/night, weather, tests
│   ├── assets/       # Imported .glb models & textures
│   ├── shaders/      # Custom sky, water, wet-road, terrain shaders
│   ├── audio/        # Procedural/CC0 sound effects
│   ├── ui/           # HUD, pause menu, graphics settings, mobile touch controls
│   ├── characters/   # Third-person player controller & NPC AI
│   ├── vehicles/     # Vehicle physics & enter/exit interaction
│   ├── world/        # World streaming, districts, props, collisions
│   └── multiplayer/  # Staged LAN/ENet multiplayer foundation
├── backend/          # Planned open-source backend scaffolding
│   ├── api/
│   ├── database/
│   ├── authentication/
│   └── matchmaking/
├── builds/
│   ├── windows/      # Exported Windows executable builds
│   └── android/      # Exported Android APK / AAB builds
├── tests/            # Automated Blender/Godot validation scripts
├── tools/            # One-click build, pipeline, and backup automation scripts
├── documentation/    # Full technical, design, environment, and test docs
└── backups/          # Milestone snapshots
```

## Quick Automation Scripts

Run from the repository root (`c:\githubrepos\3d`):

- Generate & export all Blender 3D assets:
  `powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_assets.ps1`
- Run automated validation & tests:
  `powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/run_tests.ps1`
- Build Windows executable:
  `powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_windows.ps1`
- Build Android APK (requires Android SDK + JDK 17 + Godot templates):
  `powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_android.ps1`

## Documentation Index

- [ENVIRONMENT_REPORT.md](OPEN_WORLD_GAME/documentation/ENVIRONMENT_REPORT.md)
- [INSTALLATION.md](OPEN_WORLD_GAME/documentation/INSTALLATION.md)
- [GAME_DESIGN.md](OPEN_WORLD_GAME/documentation/GAME_DESIGN.md)
- [ARCHITECTURE.md](OPEN_WORLD_GAME/documentation/ARCHITECTURE.md)
- [FEATURES.md](OPEN_WORLD_GAME/documentation/FEATURES.md)
- [DEVELOPMENT_LOG.md](OPEN_WORLD_GAME/documentation/DEVELOPMENT_LOG.md)
- [BUILD_GUIDE.md](OPEN_WORLD_GAME/documentation/BUILD_GUIDE.md)
- [ANDROID_RELEASE.md](OPEN_WORLD_GAME/documentation/ANDROID_RELEASE.md)
- [BUG_REPORT.md](OPEN_WORLD_GAME/documentation/BUG_REPORT.md)
- [TEST_REPORT.md](OPEN_WORLD_GAME/documentation/TEST_REPORT.md)

## Controls (Prototype)

| Action | PC Keyboard/Mouse | Android Touch |
|---|---|---|
| Move / Steer | `W A S D` / Arrow keys | Left Virtual Joystick |
| Look / Orbit Camera | Mouse movement | Right screen drag |
| Sprint | `Shift` | Sprint button |
| Jump / Handbrake | `Space` | Jump / Brake button |
| Enter / Exit Vehicle | `E` / `F` | Interact button |
| Cycle Camera | `C` | Camera button |
| Toggle Weather | `T` | Weather menu |
| Pause / Settings | `Esc` | Pause button |
| Quick Save / Load | `F5` / `F9` | Pause menu |
