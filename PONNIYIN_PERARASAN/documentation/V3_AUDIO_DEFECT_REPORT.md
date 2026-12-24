# V3 AUDIO DEFECT REPORT — பொன்னியின் பேரரசன்

**Date:** 2026-12-24  
**Symptom Reported by Game Director:** *"Currently no sound is audible."*

## Complete Audio Pipeline Audit (15-Point Check)

| # | Check | Finding in V2 | Severity |
|---|---|---|---|
| 1 | Windows audio devices | 5 active audio devices reported `OK` (`Realtek High Definition Audio`, `NVIDIA HD Audio`, `Intel SST BT/USB`, `NVIDIA Virtual`). Hardware is functional. | OK |
| 2 | `default_bus_layout.tres` / Audio Buses | **MISSING.** Only Godot's raw `Master` bus existed — no `MUSIC`, `DIALOGUE`, `SFX`, `AMBIENCE`, or `UI` buses, no dialogue ducking, no per-bus settings. | **CRITICAL** |
| 3 | `AmbientAudio.gd` gain staging | **EFFECTIVELY SILENT (~`-52 dBFS`)!** Peak amplitude: `wind 0.018 * _volume 0.65 * (-14 dB = 0.20) = 0.0023` linear! Birdsong peaked around `0.007` linear (`-43 dBFS`). Literally inaudible on normal laptop speakers. | **CRITICAL** |
| 4 | `AmbientAudio.gd` playback init | Called `_player.play()` inside `_ready()` without priming or verifying audio playback state, without buffer length tuning (`0.12 s`), and used raw white noise (`randf()*2-1`) without low-pass filtering (hiss, not wind/river). | HIGH |
| 5 | Voice dialogue audio files (`res://audio/voices/*.ogg`) | **0 files existed.** `SubtitleManager.gd` referenced `m001_*.ogg` paths that were never generated. | **CRITICAL** |
| 6 | English dialogue audio files | **0 files existed.** No language-aware voice switcher (`ta` vs `en`). | **CRITICAL** |
| 7 | Surface-aware footsteps | Single crude noise burst; no dirt / stone / wood surface detection. | HIGH |
| 8 | Weapon & combat SFX | Single crude noise burst on slash; no distinct sword draw, swing, wood training-post impact, shield block/parry, hit reaction, or NPC interact cue. | HIGH |
| 9 | Background music | **0 tracks existed.** No Carnatic/South-Indian-inspired original score, no state transitions, no dialogue ducking. | **CRITICAL** |
| 10 | UI sound effects | **0 UI sounds existed** (menu open/close, button click, mission update, save confirmation, error chime). | HIGH |
| 11 | 3D positional ambience | No `AudioStreamPlayer3D` emitters at Kaveri canal, temple precinct, market stalls, or moving bullock cart. | MEDIUM |
| 12 | Lip-sync & voice-synced duration | Dialogue used hardcoded JSON seconds rather than actual decoded audio file duration; characters had no jaw/speaking animation synced to voice amplitude. | HIGH |
| 13 | Audio Settings & Language UI | Pause Menu only had a single `Ambient Audio: ON/MUTED` button. No Master/Music/Dialogue/SFX/Ambience/UI sliders, no Test Audio button, no saved audio config, no unified Tamil/English voice+UI+subtitle switcher. | **CRITICAL** |
| 14 | Export filters (`export_presets.cfg`) | Only `*.json` in `include_filter`; need to verify `.ogg` and `.wav` imported `.oggvorbisstr`/`.sample` streams pack cleanly into Windows EXE and Android APK. | MEDIUM |
| 15 | Local TTS availability | Windows only has `Microsoft David`/`Zira` (`en-US`), no `ffmpeg` or Python audio libs installed yet. **Found ungated Apache-2.0 solutions:** `ragunath-ravi/Kokoro-82M-Tamil` (Tamil) & `hexgrad/Kokoro-82M` (multi-speaker English) + `espeakng-loader`! | SOLVED |
