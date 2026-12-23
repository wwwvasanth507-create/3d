# Environment Report — Phase 1 Verified Setup

**Date:** 2026-12-23
**Budget Used:** ₹0 (100% free and open-source official downloads)
**Admin Elevation Used:** None (`IsAdmin: False` — all tools installed in portable user-space directories)

## 1. Host Hardware & OS
| Component | Detected Value |
|---|---|
| **OS** | Microsoft Windows 11 Home Single Language 10.0.26300 (Build 26300) 64-bit |
| **CPU** | Intel(R) Core(TM) 5 210H (8 Cores / 12 Logical Processors) |
| **RAM** | 15.63 GB total (6.26 GB free at inspection time) |
| **Dedicated GPU** | NVIDIA GeForce RTX 4050 Laptop GPU — 6141 MiB VRAM (Driver 581.83) |
| **Integrated GPU** | Intel(R) Graphics (Driver 32.0.101.7076) |
| **Storage (C:)** | 446.91 GB total / 333.59 GB free at inspection time |

## 2. Verified Installed Toolchain
| Tool | Version | Install Path | Status |
|---|---|---|---|
| **Git** | `2.56.1.windows.2` | `C:\Program Files\Git\cmd\git.exe` | Pre-installed, OK |
| **winget** | `v1.30.320` | Windows built-in | Pre-installed, OK |
| **Blender** | `5.3.1` | `C:\Users\wwwva\Tools\blender\blender-5.3.1-windows-x64\blender.exe` | Installed & verified (`bpy` + glTF) |
| **Godot Engine** | `4.8.stable.official.6b1d9928d` | `C:\Users\wwwva\Tools\godot\Godot_v4.8-stable_win64_console.exe` | Installed & verified |
| **Godot Export Templates** | `4.8.stable` | `%APPDATA%\Godot\export_templates\4.8.stable\` | Installed (Windows + Android verified) |
| **Python** | `3.12.10` | `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` | Installed (user scope) |
| **Eclipse Temurin OpenJDK** | `17.0.21.1+2` | `C:\Users\wwwva\Tools\jdk17\jdk-17.0.21.1+2\` | Installed & verified |
| **Android SDK cmdline-tools** | `17093898` (`latest`) | `C:\Users\wwwva\Tools\android-sdk\cmdline-tools\latest\` | Installed & verified |
| **Android platform-tools** | `r37.0.3` | `C:\Users\wwwva\Tools\android-sdk\platform-tools\` | Installed |
| **Android build-tools** | `35.0.0` & `36.1.0` | `C:\Users\wwwva\Tools\android-sdk\build-tools\` | Installed (`36.1.0` used by Godot 4.8) |
| **Android platforms** | `android-35` & `android-36` | `C:\Users\wwwva\Tools\android-sdk\platforms\` | Installed |
| **Android debug keystore** | RSA 2048 self-signed | `%USERPROFILE%\.android\debug.keystore` | Generated locally (excluded from Git) |
| **Godot Editor Settings** | `4.8` & `4` | `%APPDATA%\Godot\editor_settings-4.8.tres` | Configured automatically |

## 3. Notes & Free-Tier Disclosures
- **Google Play Store publishing** requires a one-time **\$25 USD** developer fee (NOT purchased). Local debug `.apk` sideloading and testing is 100% free.
- **FFmpeg** was not required for this milestone (procedural Web/Godot synth audio used instead). It can be installed portably into `C:\Users\wwwva\Tools\ffmpeg\` when audio/video encoding is needed.
- **Cached downloads:** Installer archives remain in `C:\Users\wwwva\Tools\_downloads\` (~2 GB) and can be deleted whenever you wish to reclaim disk space.
