# Environment Realism Report — Phase 4 (`0.4.0`)

**Project:** பொன்னியின் பேரரசன் — *The Emperor of the Cholas*  
**Scripts:** `blender/scripts/generate_pbr_v4_maps.py`, `blender/scripts/build_chola_temple_v4.py`, `blender/scripts/build_chola_world_v4.py`, `godot/shaders/terrain_chola.gdshader`, `godot/scripts/QualityManager.gd`  
**Visual Evidence Inspection:** `01_wide_village.png`, `06_kaveri_shoreline_grass.png`, `07_temple_v4_architecture.png`, `08_village_market_houses.png`, `10_early_morning.png`, `11_bright_daytime.png`, `12_sunset.png`, `13_night.png`.

---

## 1. Temple & Gopuram V4 Architectural Upgrade (`build_chola_temple_v4.py`)
- **`brihadeeswarar_temple.glb` (`12,840 tris`, `5.39 MB`)**:
  - Upgraded stone courses to `1024x1024` **`granite_v4`** carved ashlar + chisel stipple + moss weathering normal/roughness maps (`normal_strength=1.75`).
  - Added flanking **pillared *Prakara* courtyard colonnade pavilions** (`x = ±24.5 m`) with octagonal fluted columns, *kumbha* necking, and splayed *potika* capitals.
  - Preserved stepped *Adhishthana* moldings (*upana*, *padma*, *kumuda*, *kantha*), octagonal fluted wall pilasters, recessed *Devakoshta* deity niches with *makara-torana* lintels, 13 tapering pyramidal *Sri Vimana* tiers (*kuta*/*sala*/*kudu* dormers), octagonal *Shikhara*, bronze-gold *Kalasam*, and sculpted seated Nandi pavilion.
- **`gopuram_rajarajan.glb` (`3,792 tris`, `6.21 MB`)**:
  - Added fluted gateway jamb columns flanking the **3-tier Rajarajan Tiruvasal** (*gopuram* properly distinguished from the inner *Sri Vimana*!), *dvarapala* guardian niches, wooden plank portal doors, *sala* barrel roof, and 5 antique bronze roof *kalasams*.

## 2. Village Houses, Ground, Grass & Kaveri Shoreline (`build_chola_world_v4.py` & Shaders)
- **V4 Houses (`chola_house_thinnai.glb` `1,020 tris`, `chola_house_b.glb` `516 tris`, `chola_house_c.glb` `632 tris`)**:
  - Added exposed protruding teak roof rafters beneath deep eaves, carved *jali*-slatted wooden window shutters, raised terracotta ridge caps + roof corner finials, and darkened lime-mortar splash dadoes above dressed stone plinths (`08_village_market_houses.png`).
- **Botanical Grass Tufts (`grass_tuft.glb`, `36 tris`)**:
  - Replaced single-triangle V3 grass spikes with **12 curved, tapered, naturally splaying blades** scattered via GPU `MultiMeshInstance3D` (`1,800` tufts on PC HIGH / `300` on Android) along village verges and riverbanks (`06_kaveri_shoreline_grass.png`).
- **Dual-Octave Terrain & Wet Shoreline Shader (`godot/shaders/terrain_chola.gdshader`)**:
  - Dual-frequency macro + micro domain blending breaks up ground tiling across the 440×440 m Kaveri valley and distant hills; wet riverbank transition smoothly darkens soil and lowers roughness (`0.26`) approaching water level alongside 6-wave animated `water_kaveri.gdshader`.

## 3. Five Balanced Time-of-Day Presets (`QualityManager.gd`, Cycle Key `L`)
Verified visually in RTX 4050 captures without heavy monochrome orange filter wash:
1. **`Early Morning`** (`10_early_morning.png`): cool pastel azure horizon (`0.84, 0.82, 0.80`), misty blue-grey aerial fog (`0.0032`), lit brass lamps (`2.6`).
2. **`Bright Daytime`** (`11_bright_daytime.png`): crisp high sun (`-56°`), clear azure sky (`0.14, 0.38, 0.74`), sharp architectural shadow contrast, clean whites without blown-out clipping.
3. **`Golden Evening`** (`01_wide_village.png`, default): natural warm afternoon-to-golden sunlight (`1.0, 0.86, 0.66`) contrasted against cool slate-blue zenith sky (`0.15, 0.28, 0.56`) so walls keep realistic stone/lime hues.
4. **`Sunset`** (`12_sunset.png`): low crimson-amber horizon (`-9.5°`, `0.86, 0.55, 0.39`), long dramatic tree/building shadows across village thoroughfare, bright lamp fill (`4.8`).
5. **`Night`** (`13_night.png`): deep indigo star/moonlight zenith (`0.015, 0.03, 0.08`), cool rim moonlight (`0.42, 0.54, 0.82`), warm golden pools from flickering *vilakku* lamps (`6.2`) guiding the player down the temple road.

## 4. Historical Chronology Note `[A]`/`[B]`
- Brihadisvara Temple's *Sri Vimana* was consecrated c. **1010 CE** (`[A]` *SII Vol. II*), placing this village reconstruction around **1008–1014 CE** during the reign of Rajaraja Chola I (`985–1014 CE`). All architectural details beyond epigraphic records (such as household *thinnai* veranda timber spacing and canal stonework) are tagged **`[B]` Historically Informed Reconstruction**.
