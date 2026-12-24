# Sound Design Report — Phase 4 (`0.4.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Foley Generator:** `tools/generate_v4_foley.py` (44.1 kHz sculpted synthesis -> OGG Vorbis)  
**Runtime Mixer:** `godot/audio/default_bus_layout.tres` + `godot/audio/AudioManager.gd` + `godot/ui/AudioSettingsMenu.gd`

---

## 1. 7-Bus Audio Mixer Architecture
| Bus Index | Bus Name | Default Gain (lin) | Role & Ducking |
|---:|---|---:|---|
| 0 | `Master` | 0.90 | Final studio limiter / Mute toggle |
| 1 | `Dialogue` | 1.00 | Tamil & English AI voices + peak bus energy feed for real-time `Jaw` lip-sync |
| 2 | `Music` | 0.55 | FluidSynth orchestral themes; ducks **-11.0 dB** during dialogue |
| 3 | `Ambience` | 0.65 | Village day/night loops + 3D inverse-distance Kaveri river, temple bells, market, rolling cart; ducks **-5.0 dB** during dialogue |
| 4 | `Footsteps` | 0.85 | Animation stride-synced 4-surface footsteps (`dirt`, `stone`, `grass`, `wood`), silk rustle, ornament clink |
| 5 | `Combat` | 0.88 | Sword draw, swing whoosh, wood training post impact, Ukku metal clash, shield block, hurt |
| 6 | `UI` | 0.72 | Click, menu open/close, interact chime, save confirmation, mission cues |

## 2. Animation-Synced 4-Surface Non-Repetitive Footsteps
In `RajarajaPlayer.gd`:
- `_detect_surface()` classifies player coordinates continuously across **4 distinct surfaces**: `stone` (temple plaza & *padithurai* steps), `wood` (veranda *thinnai* platforms & market planks), `grass` (village grassy verges `|x| > 5.4 m`), and `dirt` (central compacted royal avenue).
- Instead of V3's blind delta timer, `_physics_process()` tracks normalized playback phase (`_anim_player.current_animation_position / current_animation_length`) inside `Walk` and `Run`, triggering footsteps right at heel-strike phases **0.25 and 0.75**.
- `AudioManager.play_footstep()` avoids repeating the previous clip index while choosing randomly among **4 distinct acoustic variations (`_1.._4`)** per surface (16 footstep OGGs total) with subtle pitch variation (`±8%`).

## 3. Foley & 3D World Soundscapes
- **Sword & Martial SFX:** Layered metallic scrape `sword_draw.ogg`, aerodynamic `sword_swing.ogg`, resonant `sword_impact_wood.ogg`, ringing crucible-steel `sword_metal_clash.ogg`, heavy `shield_block.ogg`, `cloth_rustle.ogg`, `jewellery_clink.ogg`, `breathing_idle.ogg`, `hurt.ogg`.
- **3D Positional Emitters (`CholaVillageWorld.gd`):** River water along Kaveri shoreline (`44 m` range), sacred temple bell ambience at Rajarajan Tiruvasal (`48 m` range), village market murmur (`26 m` range), and moving bullock cart wooden axle creak (`22 m` range) attached directly to `MovingBullockCart`.
