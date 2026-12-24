# V5 Completion Report — *Ponniyin Perarasan* (`0.5.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Date:** 2026-12-24  
**Tools:** Blender `5.3.1` + MPFB2 `2.0.18` (CC0) | Godot `4.8-stable` | Poly Haven CC0 Library  
**Budget Spent:** **₹0** (100% Free & CC0 / Open-Source)

---

## 1. Replaced Low-Poly Assets & Verified Triangle Counts

| Asset Category | V4 Baseline | V5 Replacement (`LOD0`) | `LOD1` Export | Key Geometric & PBR Upgrades |
|---|---|---|---|---|
| **Hero Character (`rajaraja_chola.glb` + Ceremonial + Battle)** | Sphere/tube mannequin (~2.9k–19k) | **56,448–56,536 tris** | Yes (`_lod1.glb`) | MPFB2 sculpted human anatomy, 2K baked Cycles skin/pores, 3-layer eyes, eyelashes, ponytail hair, elliptical `RoyalPatta`, double `Haram` necklaces + ruby pendant, `Keyura`/`Kankana` ornaments, draped `CholaVeshtiV5`, `Udayaval` sword + 21 anims + `Jaw` bone |
| **NPC Roster (`chola_guard`, `npc_character`, `merchant`, `villager`, `farmer`, `water_carrier`)** | Primitive NPCs | **43,494–45,510 tris** | Yes (`_lod1.glb`) | Unique baked ethnicities/ages (`soldier`, `elder`, `villager`), distinct wardrobes, broadened bronze guard helmet, balanced brass pot (`water_carrier`), speaking `Jaw` lip-sync |
| **Brihadisvara Temple & Sanctuary (`brihadeeswarar_temple.glb`)** | Stacked cuboids (12,840 tris) | **81,728 tris** | Yes (`_lod1.glb`) | CC0 2K `granite_tile_04` & `medieval_blocks_02`, 16-fluted *Dravidian* columns w/ lotus *Idal*, hollowed *Devakoshta* deity niches, corner *Kuta* shrines, barrel *Sala* pavilions, crescent *Kudu* arches, 3D upright monolithic *Zebu Nandi* |
| **Entrance Gateway & Wall (`gopuram_rajarajan.glb`, `stone_wall.glb`)** | Blocky tier slabs (3,792 tris) | **18,536 tris** / **312 tris** | Yes (`_lod1.glb`) | Stepped ashlar stonework, twin *Dvarapala* guardian niches, studded teak gates, 5 bronze *Kalasams* |
| **Chola Houses (`chola_house_thinnai/b/c.glb`)** | Box + wedge prism | **3,184 / 1,656 / 3,776 tris** | Yes (`_lod1.glb`) | Real 3D terracotta pantile roof rows (`clay_roof_tiles_02/03`), reed-thatched (`reed_roof_03`) eaves, recessed teak doors & lattice windows, turned veranda pillars, ashlar plinths |
| **Trees, Foliage, Rocks & Street Props** | Solid spheres/cones, 36-tri grass spikes | **2,372 tris** curved palms + **14 scanned CC0 GLTFs** + **108-tri `grass_tuft.glb`** | `MultiMesh` + `LOD1` | Poly Haven `island_tree_01/02`, `fern_02`, `shrub_03`, `boulder_01`, `coast_land_rocks_02`, `ceramic_pot`, `brass_pot_01`, `antique_ceramic_vase_01`, `planter_pot_clay`, `WoodenTable_01`, `Barrel_01` |

---

## 2. Live Verification Results (All Run Post-Edit)

| Check | Result | Measured Details |
|---|---|---|
| **Godot Headless Suite (`tests/test_ponniyin_perarasan.gd`)** | **PASS (`exit 0`)** | 7 audio buses, 16/16 AI voice OGGs (ta/en), 16 footstep variations, 10 orchestral tracks, 21 Rajaraja anims + `Jaw` bone, Mission 001 (`0 → 6`, `+100 Pon`), Save/Load |
| **Live 7-Bus Audio (`tests/verify_audio_live.gd`)** | **PASS (`exit 0`)** | 48 kHz output: `Master -7.85`, `Dialogue -1.29`, `Music -36.46`, `Ambience -18.30`, `Footsteps -11.79`, `Combat -2.47`, `UI -6.52` dBFS (`ALL 7 BUSES AUDIBLE`) |
| **Direct Audio Stream Audit** | **PASS** | Inspected `m001_rajaraja_1.ogg`, `m001_veerapandi_1.ogg`, `raja_main_theme.ogg` via binary audio read: clear Tamil pronunciation, zero static/crackling/clipping |
| **RTX 4050 Benchmarks (`HIGH`/`MEDIUM`/`LOW`)** | **PASS** | **`HIGH`:** `144.9 FPS` (`3,031.5 MB` VRAM, `1,089` draws) \| **`MEDIUM`:** `145.5 FPS` (`3,013.5 MB` VRAM) \| **`LOW`:** `60.0 FPS` cap (`2,973.6 MB` VRAM) |
| **11 Mandatory Screenshots + OTS** | **PASS (12/12)** | Visually inspected all 12 PNGs in `documentation/screenshots_v5/` via `read_file`; fixed tilted roof tiles, Nandi orientation, scalp Z-fighting, helmet fit, dry sand tint & VRAM before finalizing |
| **Windows Executable (`builds/windows/PonniyinPerarasan.exe`)** | **PASS (`WIN_EXIT=0`)** | `1.82 GB` (`1,956,423,344` bytes), embedded PCK |
| **Android APK (`builds/android/PonniyinPerarasan.apk`)** | **PASS** | `1.75 GB` (`1,879,278,563` bytes), `versionCode=5` (`0.5.0`), `arm64-v8a`, signed debug APK (release keystore & physical phone ADB test pending; Google Play registration fee \$25 USD not purchased) |
