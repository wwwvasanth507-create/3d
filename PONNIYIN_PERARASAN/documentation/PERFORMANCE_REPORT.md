# Performance Report — V1 (*Ponniyin Perarasan*)

**Measured Live On:** NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` VRAM), Intel Core 5 210H, `15.63 GB` RAM, Windows 11 (`1280×720`, Vulkan `1.4.312` Forward+).

| Metric | Baseline (v0.1.0) | Upgraded V1 (`HIGH`) | Upgraded V1 (`MEDIUM`) | Upgraded V1 (`LOW` / Android Target) |
|---|---:|---:|---:|---:|
| **Measured FPS (steady-state)** | `143 FPS` | **`165 FPS`** | **`146 FPS`** | **`60 FPS` (capped)** |
| **Render Scale / MSAA** | `1.0×` / `2×` | `1.0×` / `2×` | `0.90×` / `2×` | `0.80×` PC / `0.72×` Android / Off |
| **Shadows** | 4-split, `135 m` | 4-split, `140 m` | 2-split, `92 m` | Orthogonal, `52 m` |
| **SSAO / Glow / ReflectionProbe** | On / On / None | On / On / On | Off / On / On | Off / Off / Off |
| **Grass MultiMesh Instances** | `0` | `1,400` (1 draw call) | `1,400` (1 draw call) | `260` on Android |
| **Video Memory (VRAM)** | `< 100 MB` | **`1,646.7 MB`** (26.8% of 6 GB) | — | Lower on Android via `ETC2/ASTC` |
| **Static RAM** | Low | **`111.5 MB`** | — | — |
| **Draw Calls / Primitives** | Low | **`819` / `252,237`** | — | — |

## Optimization Notes & Next Opportunities
- **Texture atlas / shared external textures:** Currently each `.glb` embeds its own `1024px` PNG maps cleanly for portability, which is why VRAM is `~1.6 GB` on the RTX 4050 (well within the 6 GB budget, **4.5 GB free!**). For Android low-RAM phones, extracting shared external compressed `ETC2/ASTC` texture files or resizing distant prop maps to `512px` can shrink the APK & mobile VRAM dramatically in V2!
- **Draw calls:** Merging repeated stone wall segments and batching village houses / trees via `MultiMeshInstance3D` can cut draw calls further when expanding to larger districts.
- **Note on frame-1 spike:** The first rendered frame in the capture HUD (`2 FPS` on frame 25) reflects initial Vulkan shader pipeline compilation warmup; steady-state frames immediately climbed to **`165 FPS`**.
