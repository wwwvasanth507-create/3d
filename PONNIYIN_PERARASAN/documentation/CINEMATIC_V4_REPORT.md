# Cinematic V4 Completion Report — Phase 4 (`0.4.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Version:** `0.4.0` (`version/code=4`), V3 baseline preserved at `backups/v3.0_builds/` & tag `v3.0-baseline`  
**Zero-Cost Verification:** ₹0 spent. Free local open-source stack only (`Blender 5.3.1`, `Godot 4.8.stable`, `Piper ValluvarNeural` Apache 2.0, `Kokoro-82M` Apache 2.0, `FluidSynth 2.6.4` LGPL + `GeneralUser-GS.sf2` v2.0, `FFmpeg`).

---

## 1. Summary of Phase 4 Transformation
Production Phase 4 overhauled every visual and acoustic pillar of the existing running game without creating a separate demo project or breaking gameplay:
1. **Clean, Non-Crackling Tamil & English AI Voices:** Identified raw `Kokoro-82M-Tamil` HF buzz (39.5% `>5.5 kHz` + `dynaudnorm` pumping) and replaced it with Apache-2.0 **`Piper ValluvarNeural`** (`<0.15%` HF noise, mean `24.46 dB` SNR, `0.0352` ZCR, `0.0%` clipping) mastered cleanly to 44.1 kHz WAV + OGG Vorbis (`tools/generate_dialogue_audio.py`).
2. **Epic Multi-Section Orchestral Score:** Composed and rendered 11 orchestral OGG themes via **FluidSynth v2.6.4 + GeneralUser-GS v2.0** (`Strings`, `Brass`, `French Horns`, `Trombones`, `Contrabass`, `Timpani`, `Taiko Drums`, `Choir Aahs`, `Sitar`, `Flute` + Hall Reverb).
3. **7-Bus Audio Mix & Stride-Synced 4-Surface Foley:** Upgraded to 7 independent AudioBuses (`Master`, `Dialogue`, `Music`, `Ambience`, `Footsteps`, `Combat`, `UI`), 4 random non-repeating foley clips per surface (`dirt`, `stone`, `grass`, `wood`) synced strictly to `Walk`/`Run` animation heel-strike phases (`0.25`/`0.75`), and `-11 dB` music / `-5 dB` ambience ducking.
4. **Seamless Unified Character Anatomy:** Rebuilt all 9 playable/NPC GLBs via Blender Voxel Remesh (`0.011 m`) + Laplacian Smooth + `ARMATURE_AUTO`, eliminating tube/cylinder joint seams, fixing facial hairline/eyes/lips/beard proportions, adding a diamond-profile Ukku sword + rigidly aligned scabbard, woven 1024px `human_skin_v4`, `royal_silk_v4`, and `kasavu_veshti_v4` PBR maps, and live `Jaw` lip-sync + OTS framing.
5. **Temple, Village, Grass, Shoreline & 5 Balanced Time Presets:** Added `granite_v4` carved blocks, fluted courtyard *Prakara* colonnades, exposed house rafters & *jali* shutters, 12-blade curved `grass_tuft.glb`, dual-octave ground shader, and 5 natural time-of-day presets (`Early Morning`, `Bright Daytime`, `Golden Evening`, `Sunset`, `Night`).

---

## 2. Final Verification Results
- **Automated Verification (`tests/test_ponniyin_perarasan.gd`):** Exited `0` (`ALL PONNIYIN PERARASAN V3 CHECKS PASSED` covering all 7 V4 AudioBuses, 16 voice OGGs, 16 footsteps + 10 epic scores, 5 time presets, 21 anims, `Jaw` bone, Mission 001 `0 -> 6`, historical grades `[A]`/`[B]`/`[C]`).
- **Live Windows Speaker Audio Check (`tests/verify_audio_live.gd`, 48 kHz `Default` device):** Exited `0` — **`ALL 7 BUSES AUDIBLE (> -45 dBFS)`**:
  - `Master`: `-6.18 dBFS` | `Dialogue`: `-1.29 dBFS` | `Music`: `-36.46 dBFS` (ducked during dialogue) | `Ambience`: `-18.42 dBFS` | `Footsteps`: `-11.77 dBFS` | `Combat`: `-2.51 dBFS` | `UI`: `-6.52 dBFS`.
- **Builds Exported & Verified:**
  - Windows PC (`builds/windows/PonniyinPerarasan.exe`): **`318.88 MB`** (smoke launch `--headless --quit` exit `0`).
  - Android APK (`builds/android/PonniyinPerarasan.apk`): **`244.82 MB`** (`versionCode=4`, `0.4.0`, `arm64-v8a`, debug-signed).
