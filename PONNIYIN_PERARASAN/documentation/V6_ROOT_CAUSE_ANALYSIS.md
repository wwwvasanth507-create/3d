# V6 Root Cause Analysis (Evidence-Based Stage 2 Findings)

Inspecting both source code and the live V5 screenshots (`documentation/screenshots_v5/01..12`) proved **five concrete architectural and rendering root causes** explaining why the game still falls short of cinema-grade visual/collision/audio quality despite V5 asset replacements:

---

## Root Cause 1 — Severe Physics & Collision Gaps (`CholaVillageWorld.gd`, `TrainingPost.gd`)
- **Finding:** `_place_glb()` ignores real mesh geometry and spawns either **one coarse `BoxShape3D` or ZERO collision (`Vector3.ZERO`)**:
  - `brihadeeswarar_temple.glb` spans `~61 m` north–south (stairs, *Mahamandapa*, *Sanctum*) and `~55 m` east–west (*Prakara* galleries) plus *Nandi Mandapam* (`z = -66`), yet receives only one `BoxShape3D(28, 32, 48)` centered at `(0, 0, -110)` — leaving **Nandi Pavilion, Prakara columns/walls, staircases, and `gopuram_rajarajan.glb` (`z = -46`) with ZERO collision**, and causing the player to sink right through stairs/plinths or walk straight through Nandi & Gopuram piers!
  - `chola_house_thinnai.glb` & L-shaped `chola_house_c.glb` use single rectangular boxes that clip the stepped *thinnai* veranda and wing walls.
  - `ghat_steps.glb`, `chola_inscription_stele.glb`, `training_post.glb`, `village_well` apron, `coconut_palm` trunks, `island_tree_01/02`, `boulder_01`, and `coast_land_rocks_02` have missing or crude box colliders.
- **Proof:** `CholaVillageWorld.gd:396-416, 443, 535`; `TrainingPost.gd:1-14`.

## Root Cause 2 — Hero Character Surface & Silhouette Defects (`build_chola_characters_v5.py`, `v5_01..03`)
- **Finding:** Even with MPFB2 56k-tri anatomy (`rajaraja_chola.glb` is confirmed active!), four visual flaws make Rajaraja look like an unpolished 3D game figure:
  1. `MustV5`: Two thin black squashed spheres hovering on the upper lip look pasted-on (`v5_01_hero_front_closeup.png`).
  2. Skin & eye shading: No subsurface scattering (`SSS`), missing corneal clearcoat wetness, and flat uniform shader roughness make skin look dry/clay-like under midday light.
  3. `AngavastramV5` & `CholaVeshtiV5`: Thick rounded tube edge floating over left shoulder (`v5_02`), stiff cylindrical lower wrap with yellow `KamarClaspV5` egg + flat red board `SashDropV5` (`v5_03`).
  4. Locomotion: Walk/Run playback ignores ground velocity (`_anim_player.speed_scale = 1.0`), and turning has no weight/bank lean, causing subtle foot-sliding (`RajarajaPlayer.gd:344-356`).

## Root Cause 3 — Architectural Texture Mismatch & Block-like Temple Openings (`build_chola_temple_v5.py`, `build_chola_houses_v5.py`)
- **Finding:** `v5_04..v5_08` expose three geometry/material bugs:
  1. `PortalVoid` on `brihadeeswarar_temple.glb` (`v5_04`, `v5_06`) is an opaque dark grey box blocking the *Mahamandapa* doorway like cardboard instead of a recessed colonnaded vestibule with ajar teak temple doors & lit brass oil lamps!
  2. `SriNandi` (`v5_06`) used overlapping low-seg `UV sphere` + `granite_tile_04` square masonry texture, projecting square brick tiles onto a rounded bull and showing boxy silhouette seams!
  3. `medieval_blocks_02` on all 13 *Vimana* tiers looks noisy/speckled rather than clean Chola ashlar granite moldings (`Sanctum`/`TierCore`), and `MarketStallV5` (`v5_08`) has an enclosed pale concrete counter box with empty flat tabletop instead of open teak stall framing laden with Chola brass bowls, textiles & grain baskets.

## Root Cause 4 — Plastic Foliage Spikes, Empty Shorelines & Flat Water Shader (`build_chola_houses_v5.py`, `water_kaveri.gdshader`)
- **Finding:**
  1. `grass_tuft.glb` (`v5_09`) uses an untextured solid green material (`tint=(0.24,0.40,0.11)`) + uniform placement across flat lawn patches, reading as paper spikes rather than rooted foliage; no shader wind-sway was applied to `GrassMultiMesh`.
  2. `water_kaveri.gdshader` (`v5_10`) computes only surface sine normal tilt with `alpha` mix — it lacks screen-space underwater refraction distortion, riverbed caustic shimmer, and shore wetness variation, giving the river a matte grey sheen.

## Root Cause 5 — Single-Speaker TTS Monotony & Quiet/Static Cinema Mix (`voice_config.json`, `generate_epic_music_v4.py`, `CinematicDirector.gd`, `AudioManager.gd`)
- **Finding:**
  1. Every Tamil voice line runs through the exact same `ta_IN-ValluvarNeural-medium` speaker with only EQ tweaks — lacking distinct vocal body (royal baritone resonance vs brisk villager vs weathered elder) and expressive cadence.
  2. `verify_audio_live.gd` measured `Music Peak = -36.46 dBFS` vs `Dialogue = -1.29 dBFS` (music mixed ~25 dB too faint due to `volumes["Music"]=0.55`, `_music_target_db=-4.0`, `-15 LUFS`, and `-11 dB` duck), and `generate_epic_music_v4.py` uses grid-quantized MIDI blocks without `CC11` dynamic expression swells or traditional Tamil *Thavil/Mridangam* percussion texture.
  3. `CinematicDirector.gd` only animates Captain Veerapandi's dialogue (`Farmer` & `Elder Kandan` have zero camera cuts) and uses static world offsets without raycast wall-collision checks.
