# V6 Existing Features Inventory (Preservation Baseline)

All features listed below are verified working in `v5.0-baseline` and **must remain intact** throughout V6 upgrades:

- **Gameplay & Mission Loop:**
  - Third-person character controller (`RajarajaPlayer.gd`): walk (`4.4 m/s`), sprint (`7.9 m/s`), stamina drain/regen, jump, sword combo (`Slash`/`Slash2`), parry/block (`Parry`), directional dodge (`Dodge`), camera distance toggle (`C`, 3 modes), mouse capture & orbit, time-of-day cycling (`L`), royal appearance swapping (`F2`, 3 variants).
  - **Mission 001 (`காவிரியின் மைந்தன்` — Stage 0→6):** Speak with Captain Veerapandi → Speak with Villagers → Inspect Kaveri Canal (`[B]`) → Read Granite Stele (`[A]`) → Strike Training Post `3×` → Speak with Elder Kandan (`+100 பொன்` reward).
  - Save / Load JSON persistence (`user://ponniyin_perarasan_save.json`, `F5`/`F9`).
- **UI & Mobile:**
  - Bilingual Tamil + English subtitle framework (`SubtitleManager.gd`) with `[A]`/`[B]`/`[C]` historical accuracy labels & 3 subtitle display modes.
  - Compact top-left status & top-right mission HUD (`HUD.gd`), `PauseMenu.gd`, `AudioSettingsMenu.gd`, `TouchControls.gd` (Android), and `DebugPanel.gd` (`F3`).
- **Audio & Localization:**
  - 7-bus mixer (`Master`, `Dialogue`, `Music`, `Ambience`, `Footsteps`, `Combat`, `UI`) with automatic music/ambience ducking.
  - 16 synced Tamil & English dialogue lines (`voice_manifest.json`), 16 4-surface footsteps (`dirt`/`stone`/`grass`/`wood`), sword/cloth/UI SFX, 3D positional river/temple/market/cart audio, and 11 orchestral cues.
- **Automated Verification & Exports:**
  - `test_ponniyin_perarasan.gd`, `verify_audio_live.gd`, `capture_v5_screenshots.gd`, `Windows Desktop` `.exe` & signed `Android` `.apk`.
