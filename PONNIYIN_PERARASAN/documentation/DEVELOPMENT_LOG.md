# Development Log — *Ponniyin Perarasan* (பொன்னியின் பேரரசன்)

## 2026-12-24 — Milestone 0.1.0 (Phases 1–11 Initial Prototype)
- **Phase 1–2 (System Inspection & Reuse):** Re-verified live Windows 11 laptop (`Intel Core 5 210H`, `15.63 GB RAM`, `RTX 4050 6 GB`, `326.33 GB free`). Reused existing zero-cost portable tools (Blender `5.3.1`, Godot `4.8-stable` + templates, Python `3.12.10`, Git `2.56.1`, OpenJDK `17.0.21.1+2`, Android SDK `35`/`36.1.0`). Checked Windows TTS voices (`David`, `Zira` en-US only — no local Tamil voice installed).
- **Phase 3–4 (CLI Automation):** Verified Blender headless `bpy` execution (`1.51s`) and Godot 4.8 headless import & test execution.
- **Phase 5 (Structure & Historical Research):** Created complete `PONNIYIN_PERARASAN/` directory layout alongside preserved `OPEN_WORLD_GAME/`. Compiled primary-source dossiers (`SII Vol. II`, Larger Leiden Plates, Tiruvalangadu Plates, Kaveri delta, Nagapattinam Chudamani Vihara, northern Sri Lanka 993 CE) with explicit **`[A]`/`[B]`/`[C]` evidence grading**.
- **Phase 6 (Blender Chola Village):** Built `build_chola_village.py`, generated `rajaraja_chola.glb` (with `Idle`/`Walk`/`Run`/`Jump`/`Slash`), `chola_house_thinnai.glb`, `chola_inscription_stele.glb`, `training_post.glb`, `oil_lamp_vilakku.glb`, and master scene `thanjavur_village_scene.blend`.
- **Phase 7–9 (Godot 4.8 Prototype & MISSION 001):** Built standalone self-contained project with `RajarajaPlayer.gd` (movement + sword slash combo), `TrainingPost.gd`, `CholaVillageWorld.gd`, `SubtitleManager.gd` (bilingual Tamil/English subtitles + `[A]`/`[B]`/`[C]` badges + `.ogg` voice slots), Tamil-first HUD, pause menu (with subtitle mode toggle), Android touch controls, and Save/Load. Completed **MISSION 001: காவிரியின் மைந்தன்** end-to-end in automated testing (`PP_TEST_EXIT=0`).
- **Phase 10–11 (Builds):** Exported `PonniyinPerarasan.exe` and signed `PonniyinPerarasan.apk`.

## 2026-12-24 — Graphics Transformation V1 (Major Visual Overhaul)
- Audited live baseline screenshot (`backups/baseline_before_v1.jpg`, `143 FPS`) and preserved v0.1.0 builds (`backups/v0.1.0_builds/`).
- Generated `17` seamless `1024×1024` PBR texture sets (`51` PNGs: albedo + tangent normal + roughness).
- Rebuilt anatomical **Rajaraja Chola I** (`6,608 tris`, **19 animations**) + 4 distinct detailed NPCs + 21 upgraded PBR architecture/prop/foliage `.glb` assets.
- Replaced flat plane ground & box water with sculpted `240×240 m` terrain (`terrain_chola.gdshader`), sunken Kaveri canal (`water_kaveri.gdshader`), granite *padithurai* steps, `1,400` GPU `MultiMesh` grass tufts, custom atmospheric cloud sky (`sky_chola.gdshader`), ACES Filmic lighting (`Morning` / `Afternoon` / `Golden Evening` on `L`), `SSAO`, `ReflectionProbe`, smooth damped camera (`C`), zero obstructing center `Label3D`.
- Captured and visually inspected real Vulkan Forward+ screenshots on RTX 4050; fixed 6 real visual defects (stiff cape → curved shawl, bulging eyes → eyelids, detached sword → connected hilt/blade, disappearing palm leaflets → manifold double-sided blades, blocky mint shrubs → botanical sprays, backward spawn → facing Gopuram).
- Verified live benchmarks: **`HIGH: 165 FPS`**, **`MEDIUM: 146 FPS`**, **`LOW: 60 FPS (cap)`**, `VRAM: 1646.7 MB`, `StaticRAM: 111.5 MB`.
- Regression test **`REG_TEST_EXIT=0`**, rebuilt `PonniyinPerarasan.exe` (`171.21 MB`, `WIN_EXIT=0`) & `PonniyinPerarasan.apk` (`97.9 MB`, `APKSIGNER_EXIT=0`).

## 2026-12-24 — Production Phase 2: Graphics V2 Complete (`0.2.0`)
- Preserved V1 builds in `backups/v1.0_builds/PonniyinPerarasan_V1.{exe,apk}` and completed 6 Phase 1 audit reports.
- Generated V2 PBR material additions/refinements (21 complete 1024×1024 sets), 9 V2 rigged characters (incl. Everyday/Ceremonial/Battle-Ready Rajaraja variants, 19 animations each), modest 3-tier `gopuram_rajarajan.glb`, Houses B & C, market props, and rolling bullock cart parts.
- Integrated `AmbientAudio.gd`, `LivingNPC.gd`, `MovingCart.gd`, `CinematicDirector.gd` (skippable Scene 01/02 intro & Scene 05 4-shot Captain Veerapandi dialogue with exact Tamil screenplay lines `[C]`), `DebugPanel.gd` (`F3`), updated `GameState.gd` (Mission 001 stages 0–6, appearance variants), `RajarajaPlayer.gd`, `CholaVillageWorld.gd`, `HUD.gd`, and `PauseMenu.gd`.
- Ran real RTX 4050 screenshot QA (`01`–`09`), catching and fixing 5 visual defects: dark Nandi sphere → sculpted seated granite Nandi; `chola_house_c.glb` wing roof poke-through; split scabbard clipping through hip + lowered resting sword pitch; neck-jaw pinch crease & eye/joint proportions; Nandi pavilion overlap with *gopuram* (widened terrain to `320×320 m`, moved temple to `z = -110.0` with open `9.5 m` *prakara* courtyard).
- Verified `test_ponniyin_perarasan.gd` (`TEST_EXIT=0`), `HIGH` **148.8 FPS** (`2,173.2 MB` VRAM), `MEDIUM` **147.1 FPS**, `LOW` **60.0 FPS** cap.
- Rebuilt & verified `builds/windows/PonniyinPerarasan.exe` (`232.46 MB`, smoke exit `0`) and signed `builds/android/PonniyinPerarasan.apk` (`159.24 MB`, `versionCode=2`, `apksigner` exit `0`).
- Published 7 required V2 completion reports (`GRAPHICS_V2_COMPLETION_REPORT.md`, `CHARACTER_V2_REPORT.md`, `ENVIRONMENT_V2_REPORT.md`, `MISSION_001_REPORT.md`, `AUDIO_SUBTITLE_REPORT.md`, `PERFORMANCE_V2_REPORT.md`, `KNOWN_ISSUES.md`).
