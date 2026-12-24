# Performance Report — Phase 4 (`0.4.0`)

**Test Machine:** Windows 11, Intel Core 5 210H, 15.63 GB RAM, **NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM)**  
**Renderer:** Godot 4.8.stable Vulkan 1.4.312 (`Forward+` desktop; `gl_compatibility` mobile profile for Android)  
**Resolution:** `1280×720` (`capture_v4_screenshots.gd`, final post-fix V4 build)

---

## 1. Live Measured Preset Benchmarks (RTX 4050 Vulkan Forward+)

| Graphics Preset | Target Platform | Resolution Scale / MSAA / Shadow Mode | Avg FPS | Frame Time (ms) | VRAM (MB) | Static RAM (MB) | Draw Calls | Primitives / Frame |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **`HIGH`** | Windows PC (RTX 4050) | `1.0×` / `MSAA 2X` / 4-Split (`140 m`), SSAO + Glow + ReflectionProbe + 1,800 Grass tufts | **144.2 FPS** (also measured 162.9 FPS) | **6.94 ms** | **2,212.3 MB** | **126.1 MB** | **1,659** | **1,683,676** |
| **`MEDIUM`** | Balanced Laptop | `0.90×` / `MSAA 2X` / 2-Split (`92 m`), Glow + Probe, SSAO Off | **148.5 FPS** | **6.73 ms** | **2,194.2 MB** | **128.8 MB** | **1,178** | **1,059,496** |
| **`LOW`** | Low-End PC / Android Profile Reference | `0.82×` PC (`0.72×` Android) / `MSAA Off` / Orthogonal (`52 m`), `30 FPS` cap on Android / `60 FPS` on PC | **60.0 FPS** (capped) | **16.66 ms** | **2,154.4 MB** | **128.8 MB** | **981** | **714,492** |

## 2. Asset & Memory Footprint Optimization Notes
- All textures upgraded in V4 (`human_skin_v4`, `royal_silk_v4`, `kasavu_veshti_v4`, `damascus_steel`, `granite_v4`) use **`1024×1024`** maps with ETC2/ASTC & S3TC/BPTC support enabled in `export_presets.cfg`, keeping RTX 4050 VRAM around **2.2 GB** (comfortable inside 6 GB VRAM ceiling) and desktop FPS above **140 FPS** at `HIGH`.
- V4 characters use clean decimated unified anatomy (`17.7k–23.9k` tris for close-up realism), with `visibility_range_end` distance culling (`280–360 m`) on village buildings/trees and `MultiMeshInstance3D` instancing (`300` grass tufts on Android vs `1,800` on PC) to keep Android draw calls bounded.
- **Honest Android Performance Caveat:** The Android `.apk` (`244.82 MB`) targets `arm64-v8a` with `LOW` quality defaults (`0.72×` scale, `30 FPS` cap, disabled SSAO/glow/probes), verified by build + certificate signature, but has not been benchmarked on physical phone silicon yet.
