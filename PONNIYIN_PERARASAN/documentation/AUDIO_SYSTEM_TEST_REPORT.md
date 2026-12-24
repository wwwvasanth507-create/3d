# AUDIO SYSTEM TEST REPORT — பொன்னியின் பேரரசன் V3

**Date:** 2026-12-24  
**Test Scripts:** `tests/verify_audio_live.gd` (real Windows audio output!) & `tests/test_ponniyin_perarasan.gd` (headless asset/decode/integration)  
**Interactive Acceptance Scene:** `res://scenes/AudioTestScene.tscn` (accessible directly from Pause Menu → `ஒலி சோதனை / Audio Test Scene`)

## 1. Live Windows Output Device Verification (`verify_audio_live.gd`)

Executed on real Windows 11 audio device (`AUDIO_LIVE_EXIT=0`, **NOT** headless):

- **Output Device:** `Default` • **Mix Rate:** `48,000 Hz`
- Simultaneous playback triggered: `village_exploration.ogg` (`Music`), `village_day.ogg` (`Ambience`), `m001_veerapandi_1.ogg` (`ta`, `Dialogue`), `step_dirt` + `sword_impact_wood` (`SFX`), `mission_update` (`UI`).

| Bus | Measured Peak (`dBFS`) | Muted? | Audibility Status |
|---|---:|---|---|
| **`Master`** | **`+0.01 dBFS`** | `false` | **AUDIBLE** (vs V2 silent `-52 dBFS`!) |
| **`Dialogue`** | **`-1.83 dBFS`** | `false` | **AUDIBLE** (clear foreground Tamil voice) |
| **`SFX`** | **`-1.15 dBFS`** | `false` | **AUDIBLE** (crisp weapon impact & footsteps) |
| **`UI`** | **`-6.52 dBFS`** | `false` | **AUDIBLE** (warm bronze-bell cue) |
| **`Ambience`** | **`-19.95 dBFS`** | `false` | **AUDIBLE** (ducked `-5 dB` cleanly under voice) |
| **`Music`** | **`-21.27 dBFS`** | `false` | **AUDIBLE** (ducked `-11 dB` cleanly under voice) |

## 2. Automated Integration Checks (`test_ponniyin_perarasan.gd`, `V3_TEST_EXIT=0`)

- `[PP V3 OK] All 6 AudioBuses present (Master, Music, Dialogue, SFX, Ambience, UI)`
- `[PP V3 OK] Decoded 16/16 AI voice OGG files (ta + en)`
- `[PP V3 OK] Core SFX, Ambience & Original Music OGGs verified`
- `[PP V3 OK] Jaw lip-sync bone verified on Rajaraja rig`
- `[PP V3 OK] Language switch syncs AudioManager + subtitle_mode (EN <-> TA)`
- `[PP V3 OK] AudioTestScene.tscn loads cleanly`
- `[PP V3 OK] Mission 001 0->6 completed (+100 Pon) & Dialogue cinematic verified`

## 3. Root-Cause Resolution Summary

- **Why V2 had no audible sound:** `AmbientAudio.gd` emitted raw white noise at `0.018 * 0.65 * 0.20 = -52 dBFS` peak with zero AudioBus layout, zero `.ogg` voice files, zero SFX library, and zero music.
- **V3 fix:** Proper `default_bus_layout.tres`, loudness-normalized 24 kHz OGG Vorbis assets (50 files), Apache-2.0 Kokoro Tamil/English AI voices, dynamic music/ambience ducking, surface-aware footsteps, 3D emitters, persistent `AudioSettingsMenu.gd` (`user://audio_settings.json`), and live VU meters in `AudioTestScene.tscn`.
- **Android Hardware Note:** APK exports cleanly with all `.ogg`/`.tres`/`.json` assets packed; **physical Android speaker verification remains pending** (`adb devices` shows zero connected phones).
