# Epic Music Report — Phase 4 (`0.4.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Composer Pipeline:** `tools/generate_epic_music_v4.py` (`mido` MIDI + **FluidSynth v2.6.4** + **`GeneralUser-GS.sf2` v2.0** + FFmpeg EBU `-16 LUFS` mastering)  
**Cost & Licensing:** ₹0 (FluidSynth LGPL-2.1, `GeneralUser-GS.sf2` Free License v2.0 permitting commercial/personal game soundtracks, 100% original compositions — zero copyrighted film/game scores sampled).

---

## 1. Orchestral Soundtrack Inventory (`godot/audio/music/`)
All 11 tracks (covering all 8 dynamic gameplay & dramatic states) are rendered at **44,100 Hz stereo OGG Vorbis** with FluidSynth hall reverb and multi-section orchestral instrumentation:

| Track (`res://audio/music/`) | Dynamic Gameplay State | BPM / Mood / Instrumentation | Size |
|---|---|---|---:|
| `main_menu.ogg` | Main Menu / Theme | D minor majestic horizon; French Horns, Strings, Cellos, Contrabass, Timpani, Choir Aahs | 1,186.8 KB |
| `raja_main_theme.ogg` | Rajaraja Royal Theme | 88 BPM D minor heroic fanfare; Brass Section + Trombones + Strings + Contrabass + Taiko/Timpani + Choir swell | 1,186.8 KB |
| `royal_entry.ogg` | Royal Entry Sequence | Intro atmospheric low Contrabass drone -> building Taiko war drums -> towering full orchestral brass climax -> seamless fade into exploration | 955.7 KB |
| `training_combat.ogg` | Sword Training / Battle | 134 BPM urgent kinetic staccato strings, pounding Taiko war drums, Timpani hits, aggressive low Brass | 845.1 KB |
| `story_emotional.ogg` | Story & Dialogue Scenes | Tender solo Sitar & sweeping Slow Strings over warm Cello & Choir Aahs | 700.4 KB |
| `village_exploration.ogg` | Day Village Exploration | Graceful *Mohanam*-inspired Flute & Sitar lead over warm sustained Strings and subtle percussion | 654.3 KB |
| `kaveri_peace.ogg` | Peaceful Kaveri Banks | Gentle flowing Sitar & Flute arpeggios with soft warm Strings | 758.0 KB |
| `temple_env.ogg` | Sacred Temple Precinct | Reverent Choir Aahs, deep Tubular Bells, low Strings, and solemn Contrabass pedal | 818.0 KB |
| `night_music.ogg` | Nighttime Village | Sparse atmospheric nocturnal Strings and contemplative Flute | 897.1 KB |
| `mission_complete.ogg` | Mission Completion | Triumphant full Brass & Timpani resolution cue | 178.6 KB |
| `mission_failed.ogg` | Mission Failure | Somber minor Strings & low drum resolution | 220.1 KB |

## 2. Dynamic Mixing & Ducking Integration (`AudioManager.gd`)
- `play_music(track_name, fade_sec)` performs parallel dual-player logarithmic/dB crossfading across `MusicA` and `MusicB` (`1.2–1.5 s`).
- Opening intro in `CinematicDirector.gd` opens with `royal_entry` and smoothly crossfades into `village_exploration` or `night_music` when control transfers to Rajaraja.
- During captain/NPC dialogue scenes, `story_emotional` plays softly while real-time dialogue ducking attenuates the `Music` bus by **-11.0 dB** and `Ambience` by **-5.0 dB**, ensuring every word of Tamil/English dialogue remains effortless to hear.
- **Historical Authenticity Clarification:** Inspired by South Indian modal traditions (*Mohanam*), clearly documented as an **original modern orchestral film-game soundtrack**, never falsely labeled as surviving 10th-century Chola audio.
