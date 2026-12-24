# V6 Hero Character Quality Gate Report — Rajaraja Chola I

**Project:** பொன்னியின் பேரரசன் (*The Emperor of the Cholas*)  
**Target Asset Pipeline:** `blender/scripts/build_chola_characters_v5.py` -> `godot/assets/models/rajaraja_chola*.glb`  
**Runtime Controller:** `godot/characters/RajarajaPlayer.gd`

---

## 1. Exact Exported Character & NPC Telemetry (Verified via Binary GLB Audit)
| Variant / Model | File Size | Vertices | Triangles | Materials | Animations |
|---|---:|---:|---:|---:|---:|
| `rajaraja_chola.glb` (Everyday LOD0) | 18,505,896 B | 36,309 | 57,500 | 16 | 21 |
| `rajaraja_chola_lod1.glb` (LOD1) | 17,934,416 B | 27,246 | 40,801 | 16 | 21 |
| `rajaraja_ceremonial.glb` | 18,477,448 B | 35,858 | 57,048 | 16 | 21 |
| `rajaraja_battle.glb` | 20,013,148 B | 35,983 | 57,112 | 17 | 21 |
| `chola_guard.glb` | 15,469,192 B | 25,139 | 44,044 | 14 | 7 |
| `npc_merchant.glb` | 13,851,584 B | 25,830 | 43,818 | 11 | 7 |
| `npc_villager_a.glb` | 10,154,028 B | 25,587 | 43,494 | 9 | 7 |
| `npc_farmer.glb` | 12,108,544 B | 25,699 | 43,622 | 10 | 7 |
| `npc_water_carrier.glb` | 9,851,836 B | 27,330 | 45,510 | 10 | 7 |

---

## 2. Geometry & Material Fixes Applied in V6
1. **Flush Royal Mustache (`MustacheArchV5`):** Replaced floating segmented shapes with a continuous sculpted philtrum-hugging loft (`lip_mid_z + 0.0014..0.0068`, sampled flush at `min(v.y) - 0.0005` on the face mesh, matte warm charcoal roughness `0.72`).
2. **Conforming Silk *Angavastram* (`AngavastramV5`):** Shrinkwrapped onto Rajaraja's chest & left trapezius with `0.0115` clearance and `0.0025` solidity thickness, eliminating skin triangle poke-through visible at close-up camera distance (`01_rajaraja_face_closeup.png`).
3. **Unbroken Collar Jewellery (`HaramU_V5`, `HaramL_V5`, `HaramJoinedV5`):** Conformed both bead tiers over chest geometry AND over the *Angavastram* mesh (`min(v.y) - 0.012` chest front + `0.010` silk clearance) so no gold beads sink into the sternum.
4. **Godot 4.8 Subsurface Skin & Eye Cornea Materials (`RajarajaPlayer.gd`, `LivingNPC.gd`):**
   - Fixed GDScript 4 property naming from invalid `subsurface_scattering_*` -> `subsurf_scatter_enabled = true`, `subsurf_scatter_strength = 0.36`, `subsurf_scatter_skin_mode = true`.
   - Set skin `roughness = 0.68` and `metallic_specular = 0.32` (removing the oily plastic highlight visible in initial V6 captures).
   - Added cornea `clearcoat_enabled = true` (`clearcoat = 0.90`, `clearcoat_roughness = 0.04`) and woven fabric `rim_enabled = true` (`rim = 0.28`).
   - All `SpatialMaterial` remapped-property warnings in Godot console dropped to **0**.
5. **Animation Completeness (`Speak` / `Listen` + Locomotion Sync):**
   - Fixed missing unkeyed tracks in `_anim_speak_v5` and `_anim_listen_v5` by explicitly keyframing all 12 body bones plus `Jaw` lip-sync (`10_npc_dialogue_cinematic.png` confirms natural standing posture without A-pose snap).
   - Synchronized `RajarajaPlayer.gd` `_anim_player.speed_scale` dynamically to horizontal movement speed (`Walk`/`Run`) with subtle turn-bank lean (`rotation.z`).

---

## 3. Historical Classification ([A] / [B] / [C])
- **[B] Historically Informed Reconstruction:** MPFB2 adult South Indian male anatomy calibrated with bare upper torso, diagonal red silk *Angavastram*, white *Kosavam*-pleated *Veshti*, *Odiyanam* waist clasp, *Makara-Kundala* ear ornaments, golden *Haram* necklaces, and filigreed *Patta* circlet rather than an anachronistic towering fantasy crown. Verified pass across `01_rajaraja_face_closeup.png`, `02_rajaraja_complete_body.png`, `03_rajaraja_from_behind.png`, and `10_npc_dialogue_cinematic.png`.
