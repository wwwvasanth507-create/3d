# Character Realism Report — Phase 4 (`0.4.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Script:** `blender/scripts/build_chola_characters_v4.py`  
**Hero / NPC Targets:** All 9 playable and NPC characters rebuilt in V4  
**Visual Evidence Inspection:** Verified via RTX 4050 Vulkan captures `documentation/screenshots_v4/02_rajaraja_face_closeup.png`, `03_rajaraja_full_front.png`, `04_rajaraja_back_full.png`, `05_rajaraja_side_right.png`, and `09_dialogue_ots_closeup.png`.

---

## 1. Key V4 Anatomical & Geometric Upgrades Over V3

| Defect in V3 | V4 Fix Implemented | Visual Result Observed |
|---|---|---|
| Stylized stacked tubes / visible cylinder shoulder & neck seams | **`_build_unified_body()`**: merges skull, brow ridges, cheekbones, nose bridge/tip/nostrils, chin, ears, sternocleidomastoid neck, pectoral & deltoid masses, seamless continuous arms, legs, and arched feet into **ONE manifold mesh** via **Blender Voxel Remesh (`0.011 m`) -> Laplacian Smooth (`5 iterations`) -> Clean Decimate (`0.32`)**, bound with `ARMATURE_AUTO` | Continuous smooth neck-to-shoulder-to-chest silhouette; zero cylinder joint breaks |
| Flat boxy lips & harsh white-circle eyes | Sculpted orbital brow ridge shadow, recessed **3-part glossy eye (`sclera` -> `iris` -> `pupil`)**, darker terracotta curved `LipU` / `LipL` spheres (`roughness=0.48`), trim goatee (`BeardV4`) & curved mustache | Grounded facial proportions with natural expression at close-up range |
| Bald dome poking above crown/hairline (first V4 pass) | Raised & fuller dark hair volume (`HairBase`) covering scalp dome beneath the ruby-mounted gold *Patta* circlet (`RoyalPattaBand`) + rear `KesabandhaBun` | Full cranial hairline verified in front, side, and OTS close-ups |
| Plain straight sword rod & misaligned scabbard chape | **`_build_forged_udayaval_sword()`**: ring-wrapped leather/gold grip, lathed lotus pommel, swept gold cross-guard with flared side quillons, tapered Ukku/Damascus crucible-steel blade with raised central spine rib + rigidly joined `JoinedScabbard` (body + gold locket + bottom chape aligned on one local Z axis) | Crisp metallic sword & cleanly attached scabbard at Rajaraja's hip (`03`, `04`, `05`) |
| Plastic/flat fabric shading & boxy hip veshti ledge | 1024px PBR `human_skin_v4` pore/melanin maps, woven `royal_silk_v4` with zari shimmer, organic cotton-loom `kasavu_veshti_v4`, and tapered hip-to-thigh drape (`PelvisVeshti` + `ThighV`) hiding upper leg intersections | Clean belted drape, gold/ruby pearl *Haram* necklaces, *Keyura* armlets, *Paduka* wooden/gold sandals |

---

## 2. Exported Character Assets & Triangle Budgets (`godot/assets/models/`)

| Character Model | Role | Triangle Count | GLB Size | Key Animations |
|---|---|---:|---:|---|
| `rajaraja_chola.glb` | Everyday Royal Appearance [B] | 23,598 tris | 14.13 MB | 21 (`Idle`, `Walk`, `Run`, `Jump`, `Slash`, `Slash2`, `Block`, `Parry`, `Dodge`, `HitReact`, `Death`, `Recover`, `Speak`, `Listen`, `SwordDraw`, etc.) + `Jaw` bone |
| `rajaraja_ceremonial.glb` | Ceremonial Appearance (*Karanda Makuta*) [B] | 23,750 tris | 14.13 MB | 21 + `Jaw` bone |
| `rajaraja_battle.glb` | Battle Appearance (bronze cuirass & pauldrons) [B] | 23,978 tris | 15.67 MB | 21 + `Jaw` bone |
| `chola_guard.glb` | Captain Veerapandi [C] & Royal Officer | 18,730 tris | 14.70 MB | 7 (`Idle`, `Walk`, `Run`, `Jump`, `Interact`, `Speak`, `Listen`) + `Jaw` |
| `npc_character.glb` | Elder Kandan [C] | 18,556 tris | 8.78 MB | 7 + `Jaw` |
| `npc_merchant.glb` | Market Merchant | 19,028 tris | 8.99 MB | 7 + `Jaw` |
| `npc_villager_a.glb` | Street Villager | 18,016 tris | 5.18 MB | 7 + `Jaw` |
| `npc_farmer.glb` | Village Farmer | 17,768 tris | 5.17 MB | 7 + `Jaw` |
| `npc_water_carrier.glb` | Kaveri Water Carrier (clay pot) | 18,112 tris | 6.04 MB | 7 + `Jaw` |

---

## 3. Historical Evidence Classification
- **[B] Historically Informed Reconstruction:** Chola royal torso wear (*angavastram*, pleated *veshti*/*antariya*, beaded *haram*, *keyura* armlets, *udarabandha*, royal *patta* hairband, *kesabandha* topknot, wooden *paduka* sandals) follows surviving Thanjavur Brihadisvara relief/mural traditions and Chola bronzes without inventing fantasy armour plates.
- **[C] Fictional Gameplay Choices:** Individual face shapes, beard trim specifics, and combat weapon props (*Udayaval* ceremonial sword geometry in village patrol) are artistic game reconstructions.

## 4. Honest Visual Assessment
While V4 eliminates cylinder joint gaps, detached parts, and bald-scalp/boxy-lip artifacts and produces credible close-up character framing on RTX 4050, it remains a **procedural parametric Blender anatomical mesh with 1024px procedural pore/weave textures** (~18k–24k tris), NOT a motion-captured, multi-million-poly cinema digital double with strand-by-strand hair cards or subsurface-scattered 4K pore photogrammetry.
