# Voice Generation Manifest Summary — Phase 4 (`0.4.0`)

**Machine Manifest:** [`godot/localization/voice_manifest.json`](../godot/localization/voice_manifest.json) (`schema_version: 2`)  
**Generator Script:** `tools/generate_dialogue_audio.py`  
**Config:** `tools/voice_config.json`  
**Masters / Runtime Format:** 44,100 Hz mono WAV masters (`tools/_wav_masters/{ta,en}/`) & OGG Vorbis q6 (`godot/audio/voices/{ta,en}/`)  
**Licenses:** Apache 2.0 (`Jeyaram-K/piper-tamil-voices` ValluvarNeural for Tamil; `hexgrad/Kokoro-82M` multi-speaker for English)

| Line ID | Speaker & Role | Grade | Tamil Engine | TA Dur (s) | TA SNR (dB) | TA ZCR | TA HF>5.5kHz | TA OGG (B) | EN Engine | EN Dur (s) | EN SNR (dB) | EN OGG (B) | Clip % | Status |
|---|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| `veerapandi_1` | Captain Veerapandi | `[C]` | `piper_valluvar_v4` | 8.069 | 24.3 | 0.0396 | 0.0010 | 84,505 | `kokoro_en_v4` (`bm_daniel`) | 6.950 | 24.0 | 73,085 | 0.0 | **OK** |
| `rajaraja_1` | Rajaraja Chola I | `[C]` | `piper_valluvar_v4` | 6.490 | 25.5 | 0.0237 | 0.0002 | 66,315 | `kokoro_en_v4` (`bm_george`) | 7.875 | 25.8 | 79,730 | 0.0 | **OK** |
| `veerapandi_2` | Captain Veerapandi | `[C]` | `piper_valluvar_v4` | 5.062 | 24.9 | 0.0364 | 0.0010 | 57,226 | `kokoro_en_v4` (`bm_daniel`) | 4.225 | 23.9 | 45,036 | 0.0 | **OK** |
| `villager_concern` | Village Farmer | `[C]` | `piper_valluvar_v4` | 6.014 | 23.7 | 0.0384 | 0.0013 | 63,832 | `kokoro_en_v4` (`am_eric`) | 5.725 | 24.3 | 56,438 | 0.0 | **OK** |
| `canal_fact` | Kaveri Narrator | `[B]` | `piper_valluvar_v4` | 9.880 | 24.5 | 0.0359 | 0.0009 | 105,415 | `kokoro_en_v4` (`bm_lewis`) | 12.300 | 22.7 | 130,581 | 0.0 | **OK** |
| `stele_fact` | Inscription Narrator | `[A]` | `piper_valluvar_v4` | 18.855 | 24.4 | 0.0373 | 0.0009 | 192,409 | `kokoro_en_v4` (`bm_lewis`) | 21.975 | 22.5 | 253,496 | 0.0 | **OK** |
| `training_done` | Captain Veerapandi | `[C]` | `piper_valluvar_v4` | 6.397 | 24.4 | 0.0408 | 0.0011 | 69,034 | `kokoro_en_v4` (`bm_daniel`) | 5.100 | 23.9 | 56,118 | 0.0 | **OK** |
| `elder_complete` | Elder Kandan | `[C]` | `piper_valluvar_v4` | 12.945 | 25.0 | 0.0273 | 0.0003 | 127,843 | `kokoro_en_v4` (`bm_fable`) | 11.725 | 22.1 | 125,823 | 0.0 | **OK** |

## Repeatable Command Usage
```powershell
C:\Users\wwwva\Tools\tts_venv\Scripts\python.exe PONNIYIN_PERARASAN\tools\generate_dialogue_audio.py
```
- Reads all `godot/localization/dialogue_*.json` files incrementally.
- Skips already-verified V4 WAV+OGG pairs unless `--force` is supplied.
- Re-syncs `CinematicDirector.gd` shot durations automatically at runtime via `AudioManager.get_voice_duration(line_id)`.
