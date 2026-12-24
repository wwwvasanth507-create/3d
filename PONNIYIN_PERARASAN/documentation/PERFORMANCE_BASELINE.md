# Performance Baseline (Pre-V1 Upgrade)

**Measured / Observed Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` VRAM), Intel Core 5 210H (8C/12T), `15.63 GB` RAM, Windows 11.

| Metric | Pre-V1 Baseline | Notes |
|---|---|---|
| **Resolution / Renderer** | `1280×720`, Godot `4.8.stable` Forward+, MSAA `2×` | From `project.godot` |
| **Observed FPS (`High`)** | **`143 FPS`** | Directly visible in Game Director's uploaded screenshot (`backups/baseline_before_v1.jpg`) |
| **Total Model Data** | `~1.04 MB` (12 `.glb` files) | Minimal geometry, solid colors only, no normal/roughness maps |
| **Texture Memory** | Very low (`< 8 MB`) | Only 10 small 512px textures (most unused by models) |
| **Draw Calls / Vegetation** | Low | Zero grass/shrub instancing, flat ground plane |
| **Android Profile** | `gl_compatibility` / `Low` preset (`0.72×` scale, MSAA off, 30 FPS cap) | APK `27.71 MB` (untested on physical phone) |

## Target Budgets After V1 Upgrade
- **PC (`HIGH`, RTX 4050 1280×720):** Maintain **≥ 60 FPS** comfortably (ideally 80–120+ FPS), VRAM usage `< 1.5 GB`.
- **PC (`MEDIUM`):** Smooth **≥ 90 FPS**.
- **PC (`LOW`) / Android:** Optimized `MultiMesh` density, reduced shadow range, disabled SSAO/SSIL, compressed textures (`ETC2/ASTC`).

## V1 Measured Baseline (Pre-V2 Upgrade)
- **`HIGH` (`1280×720`, Vulkan Forward+):** **`165 FPS`**, **`VRAM: 1,646.7 MB`**, **`Static RAM: 111.5 MB`**, **`Draw Calls: 819`**, **`Primitives: 252,237`**
- **`MEDIUM`:** **`146 FPS`** | **`LOW`:** **`60 FPS` (capped)**
