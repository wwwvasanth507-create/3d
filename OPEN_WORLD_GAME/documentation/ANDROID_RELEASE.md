# Android Release & Publishing Guide

## 1. Cost Disclosure (Important)
- Developing, compiling, and sideloading Android `.apk` test builds is **₹0 (100% free)** using OpenJDK 17, Android SDK Command-Line Tools, and Godot 4 export templates.
- **Publishing on Google Play Store is NOT free**: Google requires a one-time **$25 USD** developer registration fee (outside our ₹0 budget). No registration has been purchased.
- You can freely install the generated **debug `.apk`** directly on your own Android phone over USB (`adb install`) or file transfer for testing.

## 2. Generating a Test APK
From repository root:
```powershell
powershell -ExecutionPolicy Bypass -File OPEN_WORLD_GAME/tools/build_android.ps1
```
Output: `OPEN_WORLD_GAME/builds/android/MeridianCoast.apk`

## 3. Preparing a Google Play AAB (When Ready)
1. Generate a **private release keystore** locally (never commit `.keystore` or passwords to Git):
   ```powershell
   keytool -genkeypair -v -keystore release.keystore -alias meridian_key -keyalg RSA -keysize 2048 -validity 10000
   ```
2. In Godot `export_presets.cfg`, set `gradle_build/export_format=1` (`.aab` Android App Bundle) and `gradle_build/use_gradle_build=true` (requires Android Build Template installed in `res://android/build`).
3. Provide release signing credentials via environment variables (`GODOT_ANDROID_KEYSTORE_RELEASE_PATH`, `GODOT_ANDROID_KEYSTORE_RELEASE_USER`, `GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD`).
4. Export `.aab` to `OPEN_WORLD_GAME/builds/android/MeridianCoast.aab`.
5. Test internally with `bundletool` or Play Console Internal Testing track once a developer account exists.

## 4. Mobile Performance Checklist
- [x] Automatic touch controls on Android (`TouchControls.gd`)
- [x] Low / Medium mobile graphics presets (`QualityManager.gd`)
- [x] Mobile-friendly renderer settings & ETC2/ASTC texture import option enabled
- [ ] Physical Android device testing (pending USB/ADB device connection)
- [ ] Thermal throttling soak test (30 min session on real phone)
