# V6 Tamil & English AI Voice Quality Report

**Pipeline:** `tools/generate_dialogue_audio.py` (`tools/voice_config.json`, `godot/localization/dialogue_mission_001.json`)  
**Log Source:** `documentation/voice_generation.log` (run `2026-12-24 12:13:07–12:14:04`, **0 failures**)

---

## 1. Root Cause of V5 Metallic Distortion & Literal Symbol Reading
1. **Pitch-Shift Artifact:** Previous `asetrate`/`atempo` resampling introduced metallic ringing and high-frequency aliasing on deep character voices.
2. **Literal Punctuation/Symbols:** Direct TTS feeding of UI tags caused Piper/Kokoro to read `"[A]"`, `"[B]"`, `"[C]"`, and `"+100"` literally.

---

## 2. V6 Formant-Preserved Solution (`librubberband`)
- Switched FFmpeg filter chain inside `tools/generate_dialogue_audio.py` to `ffmpeg-win-x86_64-v9.0.2.exe` with `--enable-librubberband`:
  `rubberband=pitch=<ratio>:formant=preserved:pitchq=quality`, followed by `-15.5 LUFS` EBU R128 loudness normalization.
- Added clean spoken overrides (`tts_ta`, `tts_en`) in `godot/localization/dialogue_mission_001.json` (e.g., speaking *"நூறு பொன் வழங்கப்பட்டது"* naturally instead of `"+100 Pon"`).
- Distinct character voice profiles (`piper_valluvar_v6_rb` Tamil, `kokoro_en_v6_rb` English): **Rajaraja Chola I**, **Captain Veerapandi**, **Village Farmer**, **Elder Kandan**, and **Historical Narrator**.

---

## 3. Observed Post-Generation Audio Quality Metrics (16/16 Files)
| Dialogue Line | Language / Engine | Duration | SNR (dB) | Zero-Crossing Rate | HF Noise Ratio |
|---|---|---:|---:|---:|---:|
| `m001_veerapandi_1.ogg` | `ta` / `piper_valluvar_v6_rb` | 7.721 s | 24.9 dB | 0.0428 | 0.0013 |
| `m001_veerapandi_1.ogg` | `en` / `kokoro_en_v6_rb` | 6.950 s | 24.3 dB | 0.0565 | 0.0096 |
| `m001_rajaraja_1.ogg` | `ta` / `piper_valluvar_v6_rb` | 6.659 s | 26.0 dB | 0.0314 | 0.0002 |
| `m001_rajaraja_1.ogg` | `en` / `kokoro_en_v6_rb` | 7.925 s | 25.8 dB | 0.0775 | 0.0109 |
| `m001_veerapandi_2.ogg` | `ta` / `piper_valluvar_v6_rb` | 5.074 s | 25.4 dB | 0.0500 | 0.0013 |
| `m001_veerapandi_2.ogg` | `en` / `kokoro_en_v6_rb` | 4.225 s | 24.5 dB | 0.0537 | 0.0103 |
| `m001_villager_concern.ogg` | `ta` / `piper_valluvar_v6_rb` | 5.921 s | 23.8 dB | 0.0495 | 0.0012 |
| `m001_villager_concern.ogg` | `en` / `kokoro_en_v6_rb` | 5.725 s | 24.7 dB | 0.0665 | 0.0028 |
| `m001_canal_fact.ogg` | `ta` / `piper_valluvar_v6_rb` | 7.779 s | 24.9 dB | 0.0426 | 0.0010 |
| `m001_canal_fact.ogg` | `en` / `kokoro_en_v6_rb` | 7.950 s | 23.3 dB | 0.0651 | 0.0107 |
| `m001_stele_fact.ogg` | `ta` / `piper_valluvar_v6_rb` | 15.348 s | 24.7 dB | 0.0430 | 0.0010 |
| `m001_stele_fact.ogg` | `en` / `kokoro_en_v6_rb` | 17.300 s | 23.1 dB | 0.0601 | 0.0089 |
| `m001_training_done.ogg` | `ta` / `piper_valluvar_v6_rb` | 6.374 s | 25.1 dB | 0.0491 | 0.0020 |
| `m001_training_done.ogg` | `en` / `kokoro_en_v6_rb` | 5.100 s | 24.2 dB | 0.0553 | 0.0091 |
| `m001_elder_complete.ogg` | `ta` / `piper_valluvar_v6_rb` | 8.845 s | 24.8 dB | 0.0350 | 0.0004 |
| `m001_elder_complete.ogg` | `en` / `kokoro_en_v6_rb` | 7.825 s | 22.8 dB | 0.0697 | 0.1177 |

**Direct Listening Verification:** `ta/m001_rajaraja_1.ogg` (deep warm baritone), `ta/m001_villager_concern.ogg` (lighter distinct rural register), and `ta/m001_elder_complete.ogg` (*"நூறு பொன் வழங்கப்பட்டது"*) verified directly for clean articulation without metallic crackling.
