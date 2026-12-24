# KNOWN ISSUES & HONEST LIMITATIONS — V2

**Date:** 2026-12-24

## Open Items / Limitations (Transparent Status)

1. **Human Tamil Voice Acting Not Yet Recorded (`P1`):**
   - `godot/audio/voices/m001_*.ogg` slots are wired and tested in `SubtitleManager.gd`, but actual human Tamil recordings are not included. Windows only has English TTS (`David`/`Zira`). No fake voices substituted.
2. **Physical Android Hardware Testing Pending (`P1`):**
   - `adb devices` reports zero connected Android phones. APK builds cleanly and passes `apksigner verify`, and mobile renderer (`gl_compatibility`, `ETC2/ASTC`, `LOW` preset, `TouchControls.gd`) is configured, but real-device thermal/FPS/touch ergonomics are **untested**.
3. **Google Play Store Fee Disclosure (`Publishing`):**
   - Preparing the APK/AAB costs **₹0**, but publishing on Google Play requires a one-time **$25 USD** developer registration fee (not purchased).
4. **Embedded PBR Textures Increase VRAM & Binary Size (`P2` Optimization):**
   - Each `.glb` embeds its own `1024×1024` PNG PBR maps, bringing desktop VRAM to `~2.17 GB` (fine on RTX 4050 6 GB) and binary size higher than strictly necessary. Extracting shared external texture atlases (`512 px` for props, `ETC2/ASTC` VRAM compression) is the recommended next optimization step for budget Android phones.
5. **Procedural Character & Architecture Fidelity vs AAA Studio Art (`Scope`):**
   - Characters are clean, historically costumed, rig-animated subdivided Blender procedural models (`~10.2k` tris hero), not hand-sculpted photorealistic scans or motion-captured performances. Static weighted cloth rather than real-time cloth physics; no facial lip-sync blendshapes yet.
6. **NPC Schedule Depth & Cart Collision (`P2`):**
   - `MovingBullockCart` currently glides along a curving lane without oxen models pulling it or blocking collision (`StaticBody3D`), and `NPC_Farmer` / `NPC_WaterCarrier` loop two-to-three waypoints without complex obstacle avoidance or door-entry routines.
7. **Temple Interior & Single-District Scope (`Roadmap`):**
   - Only the exterior sacred precinct (*Rajarajan Tiruvasal*, *Nandi*, *Mahamandapa*, *Sri Vimana*) and one reconstructed village district (`320×320 m`) are built. Enterable sanctum interiors, horse riding, rain/wet-road weather shader, multiplayer, and additional Tamil Nadu districts remain future milestones.
8. **Minor Visual Notes Observed in Final V2 Screenshots:**
   - In `04_temple_gopuram_vimana.png`, the distant flat horizon behind the temple sits softly in haze without distant tree lines/hills beyond `z = -160`.
   - In `03_rajaraja_side_view.png`, a tiny vertical sliver of the right-hand sword blade passes across the silhouette behind the left leg from exact 90° profile angle (pure perspective overlap; confirmed separated on X-axis).
   - `NPC_WaterCarrier`'s pot sits beside her right shoulder rather than balanced directly atop her head (`(-0.28, -0.02, 1.42)`).
   - `CinematicDirector` uses fixed shot offsets without dynamic raycast collision avoidance inside tight alleys.
