# AUDIO & SUBTITLE REPORT — பொன்னியின் பேரரசன்

**Date:** 2026-12-24

## 1. Subtitle & Localization System (`SubtitleManager.gd` + `HUD.gd`)

- **Default:** Tamil + English bilingual subtitles (`subtitle_mode = 0`), switchable in Pause Menu to `தமிழ் மட்டும்` (`1`) or `English Only` (`2`).
- **Tamil font rendering:** `SystemFont` fallback chain `["Nirmala UI", "Noto Sans Tamil", "Latha", "Sans-Serif"]`. Verified crisp Tamil conjunct rendering in screenshots `01`–`09` on Windows 11 (`Nirmala.ttc`) — Android ships `Noto Sans Tamil` natively.
- **Evidence badges:** Every subtitle header renders color-coded historical classification:
  - Green: `[A] Historical Fact`
  - Blue: `[B] Reconstruction`
  - Amber: `[C] Fictional Dialogue`
- **Voice slot auto-loading:** Every dialogue line specifies `voice_path` (`res://audio/voices/m001_*.ogg`). `SubtitleManager.show_line()` automatically loads and plays the `.ogg` recording whenever the file is placed there.
- **Safe clearing:** `SubtitleManager.clear_subtitle()` stops any active voice playback and hides the bar cleanly on dialogue completion or skip.

## 2. Procedural Environmental & Foley Audio (`AmbientAudio.gd`)

Zero-cost real-time `AudioStreamGenerator` (22,050 Hz, skips cleanly in `--headless` mode, mute toggle in Pause Menu):
- Gentle modulated wind bed.
- **Distance-attenuated Kaveri river stream** (louder near `x = -28`, soft inland).
- Occasional birdsong chirps (silenced automatically in `Night` preset).
- **Footstep bursts** triggered by `RajarajaPlayer.gd` (`0.44 s` walk / `0.28 s` run).
- **Sword slash whoosh** triggered by `RajarajaPlayer.perform_sword_slash()`.

## 3. Missing Human Tamil Voice Recordings — Honest Disclosure

- **Status:** **NOT YET RECORDED.** Placeholder audio is **never** claimed to be final Tamil voice acting.
- **Local TTS check:** Windows 11 on this machine only ships `Microsoft David` and `Microsoft Zira` (`en-US`). No free offline Tamil voice engine is installed, and paid TTS APIs are strictly disallowed under the **₹0 budget policy**.
- **Required voice files (8 lines ready to drop into `godot/audio/voices/`):**
  1. `m001_veerapandi_1.ogg` (`[C]`, ~5.2 s)
  2. `m001_rajaraja_1.ogg` (`[C]`, ~4.8 s)
  3. `m001_veerapandi_2.ogg` (`[C]`, ~4.2 s)
  4. `m001_villager_concern.ogg` (`[C]`, ~4.8 s)
  5. `m001_canal_fact.ogg` (`[B]`, ~5.8 s)
  6. `m001_stele_fact.ogg` (`[A]`, ~7.8 s)
  7. `m001_training_done.ogg` (`[C]`, ~4.8 s)
  8. `m001_elder_complete.ogg` (`[C]`, ~6.5 s)
- **Additional ambience backlog:** Spatial wooden bullock cart creaking, market crowd murmur, temple bell (*ghanta*), oil-lamp crackle, and acoustic *veena*/*nadaswaram* cues (free/original recording required).
