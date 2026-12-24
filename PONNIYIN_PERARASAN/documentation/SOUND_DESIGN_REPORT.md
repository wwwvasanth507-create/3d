# SOUND DESIGN REPORT — பொன்னியின் பேரரசன் V3

**Date:** 2026-12-24  
**Generator:** `tools/generate_sfx_and_music.py` (`scipy` + `numpy` + `imageio-ffmpeg`, 24 kHz OGG Vorbis, **100% original / ₹0 cost / zero copyrighted movie audio**)  
**Runtime Mixer:** `godot/audio/AudioManager.gd` + `godot/audio/default_bus_layout.tres`

## 1. Six-Bus Mixing Architecture (`default_bus_layout.tres`)

| Bus | Send | Default Gain | Purpose & Dynamic Behavior |
|---|---|---:|---|
| `Master` | Output | `0.90` (`-0.9 dB`) | Final output, global mute toggle |
| `Music` | `Master` | `0.50` (`-6.0 dB`) | Original modal score; **smoothly ducks `-11 dB` during spoken dialogue** |
| `Dialogue` | `Master` | `1.00` (`0.0 dB`) | AI Tamil/English voice tracks; drives live `Jaw` lip-sync envelope |
| `SFX` | `Master` | `0.85` (`-1.4 dB`) | 6-voice pooled footsteps, weapons, cloth, impacts |
| `Ambience` | `Master` | `0.65` (`-3.7 dB`) | Village/night loops + 3D world emitters; **ducks `-5 dB` during dialogue** |
| `UI` | `Master` | `0.72` (`-2.9 dB`) | Warm bronze-bell menu, interact, save, error, mission chimes |

## 2. Complete Generated Audio Asset Suite (50 OGG Files Total)

- **AI Dialogue (`godot/audio/voices/{ta,en}/`, 16 files):** 8 Tamil + 8 English (see `VOICE_GENERATION_REPORT.md`).
- **SFX (`godot/audio/sfx/`, 20 files):**
  - Surface-aware footsteps (`step_dirt_1/2.ogg`, `step_stone_1/2.ogg`, `step_wood_1/2.ogg`)
  - Combat/motion (`cloth_rustle.ogg`, `sword_draw.ogg`, `sword_swing.ogg`, `sword_impact_wood.ogg`, `shield_block.ogg`, `hit_react.ogg`)
  - UI/Mission (`ui_click.ogg`, `ui_open.ogg`, `ui_close.ogg`, `interact_chime.ogg`, `ui_save.ogg`, `ui_error.ogg`, `mission_update.ogg`, `mission_complete_sfx.ogg`)
- **Ambience Loops (`godot/audio/ambience/`, 6 seamless crossfaded files):**
  - Global: `village_day.ogg` (birds + breeze), `night_ambience.ogg` (crickets + cool air)
  - **3D Positional (`AudioStreamPlayer3D`):** `kaveri_river.ogg` (canal bank), `temple_sacred.ogg` (*Rajarajan Tiruvasal* distant bronze bell), `market_murmur.ogg` (market stalls), `cart_creak.ogg` (attached to `MovingBullockCart`!)
- **Original Modal Soundtrack (`godot/audio/music/`, 8 seamless looping files):**
  - Inspired by South Indian *Mohanam* (pentatonic luminous) and *Mayamalavagowla* (temple/epic modal) scales using procedural plucked *veena*-like harmonics, *tanpura* drone, and soft *mridangam*-inspired rhythmic pulse:
    `main_menu.ogg`, `village_exploration.ogg`, `kaveri_peace.ogg`, `temple_env.ogg`, `training_combat.ogg`, `story_emotional.ogg` (plays automatically during Captain Veerapandi conversation cinematic!), `mission_complete.ogg`, `night_music.ogg`.
  - **Honest Note:** Original procedural arrangements — NOT copyrighted film scores and NOT claimed to be authentic surviving 11th-century Chola recordings.

## 3. Lip-Sync & Conversation Animations

- Every V3 character rig contains a dedicated **`Jaw` child bone** under `Head` binding lower lip & chin beard geometry.
- `CinematicDirector.gd` assigns `"speak"` / `"listen"` roles per shot (`Speak` and `Listen` looped actions), synchronizing exact camera shot duration to the decoded audio stream length (`get_voice_duration(line_id) + 0.55 s`).
- Live audio peak energy (`AudioServer.get_bus_peak_volume_left_db("Dialogue")`) smoothly drives `Jaw` bone rotation (`0.0..0.28 rad`) in real time while the character speaks.
