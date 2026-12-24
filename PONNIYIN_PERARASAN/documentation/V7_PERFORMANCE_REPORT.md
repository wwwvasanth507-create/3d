# V7 Performance & Build Verification Report (`0.7.0`)

**Hardware:** Windows 11 Build 26300 | Intel Core 5 210H | 15.63 GB RAM | NVIDIA RTX 4050 Laptop GPU (6 GB VRAM)  
**Benchmark Script:** `tests/capture_v7_screenshots.gd` (`Godot 4.8-stable` Forward+)

---

## 1. Frame Timing & Memory Telemetry Across Presets
- **Scene Load Time (`[V7_LOAD]`):** **`66.2 ms`** (`MainVillage.tscn`)

| Quality Preset | Avg FPS | Frame Time | VRAM Used | Static RAM | Draw Calls | Primitives |
|---|---:|---:|---:|---:|---:|---:|
| **HIGH** | `124.9 FPS` | `8.00 ms` | `3171.3 MB` | `196.7 MB` | `1,149` | `3,959,807` |
| **MEDIUM** | `170.4 FPS` | `5.87 ms` | `3144.8 MB` | `196.7 MB` | `686` | `2,094,360` |
| **LOW** *(Android-targeted profile)* | `62.9 FPS` (capped) | `15.89 ms` | `3097.9 MB` | `196.7 MB` | `632` | `1,570,124` |

*(Optimization notes: NPC distance animation culling `< 48 m`, visibility culling `< 105 m`, MultiMesh grass/fern instancing, and LOD1 character/temple switching cut draw calls by `45.0%` from HIGH to LOW while holding VRAM near `~3.1 GB` inside the RTX 4050 6 GB ceiling.)*

---

## 2. Exported Binaries (`versionCode=7`, `version/name="0.7.0"`)
| Platform | Path | Exact Size | Verification Result |
|---|---|---:|---|
| **Windows PC (x86_64)** | `builds/windows/PonniyinPerarasan.exe` | 1,954,068,032 B | Export exit `0`; headless launch `--headless --quit` exit `0` |
| **Android (arm64-v8a)** | `builds/android/PonniyinPerarasan.apk` | 1,876,976,505 B | Debug APK export exit `0`; `apksigner.bat verify --verbose` PASS (`v2 + v3`, 1 signer) |

---

## 3. Honest Disclosures & Remaining Limitations
- Android APK has NOT been tested on physical Android hardware (`adb` device unavailable) and is debug-signed (not a Play Store release `.aab` keystore).
- Google Play Developer registration carries a separate one-time **\$25 USD** fee (not purchased; total software/asset spend remains **₹0**).
