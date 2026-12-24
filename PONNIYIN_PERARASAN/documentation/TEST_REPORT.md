# Test Report — *Ponniyin Perarasan* Milestone 0.1.0

**Date:** 2026-12-24 | **Blender:** `5.3.1` | **Godot:** `4.8.stable.official.6b1d9928d`

## 1. Blender Headless Pipeline (`build_chola_village.py`)
- **Result:** PASS (`1.51s`, `all_valid=True`)
- `rajaraja_chola.glb`: `2,432 tris`, `239,384 bytes` (`Idle`, `Walk`, `Run`, `Jump`, `Slash`)
- `chola_house_thinnai.glb`: `380 tris`, `25,340 bytes`
- `chola_inscription_stele.glb`: `348 tris`, `17,772 bytes`
- `training_post.glb`: `200 tris`, `12,896 bytes`
- `oil_lamp_vilakku.glb`: `212 tris`, `9,172 bytes`
- Master scene saved: `blender/environments/thanjavur_village_scene.blend`

## 2. Godot 4.8 Import & Integration Test (`test_ponniyin_perarasan.gd`)
- **Result:** PASS (`PP_TEST_EXIT=0`, zero errors)
- 12/12 `.glb` models imported cleanly.
- Rajaraja animations verified: `["Idle", "Jump", "Run", "Slash", "Walk"]`.
- World anchors verified: `DeltaGround`, `KaveriCanal`, `NPC_Veerapandi`, `KaveriBankAnchor`, `InscriptionStele`, `TrainingPost`, `NPC_ElderKandan`, `HUD`, `PauseMenu`, `TouchControls`.
- Inscription stele subtitle confirmed as **`[A]` Historical Fact**.
- **MISSION 001: காவிரியின் மைந்தன்** full progression (0 → 1 → 2 → 3 → 3 sword strikes → 4 → 5, `+100 Pon` reward): **PASS**.
- Save/Load JSON roundtrip (`pon_gold = 300`): **PASS**.

## 3. Build Verification
- **Windows Executable (`PonniyinPerarasan.exe`):** `101.14 MB`, embedded PCK (includes `rajaraja_chola.glb` & `dialogue_mission_001.json`), headless launch **`WIN_EXIT=0`** — **PASS**.
- **Android Debug APK (`PonniyinPerarasan.apk`):** `27.71 MB`, aligned, signed, **`APKSIGNER_EXIT=0`** — **PASS**.
- **Untested / Pending:** Interactive GPU visual playthrough, physical Android phone test (no ADB device connected), and real recorded Tamil voice acting files (framework ready).
