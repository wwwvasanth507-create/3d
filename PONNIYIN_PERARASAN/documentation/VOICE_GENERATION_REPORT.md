# VOICE GENERATION REPORT — பொன்னியின் பேரரசன் V3

**Date:** 2026-12-24  
**Command:** `C:\Users\wwwva\Tools\tts_venv\Scripts\python.exe tools/generate_all_dialogue_audio.py`  
**Config:** `tools/voice_config.json` • **Manifest:** `godot/localization/voice_manifest.json` • **Log:** `documentation/voice_generation.log`  
**Summary:** **`generated=16, skipped=0, failed=0` (`AI_VOICE_EXIT=0`, 0.0% clipping across all 16 files, 24 kHz mono OGG Vorbis)**

## Generated Dialogue Inventory (Mission 001: காவிரியின் மைந்தன்)

| Line ID | Character | Grade | Lang | Voice Profile | Filename | Duration | RMS | Peak | Size | Status |
|---|---|---|---|---|---|---:|---:|---:|---:|---|
| `veerapandi_1` | Captain Veerapandi | `[C]` | TA | `ta_male.pt` (`-0.2 st`, `1.03×`) | `godot/audio/voices/ta/m001_veerapandi_1.ogg` | 8.118 s | 0.2079 | 0.9310 | 61,934 B | OK |
| `veerapandi_1` | Captain Veerapandi | `[C]` | EN | `bm_daniel` (`0.0 st`, `1.00×`) | `godot/audio/voices/en/m001_veerapandi_1.ogg` | 7.725 s | 0.1436 | 0.9657 | 56,641 B | OK |
| `rajaraja_1` | Rajaraja Chola I | `[C]` | TA | `ta_male.pt` (`-1.8 st`, `0.94×`) | `godot/audio/voices/ta/m001_rajaraja_1.ogg` | 7.135 s | 0.1876 | 0.9045 | 55,272 B | OK |
| `rajaraja_1` | Rajaraja Chola I | `[C]` | EN | `bm_george` (`-0.6 st`, `0.93×`) | `godot/audio/voices/en/m001_rajaraja_1.ogg` | 8.660 s | 0.1673 | 0.9616 | 57,492 B | OK |
| `veerapandi_2` | Captain Veerapandi | `[C]` | TA | `ta_male.pt` (`-0.2 st`, `1.03×`) | `godot/audio/voices/ta/m001_veerapandi_2.ogg` | 5.642 s | 0.1866 | 0.9378 | 44,139 B | OK |
| `veerapandi_2` | Captain Veerapandi | `[C]` | EN | `bm_daniel` (`0.0 st`, `1.00×`) | `godot/audio/voices/en/m001_veerapandi_2.ogg` | 5.325 s | 0.1279 | 0.9690 | 38,812 B | OK |
| `villager_concern` | Village Farmer | `[C]` | TA | `ta_male.pt` (`+1.3 st`, `1.01×`) | `godot/audio/voices/ta/m001_villager_concern.ogg` | 6.685 s | 0.2035 | 0.9234 | 51,600 B | OK |
| `villager_concern` | Village Farmer | `[C]` | EN | `am_eric` (`+0.6 st`, `1.02×`) | `godot/audio/voices/en/m001_villager_concern.ogg` | 6.484 s | 0.1689 | 0.9610 | 43,263 B | OK |
| `canal_fact` | Narrator | `[B]` | TA | `ta_male.pt` (`+0.2 st`, `0.93×`) | `godot/audio/voices/ta/m001_canal_fact.ogg` | 10.514 s | 0.2051 | 0.9282 | 79,011 B | OK |
| `canal_fact` | Narrator | `[B]` | EN | `bm_lewis` (`0.0 st`, `0.94×`) | `godot/audio/voices/en/m001_canal_fact.ogg` | 12.925 s | 0.1044 | 0.9677 | 102,378 B | OK |
| `stele_fact` | Narrator | `[A]` | TA | `ta_male.pt` (`+0.2 st`, `0.93×`) | `godot/audio/voices/ta/m001_stele_fact.ogg` | 18.033 s | 0.2217 | 0.9246 | 132,882 B | OK |
| `stele_fact` | Narrator | `[A]` | EN | `bm_lewis` (`0.0 st`, `0.94×`) | `godot/audio/voices/en/m001_stele_fact.ogg` | 22.875 s | 0.1178 | 0.9679 | 183,420 B | OK |
| `training_done` | Captain Veerapandi | `[C]` | TA | `ta_male.pt` (`-0.2 st`, `1.03×`) | `godot/audio/voices/ta/m001_training_done.ogg` | 7.040 s | 0.2018 | 0.9370 | 54,109 B | OK |
| `training_done` | Captain Veerapandi | `[C]` | EN | `bm_daniel` (`0.0 st`, `1.00×`) | `godot/audio/voices/en/m001_training_done.ogg` | 6.125 s | 0.1463 | 0.9640 | 44,672 B | OK |
| `elder_complete` | Elder Kandan | `[C]` | TA | `ta_male.pt` (`-1.1 st`, `0.87×`) | `godot/audio/voices/ta/m001_elder_complete.ogg` | 12.885 s | 0.1994 | 0.8946 | 97,453 B | OK |
| `elder_complete` | Elder Kandan | `[C]` | EN | `bm_fable` (`-0.8 st`, `0.90×`) | `godot/audio/voices/en/m001_elder_complete.ogg` | 14.402 s | 0.1115 | 0.9717 | 98,924 B | OK |

## Repeatability

- Re-running `python tools/generate_all_dialogue_audio.py` skips existing valid OGG files automatically and generates **only newly added lines** (pass `--force` to regenerate all, `--lang ta|en` for single language).
- All 16 files decode cleanly inside Godot 4.8 (`test_ponniyin_perarasan.gd`: `[PP V3 OK] Decoded 16/16 AI voice OGG files (ta + en)`).
- Historical Notice: All invented screenplay lines (`[C]`) are AI-voiced fictional dialogue, never presented as authentic historical recordings or quotations.
