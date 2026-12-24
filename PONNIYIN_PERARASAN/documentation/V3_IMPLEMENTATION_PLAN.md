# V3 IMPLEMENTATION PLAN — AI Voice + Complete Sound + Realistic World V3

**Date:** 2026-12-24  
**Budget:** ₹0 (strictly free, open-source, commercial-friendly Apache-2.0/MIT/procedural tools only)  
**V2 Backup:** `backups/v2.0_builds/PonniyinPerarasan_V2.{exe,apk}`

## 1. Selected Free & Licensed AI Voice Stack (Part 4)

| Language | Model | License | Gated? | Speakers & Strategy |
|---|---|---|---|---|
| **Tamil (`ta`)** | `ragunath-ravi/Kokoro-82M-Tamil` (fine-tuned from `hexgrad/Kokoro-82M` on `ai4bharat/Rasa`, 49.67 h) | **Apache 2.0** | No | 2 native averaged voicepacks (`ta_male.pt`, `ta_female.pt`) + per-character **formant/pitch/rate/EQ profiles** (`tools/voice_config.json`) so Rajaraja, Captain Veerapandi, Elder Kandan, Farmer, and Narrator sound clearly distinct. Honestly documented! |
| **English (`en`)** | `hexgrad/Kokoro-82M` (82M, 24 kHz) | **Apache 2.0** | No | Distinct native neural speaker embeddings: Rajaraja (`bm_george` calm regal), Captain Veerapandi (`bm_daniel` crisp officer), Elder Kandan (`bm_fable` warm elder), Farmer (`am_eric`), Narrator (`am_michael`). |

- **Rejected:** `edge-tts` (unofficial consumer browser wrapper — no commercial license); `facebook/mms-tts-tam` (`CC-BY-NC 4.0` non-commercial only); `ai4bharat/indic-parler-tts` (gated on HF requiring user login token).
- **Isolated Python venv:** `C:\Users\wwwva\Tools\tts_venv` (PyTorch CUDA on RTX 4050, `kokoro`, `phonemizer`, `espeakng-loader`, `soundfile`, `scipy`, `numpy`, `huggingface_hub`, `imageio-ffmpeg` for WAV→OGG Vorbis).
- **Repeatable command:** `python tools/generate_all_dialogue_audio.py` — idempotent (skips valid existing files unless `--force`), generates both Tamil & English `.ogg` files, validates duration/RMS/clipping/decode, and updates `godot/localization/voice_manifest.json`.

## 2. Complete Sound & Music Architecture (Parts 5, 6, 9, 10)

- **AudioBus Layout (`godot/audio/default_bus_layout.tres`):** `Master` → `Music`, `Dialogue`, `SFX`, `Ambience`, `UI` (plus subtle `AudioEffectCompressor` / dialogue sidechain ducking in `AudioManager.gd`).
- **Real Synthesized Game-Ready WAV/OGG Library (`tools/generate_sfx_and_music.py` → `godot/audio/{sfx,music,ambience}/`):**
  - **Footsteps (3 surfaces × walk/run):** dirt, stone (temple/steps/courtyard), wood (veranda/thinnai).
  - **Weapons/Combat:** sword draw, swing/whoosh, wood training post impact, shield block/parry, hit reaction, cloth rustle.
  - **UI:** menu open, menu close, button hover/click, interact chime, mission updated fanfare, save confirmation, error tone.
  - **Ambience loops (seamless):** village daytime birds+breeze+distant murmur, Kaveri flowing river (`AudioStreamPlayer3D` at canal), temple serene bell/lamp drone (`AudioStreamPlayer3D` at *Rajarajan Tiruvasal*), night crickets+breeze, wooden cart wheel creak (`AudioStreamPlayer3D` on `MovingCart`).
  - **Original South-Indian-Inspired Procedural Soundtrack (`[C]` original composition, NOT movie music):** modal *Mayamalavagowla*/*Mohanam* tanpura drone + plucked *veena*-like melodic motifs + soft *mridangam*-inspired rhythmic pulse across key states: `village_day.ogg`, `kaveri_peace.ogg`, `temple_sacred.ogg`, `training_combat.ogg`, `story_emotional.ogg`, `mission_complete.ogg`, `night_ambience.ogg`.
- **Unified `AudioManager.gd` autoload:** loads buses, persists volumes + mute + language (`ta` / `en`) to `user://audio_settings.json`, smoothly crossfades music, ducks music during dialogue, plays surface-aware footsteps & 3D emitters, and exposes `test_all_channels()`.
- **Settings Screen (`AudioSettingsMenu.gd`):** accessible from Pause Menu (`MASTER`, `MUSIC`, `DIALOGUE`, `SFX`, `AMBIENCE`, `UI` sliders, Mute, Test Audio button, Tamil/English language toggle affecting UI + subtitles + voice track!).

## 3. Lip-Sync & Character Realism V3 (Parts 2, 7)

- Add `Jaw` bone & jaw-mesh binding inside `build_chola_characters_v3.py`, plus `Paduka` sandals, sculpted brow/cheek/nose/lip blend, textured *kasavu*/*zari* cloth borders, *udarabandha* waist ornament, richer bronze armor details, and **Speaking / Listening** animations.
- Real-time **amplitude-driven lip-sync** in `LivingNPC.gd` & `RajarajaPlayer.gd`: reads `AudioServer.get_bus_peak_volume_left_db("Dialogue")` (or active player waveform RMS) during dialogue to animate the `Jaw` bone naturally + gentle head nods & hand gestures!
- Exact audio duration drives `CinematicDirector.gd` shot lengths (never advances prematurely, never cuts off a spoken line!).

## 4. Environment, Water & Temple V3 (Part 3)

- **Fix water boundary root cause:** expand terrain to `440×440 m` with rolling horizon hills behind the temple (`+10..18 m`), extend Kaveri canal continuously (`z = -215..+215`) with high-resolution bank strip geometry + **baked water-depth vertex attribute** (`water_kaveri.gdshader` using true `depth = water_y - terrain_y`, **no `depth_draw_opaque`**, **no horizontal zebra stripes**, natural muddy-green shallows → deep teal, soft animated scrolling ripple normals, smooth shore alpha fade, reeds/boulders along shoreline!).
- **Upgrade temple & gopuram:** add recessed *devakoshta* niches, paired projecting pilasters & *potika* capitals, *kudu* horseshoe roof dormer motifs, stepped *adhishthana* moldings, *dvarapala* guardian silhouettes at gateway, colonnaded *prakara* pillared veranda flanking the open courtyard, and multi-tone weathered granite variation.
- **Living village polish:** foliage wind-sway shader, flickering oil-lamp flame meshes + subtle rising smoke wisps + drifting warm dust motes, cart-rut darkened tracks along the earthen road, richer window lattices/eaves on Houses A/B/C.

## 5. Audio Debugging & Acceptance Scene (Parts 10, 12)

- Dedicated playable scene `res://scenes/AudioTestScene.tscn` testing 1 audible Tamil voice, 1 English voice, footsteps (dirt/stone/wood), sword sound, ambience, and music with live VU meter bar & button triggers.
- Automated headless + real GPU RTX 4050 checks: verify non-zero RMS/duration on every generated `.ogg`, verify `AudioServer` bus playback peak > `-40 dB`, re-capture **all 9+ V3 screenshots** (front, back, left, right, close-up, full-body, water bank, upgraded temple, market, dialogue cinematic, evening, daytime), inspect visually, rebuild Windows EXE & Android APK, commit, and publish all required V3 reports!
