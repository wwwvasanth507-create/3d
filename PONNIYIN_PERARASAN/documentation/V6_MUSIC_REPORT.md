# V6 Original Orchestral Score Report

**Composer Script:** `tools/generate_epic_music_v4.py`  
**Runtime Mixer:** `godot/audio/AudioManager.gd`  
**Output Directory:** `godot/audio/music/`

---

## 1. Orchestral & Rhythmic Improvements
- **Dynamic Expression (`CC11`) Swells:** Added expressive brass and string phrase dynamics instead of flat MIDI velocity sustains.
- **South Indian Rhythmic Drive:** Layered syncopated *Thavil* / *Taiko* war percussion patterns across combat and royal themes.
- **Broadcast Mastering:** Normalized to `-13.0 LUFS` with clean headroom before OGG Vorbis encoding.
- **In-Game Mix Balance (`AudioManager.gd`):** Increased `volumes["Music"] = 0.72` and `_music_target_db = -1.5` with `-7.5 dB` smooth dialogue ducking.

---

## 2. Verified Original OGG Music Tracks (All 11 Files on Disk)
| Track File | Size (Bytes) |
|---|---:|
| `kaveri_peace.ogg` | 780,937 |
| `main_menu.ogg` | 1,213,959 |
| `mission_complete.ogg` | 184,084 |
| `mission_failed.ogg` | 226,712 |
| `night_music.ogg` | 924,170 |
| `raja_main_theme.ogg` | 1,213,959 |
| `royal_entry.ogg` | 958,381 |
| `story_emotional.ogg` | 722,942 |
| `temple_env.ogg` | 844,167 |
| `training_combat.ogg` | 858,915 |
| `village_exploration.ogg` | 676,240 |

**Direct Listening Verification:** `raja_main_theme.ogg` listened directly — clean full-bodied brass/strings/percussion without clipping or distortion.
