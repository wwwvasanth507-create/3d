# V5 Asset Quality Audit — Why V1–V4 Still Looked Low-Poly & Procedural

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Audited Baseline:** V4 (`0.4.0`) assets inside `PONNIYIN_PERARASAN/godot/assets/models/` (`39` GLB files) + `godot/assets/textures/pbr/` (`1024×1024` procedural NumPy/PIL PNGs) + rendered RTX 4050 screenshots (`documentation/screenshots_v4/`).

---

## 1. Root Cause Investigation: Why Visual Quality Remained Low-Poly / Stylized

Even after V4's voxel-remesh and texture upgrades, genuine photographic/cinematic realism was NOT achieved because of **five structural pipeline causes**:

1. **Procedural Primitive Assembly Instead of Real Sculpted / Photo-Scanned Meshes:**  
   Every character (`rajaraja_chola.glb`, `chola_guard.glb`, NPCs) was built by uniting ~20 primitive spheres, boxes, and lofted cylinders (`B_Skull`, `B_Cheek`, `B_Leg`, `B_Arm`, `PelvisVeshti`). Applying `VoxelRemesh` merely smoothed blob intersections—it cannot invent eyelid folds, nasal bridge planes, clavicles, knuckle anatomy, cloth draping tension, or facial bone structure.
2. **Stacked-Box Architecture:**  
   `brihadeeswarar_temple.glb` (`12,840 tris`) and `gopuram_rajarajan.glb` (`3,792 tris`) are composed entirely of beveled/unbeveled primitive cuboids (`Tier_0..12`, `Sanctum`, `Mandapa`, `Pier_*`, `KF_*`) with box-projected UV tiling (`uv_scale=0.18`). Close-up surfaces lack real mortar relief, carved filigree geometry, chiseled granite edge wear, or multi-tile stone depth.
3. **Box-House Village with Flat Prism Roofs:**  
   `chola_house_thinnai.glb` (`1,020 tris`), `chola_house_b.glb` (`516 tris`), and `chola_house_c.glb` (`632 tris`) consist of single-box plaster walls + 2-slope roof wedges using painted 2D tile textures (`roughness=0.74`). They lack real 3D curved clay roof tiles, hollowed doorway/window alcove depth, exposed beam joinery, and weathered masonry variation.
4. **Low-Poly Untextured Botanical Geometry & Identical Trees:**  
   `grass_tuft.glb` (`36 tris`), `shrub_cluster.glb` (`132 tris`), and `canal_reed.glb` (`220 tris`) have **no texture maps (`Tex=[]`, `N=False`)** — flat-shaded green triangles! Meanwhile `tree_broadleaf.glb` and `tree_neem_b.glb` (`2,664 tris` each) are exact mesh clones, as are `coconut_palm.glb` and `coconut_palm_b.glb` (`1,084 tris` each).
5. **100% Algorithmic Procedural 1K Textures & Zero Mesh LODs:**  
   All 26 PBR texture sets (`1024×1024`) were synthesized mathematically from multi-octave NumPy value noise rather than photographed/scanned micro-surface maps (`Color + Normal + Roughness + AO + Displacement` at `2K`). Furthermore, **zero assets include multi-level LOD versions (`LOD0/LOD1/LOD2`)**.

---

## 2. Exact Asset Inventory Table (Measured Directly via Blender 5.3.1 `audit_v4_assets.py`)

