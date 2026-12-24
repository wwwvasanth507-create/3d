# PERFORMANCE V2 REPORT — பொன்னியின் பேரரசன்

**Date:** 2026-12-24  
**Test Hardware:** Windows 11 Home Build 26300 • Intel Core 5 210H (8C/12T) • 15.63 GB RAM • **NVIDIA GeForce RTX 4050 Laptop GPU (6,141 MiB VRAM, Driver 581.83)**  
**Renderer:** Godot `4.8.stable.official.6b1d9928d` • Vulkan `1.4.312` Forward+ (`1280×720`)  
**Benchmark Script:** `tests/capture_v2_screenshots.gd` (steady-state `20`-frame rolling mean on `01_wide_village.png` `Late Afternoon` vista)

## 1. Live Measured Preset Benchmarks (Real GPU Execution)

| Preset | Avg FPS | Frame Time | VRAM Used | Static RAM | Draw Calls | Primitives | Key Settings |
|---|---:|---:|---:|---:|---:|---:|---|
| **HIGH** | **148.8** | 6.72 ms | 2,173.2 MB | 117.2 MB | 1,679 | 326,577 | `scale=1.0`, MSAA 2×, 4-split shadows (`140 m`), SSAO on, Glow on, ReflectionProbe on, uncapped |
| **MEDIUM** | **147.1** | 6.80 ms | 2,153.9 MB | 117.4 MB | 1,345 | 224,831 | `scale=0.90`, MSAA 2×, 2-split shadows (`92 m`), SSAO off, Glow on, ReflectionProbe on |
| **LOW** | **60.0** *(cap)* | 16.68 ms | 2,114.0 MB | 117.4 MB | 1,137 | 174,117 | `scale=0.82` PC / `0.72` Android, MSAA off, orthogonal shadows (`52 m`), SSAO/Glow/Probe off, `max_fps=60` PC / `30` Android |

> **Honest note:** V2 `HIGH` runs with **~3.9 GB VRAM headroom** on the RTX 4050 6 GB and holds nearly **150 FPS** even with 9 distinct character rigs, 3 house types, 1,600 MultiMesh grass tufts, animated water, moving bullock cart, and SSAO enabled.

## 2. Build Artifact Sizes (V1 vs V2 Comparison)

| Platform | V1 Build (`backups/v1.0_builds/`) | V2 Build (`builds/`) | Verification |
|---|---:|---:|---|
| **Windows x86_64 (`PonniyinPerarasan.exe`)** | 171.21 MB | **232.46 MB** | `--export-release` exit `0`, `--headless --quit` exit `0` |
| **Android `arm64-v8a` (`PonniyinPerarasan.apk`)** | 97.90 MB | **159.24 MB** | `versionCode=2`, `versionName=0.2.0`, `--export-debug` exit `0`, `apksigner verify` exit `0` |

## 3. Why VRAM & Binary Size Grew (Optimization Roadmap)

- V1 desktop VRAM was `1,646.7 MB`; V2 is `2,173.2 MB` (`+526.5 MB`).
- Root cause: each exported `.glb` embeds its own `1024×1024` albedo/normal/roughness PNGs inside the glTF container, duplicating shared materials (`human_skin`, `chola_gold`, `royal_silk`, `kasavu_veshti`, `teak_wood`, `granite_chola`) across 9 character rigs and V2 props.
- **Recommended V3 optimization:** switch Blender export to external shared `res://assets/textures/pbr/` references, downscale minor props to `512 px`, and enable `ETC2/ASTC` VRAM compression on Android to substantially lower APK size and mobile memory footprint.

## 4. Active Runtime Optimizations

- Single-draw-call `MultiMeshInstance3D` grass (`1,600` PC / `280` Android).
- Terrain subdivision scaled down on Android (`96×96` PC / `56×56` Android).
- NPC distance animation culling (`d < 52 m` in `LivingNPC.gd`).
- Visibility range culling (`260–380 m` per prop/temple).
- Android renderer set to `gl_compatibility` with `textures/vram_compression/import_etc2_astc=true` and `LOW` default preset (`30 FPS` thermal target).
- **Physical Android device testing:** Pending (`adb devices` shows zero connected devices).
