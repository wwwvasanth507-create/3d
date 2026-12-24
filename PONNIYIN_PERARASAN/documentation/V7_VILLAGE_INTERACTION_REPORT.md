# V7 Farmer Interaction & Village Visual Enrichment Report

**Files Changed:** `godot/localization/dialogue_mission_001.json`, `tools/voice_config.json`, `godot/world/CholaVillageWorld.gd`, `godot/world/CinematicDirector.gd`, `godot/ui/HUD.gd`, `blender/scripts/build_chola_houses_v5.py`

---

## 1. Multi-Line Farmer Interaction Workflow (`[E]` Prompt -> Dialogue -> Gameplay)
1. **Proximity Prompt & Facing:** Approaching `NPC_Farmer` displays `[E] ஊர் உழவர் — பேச / Talk with Village Farmer`. Pressing `E` locks movement cleanly (`set_cinematic_lock(true)`), turns Rajaraja and the Farmer to face each other (`face_point`), and transitions cleanly to OTS dialogue framing (`06_farmer_interaction_dialogue.png`).
2. **Bilingual Dialogue & Evidentiary Labeling (`[C]` Fictional Dialogue):**
   - `villager_concern` (`Village Farmer`, `ta` & `en`)
   - `rajaraja_farmer_reply` (`Rajaraja Chola I`, `ta`: *7.953 s, 25.1 dB SNR*; `en`: *9.20 s, 26.4 dB SNR*)
   - `farmer_daily_2` (`Village Farmer`, `ta`: *7.303 s, 24.2 dB SNR*; `en`: *6.15 s, 25.1 dB SNR*)
3. **Playback Controls & Return:** Players can advance one line with `[E]` / `Left Click` (`advance_shot()`) or skip the dialogue cleanly with `[Space]` / `[Enter]` (`skip_active()`), unlocking movement and restoring third-person camera (`SpringArm3D`) + Mission 001 stage progression (`1 -> 2`).

---

## 2. Village Prop & HUD Polish
- Added grounded agricultural baskets, stacked grain bundles, cloth rolls, courtyard benches, and ceramic/brass household pots snapped flush to `_terrain_height(x, z)`.
- Replaced mismatched wide floor basket group carried by workers with single handheld woven `carry_basket.glb` (`484 tris`) + cleared empty HUD toast state cleanly (`_show_toast("")`).
- **Remaining Limitations:** Dialogue progression mirrors `AudioManager.voice_language` (`ta`/`en`) and `GameState.subtitle_mode`; additional non-quest Ambient Villagers/Merchants remain ambient performers (`Speak`/`FarmWork`/`CarryHold`) without individual dialogue trees.