| Asset File | Vertices | Triangles | Materials | Texture Res | UVs | Normal Maps | Geometry Type | LODs | Verdict |
|---|---:|---:|---:|---|---|---|---|---|---|
| `rajaraja_chola.glb` | 17,242 | 23,678 | 14 | `1024×1024` | Yes | Yes (procedural) | Voxel-remeshed primitive spheres/tubes + rigid sphere eyes/lips | None (0) | **REPLACE** (use MPFB2 CC0 sculpted base anatomy + 2K maps + draped cloth) |
| `rajaraja_ceremonial.glb` | 17,275 | 23,830 | 14 | `1024×1024` | Yes | Yes | Same primitive assembly + lathe crown | None | **REPLACE** |
| `rajaraja_battle.glb` | 17,504 | 24,058 | 15 | `1024×1024` | Yes | Yes | Same primitive assembly + bronze tube armor | None | **REPLACE** |
| `chola_guard.glb` | 12,938 | 18,810 | 14 | `1024×1024` | Yes | Yes | Primitive spheres/tubes + helm/spear/shield | None | **REPLACE** (MPFB2 base + distinct gear) |
| `npc_character.glb` | 12,661 | 18,636 | 11 | `1024×1024` | Yes | Yes | Primitive tubes + shawl | None | **REPLACE** |
| `npc_merchant.glb` | 13,043 | 19,108 | 10 | `1024×1024` | Yes | Yes | Primitive tubes + lathe turban | None | **REPLACE** |
| `npc_villager_a.glb` | 12,182 | 18,096 | 9 | `1024×1024` | Yes | Yes | Primitive tubes | None | **REPLACE** |
| `npc_farmer.glb` | 12,039 | 17,848 | 9 | `1024×1024` | Yes | Yes | Primitive tubes | None | **REPLACE** |
| `npc_water_carrier.glb` | 12,202 | 18,192 | 9 | `1024×1024` | Yes | Yes | Primitive tubes + lathe pot | None | **REPLACE** |
| `brihadeeswarar_temple.glb` | 19,641 | 12,840 | 7 | `1024×1024` | Box UV | Yes (procedural) | Stacked cuboids & cylinders | None | **REBUILD** (sculpted reliefs, curved moldings, fluted columns, 2K scanned granite CC0) |
| `gopuram_rajarajan.glb` | 5,295 | 3,792 | 6 | `1024×1024` | Box UV | Yes | Stacked boxes + primitive reliefs | None | **REBUILD** (sculpted *dvarapala* masonry, arched *kudu*, carved jambs, 2K granite) |
| `chola_house_thinnai.glb` | 1,638 | 1,020 | 5 | `1024×1024` | Box UV | Yes | Box walls + wedge roof + rafters | None | **REBUILD** (real 3D clay tiles, recessed shutter/door alcoves, timber joinery, 2K plaster/tile PBR) |
| `chola_house_b.glb` | 846 | 516 | 5 | `1024×1024` | Box UV | Yes | Box walls + wedge roof | None | **REBUILD** |
| `chola_house_c.glb` | 1,050 | 632 | 6 | `1024×1024` | Box UV | Yes | Box wing walls + wedge roof | None | **REBUILD** |
| `grass_tuft.glb` | 84 | 36 | 1 | None (`[]`) | Yes | **No** | Untextured colored blade triangles | None | **REPLACE** (Poly Haven CC0 botanical foliage + alpha card/leaf textures) |
| `shrub_cluster.glb` | 220 | 132 | 1 | None (`[]`) | **No** | **No** | Untextured primitive leaf planes | None | **REPLACE** (CC0 Poly Haven shrub/fern models) |
| `canal_reed.glb` | 352 | 220 | 2 | None (`[]`) | Yes | **No** | Untextured reeds | None | **REPLACE** (CC0 riverbank foliage/reeds) |
| `tree_broadleaf.glb` | 5,577 | 2,664 | 3 | `1024×1024` | Yes | Yes | Tapered cylinder + icosphere foliage blobs | None | **REPLACE** (natural twisting branches + alpha leaf cards / 2K bark) |
| `tree_neem_b.glb` | 5,577 | 2,664 | 3 | `1024×1024` | Yes | Yes | Exact clone of `tree_broadleaf.glb` | None | **REPLACE** (unique silhouette + varied canopy) |
| `coconut_palm.glb` & `_b.glb` | 1,891 | 1,084 | 4 | `1024×1024` | Yes | Yes | Identical 2x cloned palm trunks & blades | None | **UPGRADE** (real 2K palm bark PBR, distinct curved trunks + frond cards) |
| `rock_boulder.glb` | 251 | 140 | 1 | `1024×1024` | Box UV | Yes | Displaced low-poly sphere | None | **REPLACE** (Poly Haven CC0 photo-scanned 2K boulders + LODs) |
| `clay_pots.glb` | 408 | 544 | 1 | `1024×1024` | Box UV | Yes | Primitive lathed pots | None | **REPLACE / UPGRADE** (CC0 Poly Haven terracotta pots + 2K terracotta PBR) |
| `bullock_cart.glb` (+ `_frame`/`_wheel`) | 1,000 | 648 | 3 | `1024×1024` | Box UV | Yes | Box plank frame + thin canopy hood | None | **REBUILD** (spoked turned wheels, bamboo ribs, woven bamboo hood, 2K aged wood) |
| `market_stall.glb` | 588 | 564 | 4 | `1024×1024` | Box UV | Yes | Box frame + awning wedge | None | **REBUILD** (timber joinery, cloth valance, real 2K thatch/wood) |
| `village_well.glb` | 340 | 260 | 3 | `1024×1024` | Box UV | Yes | Simple cylinder parapet + beams | None | **REBUILD** (stone course blocks, pulley wheel, rope coil, moss rock base) |
| `chola_inscription_stele.glb` | 550 | 492 | 2 | `1024×1024` | Box UV | Yes | Flat chamfered block | None | **UPGRADE** (2K carved Tamil epigraphy normal/AO relief + Lotus base) |
| `oil_lamp_vilakku.glb` | 429 | 660 | 2 | `1024×1024` | Box UV | Yes | Basic lathe stand | None | **UPGRADE** (fluted Chola temple deepastambha pedestal + wicks) |
| `training_post.glb` | 316 | 224 | 2 | `1024×1024` | Box UV | Yes | Cylinder + torus coil | None | **UPGRADE** (2K coir rope + scarred teak timber) |
| `ghat_steps.glb`, `stone_wall.glb`, props | 96–624 | 48–564 | 1–3 | `1024×1024` | Box UV | Yes | Simple boxes | None | **UPGRADE** (displaced individual stone blocks, 2K CC0 PBR maps) |

