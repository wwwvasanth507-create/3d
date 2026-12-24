# V6 Temple Architecture Report — Thanjavur Shrine Complex

**Source Pipeline:** `blender/scripts/build_chola_temple_v5.py`  
**Runtime Placement & Collisions:** `godot/world/CholaVillageWorld.gd` (`_place_glb(..., "trimesh")`)

---

## 1. Exact Verified Geometry Metrics
| Model | File Size | Vertices | Triangles | Materials |
|---|---:|---:|---:|---:|
| `brihadeeswarar_temple.glb` (LOD0) | 11,307,532 B | 112,009 | 84,444 | 9 |
| `brihadeeswarar_temple_lod1.glb` (LOD1) | 9,046,440 B | 51,484 | 30,398 | 9 |
| `gopuram_rajarajan.glb` | 8,727,012 B | 24,649 | 18,536 | 7 |

---

## 2. Architectural Defects Resolved in V6
1. **Removed Solid Grey `PortalVoid` Block:** Replaced the flat grey doorway blocker inside the *Mahamandapa* with an open walkable vestibule (`PortalWing`), carved ajar teak temple doors (`TempleDoor`), flanking oil-lamp pedestals (`VestKuthu`), and an interior warm sanctum `OmniLight3D` inside Godot (`04_temple_wide_shot.png`, `05_temple_carving_closeup.png`).
2. **Cohesive Ashlar Masonry (`SanctumCore`, `TierCore`):** Switched primary sanctum and tiered tower core materials from high-frequency cobblestone blocks to coursed ashlar `granite_tile_04` so vertical bays read cleanly across wide and close shots.
3. **Sculpted Monolith *Sri Nandi* (`SriNandi`):** Removed tiled masonry grid UV projection on the seated bull shrine sculpture, replacing it with unified weathered sandstone shading (`05_temple_carving_closeup.png`).
4. **Vimana vs. Gopuram Distinction Preserved:** Maintained historically distinct inner *Sri Vimana* (stepped pyramidal tower over the *Garbhagriha* sanctum) behind the outer entrance *Gopuram* piers (`gopuram_rajarajan.glb`), connected cleanly by the *Prakara* stone enclosure wall.

---

## 3. Historical Chronology Note (`[A]` / `[B]` / `[C]`)
- **[B] Historically Informed Reconstruction:** Mission 001 depicts Thanjavur during Rajaraja Chola I's early-to-mid reign (`~985–1003 CE`, prior to final Brihadisvara *Kumbhabhishekam* around `1010 CE`). Architectural grammar (moulded *Adhisthana* plinth, fluted pillars, *Kudu* arches, open *Mandapa*, distinct *Vimana* vs. *Gopuram*) is reconstructed from early-middle Chola granite masonry traditions rather than claiming exact `1010 CE` inscriptional completion in Mission 001.
