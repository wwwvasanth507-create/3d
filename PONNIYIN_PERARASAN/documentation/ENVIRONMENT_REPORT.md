# Environment Report — *Ponniyin Perarasan* (பொன்னியின் பேரரசன்)

**Verified On:** 2026-12-24 (fresh live hardware & toolchain inspection)
**Budget Used:** ₹0 (free and open-source tools only)
**Elevation:** Non-admin (`IsAdmin: False`) — zero system security changes made.

## 1. Verified Hardware & Operating System
| Component | Live Verified Specification |
|---|---|
| **OS** | Microsoft Windows 11 Home Single Language 10.0.26300 (Build 26300) 64-bit |
| **CPU** | Intel(R) Core(TM) 5 210H (8 Cores / 12 Logical Processors) |
| **RAM** | 15.63 GB total (`6.16 GB` free at inspection time) |
| **GPU** | NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` VRAM total, `4969 MiB` free, Driver `581.83`) |
| **Storage (C:)** | 446.91 GB total / **`326.33 GB` free** |

## 2. Verified Installed Software (Reused — Not Reinstalled)
| Tool | Version | Path | Status |
|---|---|---|---|
| **Git** | `2.56.1.windows.2` | `C:\Program Files\Git\cmd\git.exe` | Verified OK |
| **Python 3** | `3.12.10` | `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` | Verified OK |
| **Blender** | `5.3.1` | `C:\Users\wwwva\Tools\blender\blender-5.3.1-windows-x64\blender.exe` | Verified OK (`bpy` + glTF) |
| **Godot 4** | `4.8.stable.official.6b1d9928d` | `C:\Users\wwwva\Tools\godot\Godot_v4.8-stable_win64_console.exe` | Verified OK |
| **Godot Export Templates** | `4.8.stable` | `%APPDATA%\Godot\export_templates\4.8.stable\` | Windows + Android OK |
| **OpenJDK** | `17.0.21.1+2` (Temurin) | `C:\Users\wwwva\Tools\jdk17\jdk-17.0.21.1+2\` | Verified OK |
| **Android SDK** | `cmdline-tools 17093898` | `C:\Users\wwwva\Tools\android-sdk\` | `build-tools 35.0.0, 36.1.0`; `platforms android-35, android-36` |
| **Debug Keystore** | RSA 2048 self-signed | `%USERPROFILE%\.android\debug.keystore` | Verified OK |

## 3. Tamil Voice / TTS Availability Check (Honest Disclosure)
- Installed Windows SAPI (`System.Speech`) voices checked live:
  - `Microsoft David Desktop` (`en-US`)
  - `Microsoft Zira Desktop` (`en-US`)
- **No Tamil TTS voice is locally installed on Windows.**
- In keeping with honesty and the ₹0 budget policy, **full human Tamil voice acting is NOT fabricated or claimed complete**. Instead, Mission 001 ships with a complete **Tamil + English subtitle framework** (`SubtitleManager.gd` + `dialogue_mission_001.json`) with `voice_path` slots and subtle procedural audio cue feedback, ready to drop in recorded `.ogg`/`.wav` Tamil voice acting files without changing code.

## 4. Zero-Cost & Play Store Notice
- Software, libraries, and local Windows/Android test builds cost **₹0**.
- **Google Play Store publishing** requires a separate one-time **\$25 USD** developer registration fee (not purchased).
