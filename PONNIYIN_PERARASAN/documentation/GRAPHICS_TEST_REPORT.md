# Graphics Test Report — V1 (*Ponniyin Perarasan*)

**Date:** 2026-12-24 | **Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` VRAM), `15.63 GB` RAM, Windows 11.

## Automated Checks Performed
1. **Blender 5.3.1 asset generation (`build_chola_characters.py` + `build_chola_world_assets.py`):** **PASS** (5/5 characters, 21/21 world assets, 51/51 `1024px` PBR maps, 0 errors).
2. **Godot 4.8 asset import scan:** **PASS** (0 missing resources, 0 shader errors).
3. **Functional regression test (`test_ponniyin_perarasan.gd`):** **PASS (`REG_TEST_EXIT=0`)**:
   - All **19 animations** verified imported: `["Block", "Death", "Dodge", "HitReact", "Idle", "Interact", "Jump", "LookAround", "Parry", "Recover", "Run", "Slash", "Slash2", "StartMove", "StopMove", "SwordDraw", "TurnL", "TurnR", "Walk"]`.
   - Complete **MISSION 001: காவிரியின் மைந்தன்** progression + `+100 Pon` reward verified.
   - `[A]`-graded inscription stele subtitle & Tamil/English rendering verified.
   - Save/Load JSON roundtrip verified.
4. **Live Vulkan Forward+ GPU screenshot capture (`capture_v1_screenshots.gd`):** **PASS (`SHOT_EXIT=0`, `RECAPTURE_EXIT=0`)**:
   - Visually inspected all 5 real `1280×720` screenshots with `read_file` across `Golden Evening`, `Morning`, `Afternoon`, `HIGH`, `MEDIUM`, and `LOW`.
   - Fixed 6 visual defects discovered during live inspection and recaptured to confirm every fix.
5. **Android-compatible preset:** `LOW` preset visually verified; `gl_compatibility` + `ETC2/ASTC` texture compression + reduced `MultiMesh` grass (`260` vs `1,400`) + touch controls configured. Physical Android phone test pending USB device connection.
