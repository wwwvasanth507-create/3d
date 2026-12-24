# MISSION 001 REPORT — காவிரியின் மைந்தன் (*THE SON OF KAVERI*)

**Date:** 2026-12-24  
**Data File:** `godot/localization/dialogue_mission_001.json` (packed into `.pck`/`.exe`/`.apk` via `include_filter="*.json"`)  
**Cinematic Controller:** `godot/world/CinematicDirector.gd`

## 1. Historical Classification Notice

- **Mission narrative & characters Captain Veerapandi, Elder Kandan, Village Farmer:** **[C] Fictional screenplay/gameplay** set inside a historically informed Chola village reconstruction **[B]** (~1008 CE). No dialogue line is presented as a documented historical quotation.
- **Kaveri irrigation agriculture note (`canal_fact`):** **[B] Historically informed reconstruction.**
- **Granite Inscription Stele (`stele_fact`):** **[A] Documented historical fact** — Brihadisvara Temple consecration (1010 CE, 25th regnal year, *South Indian Inscriptions Vol. II*) and Larger Leiden Copper Plates (Anaimangalam grant to Buddhist Chudamani Vihara, Nagapattinam).

## 2. Playable Scene-by-Scene Sequence

| Scene | Implementation | Verified |
|---|---|---|
| **01 — Establishing Shot** | `CinematicDirector.play_intro_sequence()` slowly dollies down the village street showing houses A/B/C, market, villagers, bullock cart, *Rajarajan Tiruvasal*, and *Sri Vimana*. Skippable with `Space`/`Enter`. | Yes (automated skip + restore test) |
| **02 — Player Introduction** | Smooth sweep behind Rajaraja + subtle bottom-third fade banner `காவிரியின் மைந்தன்` / `THE SON OF KAVERI` (`HUD.show_mission_title()`, never blocks center). | Yes |
| **03 — Exploration** | Free third-person movement, `C` 3-mode damped camera, `F2` 3 appearance variants, `L` 5 time-of-day presets, living NPC patrols, rolling cart. | Yes |
| **04 — Captain Location** | Captain Veerapandi stationed at `(-2.6, 0.02, 16.5)` in distinct bronze officer armor/helm/shield/spear. Proximity pill `[E] தளபதி வீரபாண்டி — பேச / Captain Veerapandi` appears **only** within `4.4 m` (verified in `06_npc_interaction_prompt.png`). | Yes |
| **05 — Interaction Cinematic** | Pressing `E` locks movement safely, rotates both characters to face each other, runs **4-shot camera coverage** (Establishing Two-Shot → OTS Captain→Rajaraja → Reverse OTS Rajaraja→Captain → Pull-back return) with the exact 3 Tamil screenplay lines (`veerapandi_1`, `rajaraja_1`, `veerapandi_2`). Skippable anytime via `Space`/`Enter`. Verified visually in `07_dialogue_cinematic.png`. | Yes |
| **06 — Mission Update** | Cleanly advances `0 → 1` displaying `புதிய குறிக்கோள் / ஊர்மக்களிடம் பேசுங்கள்` (`Speak with the villagers`). | Yes |
| **07 — Return & Full Progression** | Unlocks player & restores main camera. Full Mission 001 chain tested headlessly: `0` Veerapandi → `1` Farmer (`villager_concern`) → `2` Kaveri Canal `[B]` → `3` Inscription Stele `[A]` → `4` Training Post (`3` sword hits) → `5` Elder Kandan → `6` Complete (`+100 பொன்`, total `300 Pon`). | Yes (`TEST_EXIT=0`) |

## 3. Exact Screenplay Lines Embedded in `dialogue_mission_001.json` (Grade `[C]`)

1. **`veerapandi_1`:** *"அரசே, காவிரிக் கரையோரத்தில் சில சிக்கல்கள் இருப்பதாக ஊர்மக்கள் தெரிவிக்கின்றனர். அவர்களின் குறைகளை நேரில் கேட்டறிய வேண்டுகிறேன்."*
2. **`rajaraja_1`:** *"மக்களின் வாழ்வும் நாட்டின் வளமும் ஒன்றோடொன்று இணைந்தவை. முதலில் அவர்களின் நிலையை அறிந்து கொள்வோம்."*
3. **`veerapandi_2`:** *"அரசே, வழிகாட்டுகிறேன். ஊர்மக்களிடம் பேசுவதற்கு அவர்கள் காத்திருக்கிறார்கள்."*

## 4. Persistence & HUD

- Save/Load (`F5`/`F9`, version `2` JSON) persists `player_pos`, `health`, `stamina`, `pon_gold`, `mission_stage`, `training_hits`, `mission_complete`, `subtitle_mode`, `appearance_variant`, `quality`, and `time_preset`. Roundtrip verified in `test_ponniyin_perarasan.gd`.
- FPS/VRAM/RAM/draw metrics removed from normal player HUD and placed in developer-only `DebugPanel.gd` toggled with `F3`.
