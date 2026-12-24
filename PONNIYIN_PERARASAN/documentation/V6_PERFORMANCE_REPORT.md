# V6 Performance, Optimization & Build Verification Report

**Test Machine:** Windows 11 Build 26300 | Intel Core 5 210H | 15.63 GB RAM | NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM)  
**Benchmark Script:** `tests/capture_v6_screenshots.gd` (`Godot 4.8-stable` Forward+)

---

## 1. Live Frame Telemetry Across Graphics Presets
- **MainVillage Scene Instantiation Time:** **`67.1 ms`** (`[V6_LOAD]`)

| Quality Preset | Avg FPS | Frame Time | VRAM Used | Static RAM | Draw Calls | Primitives |
|---|---:|---:|---:|---:|---:|---:|
| **HIGH** | `139.1 FPS` | `7.19 ms` | `3094.5 MB` | `196.9 MB` | `1,111` | `3,400,547` |
| **MEDIUM** | `154.3 FPS` | `6.48 ms` | `3073.4 MB` | `198.2 MB` | `542` | `2,390,973` |
| **LOW** *(Android-targeted preset)* | `60.0 FPS` (capped) | `16.66 ms` | `3026.5 MB` | `198.2 MB` | `463` | `2,045,153` |

*Note:* VRAM stays ~3.0 GB safely within the RTX 4050 6 GB budget under HIGH preset. LOD1 variants (`rajaraja_chola_lod1.glb` 40.8K tris, `brihadeeswarar_temple_lod1.glb` 30.4K tris) and `QualityManager.gd` preset scaling cut draw calls by `58.3%` (`1,111 -> 463`) between HIGH and LOW.

---

## 2. Exported Game Binaries (Version `0.6.0` / `versionCode=6`)
| Platform | Path | Size | Verification |
|---|---|---:|---|
| **Windows PC (x86_64)** | `builds/windows/PonniyinPerarasan.exe` | 1,922,111,848 B (~1.79 GiB) | Export exit `0`; headless smoke launch (`--headless --quit`) exit `0` (`WIN_SMOKE=0`) |
| **Android (arm64-v8a)** | `builds/android/PonniyinPerarasan.apk` | 1,844,997,379 B (~1.72 GiB) | Debug APK export exit `0`; `apksigner.bat verify --verbose` PASS (v2+v3 schemes, `APKSIGNER_EXIT=0`) |

---

## 3. Honest Disclosure & Limitations
- **Android Hardware Testing & Store Signing:** `PonniyinPerarasan.apk` is signed with the local debug keystore and verified with Android SDK `apksigner` (`36.1.0`), **not** yet executed on physical Android hardware (`adb devices` was not connected) and **not** signed with a production Play Store release keystore (`AAB`).
- **Google Play Registration Cost:** Google Play Console developer registration carries a separate one-time **\$25 USD** fee (not purchased, strictly ₹0 spent).