---

## 3. V5 Execution Replacement Plan (CC0 Legal Sourcing + Sculpted Custom Chola Assets)
1. **Characters (Priority 1):** Install **MPFB2** (MakeHuman Plugin For Blender — bundled core anatomy, skin, eyes, clothing, and game skeleton are **100% CC0 1.0**) + integrate **Quaternius Universal Animation Library (CC0)** / clean human skeletal retargeting so Rajaraja & NPCs have real anatomical topology, eyelid/lip/nose/ear/collarbone detail, 2K skin/fabric PBR, and fluid motion!
2. **CC0 2K Photorealistic PBR & 3D Scans (Priorities 2–6):** Source directly via keyless **Poly Haven Public API** and **AmbientCG API v2** (all **CC0** Public Domain, documented with exact asset slugs & licenses in `documentation/V5_ASSET_SOURCING_LICENSES.md`):
   - **2K Textures (`Color + Normal + Roughness + AO`):** Weathered granite masonry, terracotta roof tiles, lime plaster wall, dark aged teak planks, packed village dirt/mud/gravel, palm bark, gold/bronze patina, cotton/silk linen weaves.
   - **3D Scanned CC0 Models w/ LODs:** Botanical grass clusters, ferns/shrubs, photo-scanned boulders/rocks, terracotta pottery/urns, wooden crates/barrels/market props.
3. **Custom Rebuilt Hero Chola Architecture (Priorities 2 & 3):** Rebuild **Brihadisvara Temple & Rajarajan Tiruvasal** and **3 distinct Village House types** with real 3D geometry (individual 3D barrel clay tiles, carved multi-order pillars & lotus *potika* brackets, deep hollowed windows & inner timber doorframes, displaced sculpted stone moldings & niches) using our 2K CC0 PBR maps + **PC `HIGH` / Android `LOW` mesh LODs**.
