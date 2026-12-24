# Performance Report — V5 Realistic Asset Rebuild (`0.5.0`)

**Test Machine:** Windows 11, Intel Core 5 210H, 15.63 GB RAM, **NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM)**  
**Renderer:** Godot 4.8.stable Vulkan 1.4.312 (`Forward+` desktop; `gl_compatibility` mobile profile for Android)  
**Resolution:** `1280×720` (`capture_v5_screenshots.gd`, final post-fix V5 build)

---

## 1. Live Measured Preset Benchmarks (RTX 4050 Vulkan Forward+)

| Graphics Preset | Target Platform | Resolution Scale / MSAA / Shadow Mode | Avg FPS | Frame Time (ms) | VRAM (MB) | Static RAM (MB) | Draw Calls | Primitives / Frame |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **`HIGH`** | Windows PC (RTX 4050) | `1.0×` / `MSAA 2X` / 4-Split (`140 m`), SSAO + Glow + Probe + LOD0 hero/temple/NPCs | **144.9 FPS** | **6.90 ms** | **3,031.5 MB** | **127.7 MB** | **1,089** | **3,390,165** |
| **`MEDIUM`** | Balanced Laptop | `0.90×` / `MSAA 2X` / 2-Split (`92 m`), Glow + Probe, SSAO Off | **145.5 FPS** | **6.87 ms** | **3,013.5 MB** | **129.0 MB** | **784** | **2,266,290** |
| **`LOW`** | Low-End PC / Android Profile Reference | `0.82×` PC (`0.72×` Android) / `MSAA Off` / Orthogonal (`52 m`), **`_lod1.glb` swaps**, `30 FPS` cap on Android / `60 FPS` on PC | **60.0 FPS** (capped) | **16.66 ms** | **2,973.6 MB** | **129.1 MB** | **644** | **1,646,587** |

## 2. RTX 4050 VRAM & Draw-Call Optimization Summary
- Initial unoptimized V5 test measured **`5,685.2 MB VRAM`** (`31.2 FPS` on `HIGH`) due to duplicated 2K embedded GLB maps across 9 characters + 2,400 dense scanned grass meshes.
- Final V5 optimization preserves **2048×2048** maps on hero Rajaraja skin, primary temple ashlar masonry (`granite_tile_04`, `medieval_blocks_02`), and Kaveri delta terrain (`muddy_tracks`, `leafy_grass`, `brown_mud_rocks_01`), while scaling secondary NPC/village/prop textures cleanly (`1024px` / `512px`), generating decimated **`_lod1.glb`** character/temple/house variants for `LOW` / Android presets, and rendering `2,600` arched `grass_tuft.glb` instances + `240` `fern_02.gltf` instances via GPU `MultiMeshInstance3D`.
- Result: VRAM reduced by **2.65 GB** (`5,685.2 MB → 3,031.5 MB`, ~49% of 6 GB RTX 4050 ceiling), and `HIGH` FPS rose **`31.2 → 144.9 FPS`**.
- **Explicit Hardware Disclosure:** Signed Android `.apk` (`1.75 GB`, `arm64-v8a`, `versionCode=5`) is configured for mobile `LOW` defaults + `_lod1.glb` asset loading; live testing on physical Android smartphone hardware remains pending until a physical USB Android device is attached. Google Play publishing carries a separate **\$25 USD** developer fee (not purchased).
