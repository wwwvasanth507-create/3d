# Build & Run Guide — *Meridian Coast*

## Prerequisites (Configured Automatically)
- Blender 5.3.1 (portable in `C:\Users\wwwva\Tools\blender`)
- Godot 4.8-stable + Export Templates (portable in `C:\Users\wwwva\Tools\godot`, templates in `%APPDATA%\Godot\export_templates\4.8.stable`)
- Python 3.12 (per-user install)
- OpenJDK 17 (Temurin portable in `C:\Users\wwwva\Tools\jdk17`)
- Android SDK command-line tools (portable in `C:\Users\wwwva\Tools\android-sdk`)

## 1. Regenerate 3D Assets from Blender
```powershell
powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_assets.ps1
```
Generates procedural tileable PBR textures and exports all `.glb` models to `OPEN_WORLD_GAME/godot/assets/models/`, writing a validated manifest to `OPEN_WORLD_GAME/blender/assets/asset_manifest.json`.

## 2. Run Automated Validation & Smoke Tests
```powershell
powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/run_tests.ps1
```

## 3. Build Windows Playable Executable
```powershell
powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_windows.ps1
```
Output: `OPEN_WORLD_GAME/builds/windows/MeridianCoast.exe` (self-contained with embedded `.pck`).

## 4. Build Android Debug APK (Testing)
```powershell
powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_android.ps1
```
Output: `OPEN_WORLD_GAME/builds/android/MeridianCoast.apk`
Install to connected USB Android phone:
```powershell
C:\Users\wwwva\Tools\android-sdk\platform-tools\adb.exe install -r OPEN_WORLD_GAME/builds/android/MeridianCoast.apk
```
