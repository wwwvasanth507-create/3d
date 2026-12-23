# Installation Guide — Zero-Cost Portable User-Space Setup

Because Windows was running without Administrator elevation (`IsAdmin: False`), all tools are installed cleanly into user-writable directories under `C:\Users\wwwva\Tools\` using **official upstream releases** (zero UAC elevation, zero paid software, zero system modifications).

| Tool | Source | Install Location | Cost |
|---|---|---|---|
| **Git 2.56.1** | Pre-installed | `C:\Program Files\Git\cmd\git.exe` | ₹0 |
| **Blender 5.3.1** | `download.blender.org` official `.zip` | `C:\Users\wwwva\Tools\blender\` | ₹0 |
| **Godot 4.8-stable** | `github.com/godotengine/godot` official `.zip` | `C:\Users\wwwva\Tools\godot\` | ₹0 |
| **Godot 4.8 Export Templates** | Official `.tpz` (Windows + Android) | `%APPDATA%\Godot\export_templates\4.8.stable\` | ₹0 |
| **Python 3.12.10** | `winget` (`--scope user`) | `%LOCALAPPDATA%\Programs\Python\Python312\` | ₹0 |
| **Eclipse Temurin OpenJDK 17** | `api.adoptium.net` official `.zip` | `C:\Users\wwwva\Tools\jdk17\` | ₹0 |
| **Android SDK cmdline-tools** | `dl.google.com/android/repository/` | `C:\Users\wwwva\Tools\android-sdk\` | ₹0 |

## Notes
- `OPEN_WORLD_GAME/tools/env_paths.ps1` automatically resolves all tool locations regardless of system `PATH`.
- To avoid modifying system security settings or requiring elevation, no registry or system-wide `PATH` edits were forced.
- Optional **FFmpeg** can be installed later as a portable zip into `C:\Users\wwwva\Tools\ffmpeg\` if video/audio transcoding is needed.
