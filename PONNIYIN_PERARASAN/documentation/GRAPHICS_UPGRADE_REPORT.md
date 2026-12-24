# Graphics Upgrade Report — V1 (*Ponniyin Perarasan*)

**Reference Baseline:** `backups/baseline_before_v1.jpg` (v0.1.0, preserved at `backups/v0.1.0_builds/`)
**Upgraded Captures:** `backups/v1_screenshots/01_gameplay_golden_evening_high.png`, `02_rajaraja_closeup.png`, `03_village_canal_morning.png`, `04_afternoon_medium.png`, `05_low_android_profile.png` (captured live on NVIDIA GeForce RTX 4050 Laptop GPU, `1280×720`, Godot `4.8.stable` Vulkan Forward+).

## Major Visual Upgrades Completed
1. **Removed giant obstructing center 3D label:** Zero blocking `Label3D` over the temple/gopuram; sleek bottom proximity pill appears only when approaching an NPC/stele/canal.
2. **Rebuilt Rajaraja Chola I (`rajaraja_chola.glb`, `6,608 tris`, 19 animations):** Continuous lofted torso/limbs (zero shoulder gaps), calm sculpted face with recessed almond eyes, upper/lower eyelids, eyebrows, nose bridge, lips, mustache/beard, ears with gold *kundala* drop earrings, tied hair bun, articulated hand palm + thumb + 4 fingers, lathed tiered golden *kireedam* crown with ruby, pleated *kasavu veshti*, diagonal woven silk *angavastram*, **curved pleated silk *uttariya* shawl** (replacing the stiff plank cape), layered gold *haram* necklaces, *vanki* armlets, *kamarbandh*, **properly connected *udayaval* sword & hilt**, scabbard, golden sandals, embedded `1024×1024` PBR maps.
3. **4 Varied Detailed NPCs:** Captain Veerapandi (`chola_guard.glb`, `4,748 tris`), Elder Kandan (`npc_character.glb`, `4,460 tris`), Villager (`npc_villager_a.glb`, `4,200 tris`), and Market Merchant (`npc_merchant.glb`, `4,472 tris`).
4. **Upgraded Architecture & Props (21 PBR `.glb` assets):** Weathered Thanjavur ochre-granite ashlar Gopuram & Brihadeeswarar-inspired temple, corrugated terracotta-roofed *Thinnai* houses with carved wooden pillars & *potika* brackets, **deeply chiseled *Kalvettu* inscription stele**, lathed bronze *kuthuvilakku* oil lamps, plus new storytelling props: bullock cart, 2 market stalls, village stone well, grain storage bin, clay pot clusters, stone courtyard walls, and granite *padithurai* bathing ghat steps.
5. **Sculpted Terrain, Sunken Kaveri Canal & Flora:** `240×240 m` heightmapped terrain mesh with sunken canal bed, vertex-color splatting across 3 seamless `1024×1024` PBR sets (`earth_road`, `delta_grass`, `river_mud`), animated `water_kaveri.gdshader`, **double-sided arching coconut palms** (2 variants), branching neem trees (2 variants), deep-green botanical leaf-blade shrubs, canal reeds, river boulders, and **1,400 single-draw-call `MultiMeshInstance3D` grass tufts** (260 on Android).
6. **Cinematic Sky, Lighting & Camera:** Custom `sky_chola.gdshader` with drifting clouds & sun halo, ACES Filmic tonemapping (`exposure = 0.90`), `SSAO`, `ReflectionProbe`, aerial perspective fog, `Adjustment` color grading, **Morning / Afternoon / Golden Evening** presets (`L` key), smoothly damped follow camera with sprint FOV boost & camera modes (`C` key), full combat animations (`Slash`, `Slash2`, `Parry`, `Block`, `Dodge`).

## Defects Found & Fixed During Live Visual Inspection
1. Stiff flat rectangular back cape → replaced with curved pleated *uttariya* shawl.
2. Wide-open bulging sclera eyes → recessed almond sclera + sculpted upper/lower eyelids + calmer brows.
3. Detached floating sword blade → recomputed hilt/guard/pommel/blade along unified hand axis.
4. Single-sided disappearing palm leaflet gaps → added manifold 4mm double-sided connected frond blades.
5. Pale mint blocky shrubs → replaced with deep-green radiating botanical leaf sprays.
6. Backward spawn facing → rotated Rajaraja to face straight toward the Gopuram & Brihadeeswarar Temple vista.

## Historical Evidence Classification
- **`[A]` Documented Facts:** Rajaraja I reign (`985–1014 CE`), Brihadisvara consecration (`1010 CE`), Larger Leiden & Tiruvalangadu copper plates, *SII Vol. II*.
- **`[B]` Historically Informed Reconstructions:** Village *thinnai* architecture, canal banks, character royal garments/crown/ornaments (modeled from Chola bronze iconography), stylized inscription carving lines.
- **`[C]` Fiction for Gameplay:** NPC names/dialogue, sparring tutorial post, Mission 001 quest beats.
