# ENVIRONMENT V2 REPORT — பொன்னியின் பேரரசன் (The Emperor of the Cholas)

**Date:** 2026-12-24  
**Scene:** `godot/world/CholaVillageWorld.gd` (`godot/scenes/MainVillage.tscn`)  
**Terrain Span:** `320 × 320 m` sculpted heightmap (`96×96` desktop / `56×56` Android) with 3-layer vertex-splatted 1024×1024 PBR ground (`earth_road`, `delta_grass`, `river_mud`).

## 1. Sacred Precinct Architectural Distinction (*Gopuram* vs *Sri Vimana*)

| Structure | Model | Scale & Position | Historic Principle |
|---|---|---|---|
| **Rajarajan Tiruvasal** (modest 3-tier entrance *gopuram*) | `gopuram_rajarajan.glb` | `scale = 0.85`, `z = -46.0` (`~15.3 m` tall) | **[A]** Brihadisvara keeps its two axial entrance *gopurams* intentionally low and modest with barrel-vaulted *sala* roofs and *dvarapala* niches. |
| **Inner *Prakara* Courtyard** | Terrain + `stone_wall.glb` | `9.5 m` open granite gap (`z = -49.7` to `-59.2`) | Fixed during V2 QA after screenshot `04` caught Nandi pavilion poking through the gateway when placed too close (`z = -90`). |
| **Nandi Pavilion & Monolithic Nandi** | Inside `brihadeeswarar_temple.glb` | Seated warm granite Nandi (`pedestal + torso + hump + horns + legs`) | Replaced the V1/early-V2 dark sphere artifact seen through the archway! |
| **Brihadisvara *Sri Vimana*** (soaring 13-tier sanctum tower) | `brihadeeswarar_temple.glb` (`yaw = 180°` so *Mahamandapa* faces `+Z`) | `scale = 1.05`, `z = -110.0` (`~50 m` tall) | **[A]** Consecrated 1010 CE (25th regnal year). Set c. 1008 CE near-completion **[B]**. Refined antique bronze-gold *kalasam* re-exported in V2. |

## 2. Asymmetric Chola Village Street (`[B]` Reconstruction)

Replaced V1's symmetrical identical house rows with **3 distinct modular architectural types** at staggered `z` coordinates, heights, and organic `±6°` yaw variation:

- **House Type A (`chola_house_thinnai.glb`)** — Wide terracotta-tiled residence with raised *thinnai* veranda and teak columns (3 instances).
- **House Type B (`chola_house_b.glb`)** — Narrow artisan residence with woven palm-leaf thatch roof and mud plinth (4 instances).
- **House Type C (`chola_house_c.glb`)** — L-shaped merchant house with taller terracotta gable roof, awning, and wing (2 instances). **QA fix applied:** lowered `Wing` top to `3.575 m`, added wooden `WingFrieze` (`3.66 m`), and raised pitched `WingRoof` (`4.26 m`, `0.18 rad`) to eliminate the corner roof poke-through visible in first V2 `01_wide_village.png`.

## 3. Living Market Street & Props

- `market_stall.glb` (2 staggered stalls), `weighing_scale.glb` (copper balance scale), `cloth_bundles.glb` (folded silk/cotton bales), `produce_baskets.glb` (woven spice/grain baskets), `wood_bench.glb` (street seating), `clay_pots.glb`, `village_well.glb`, `grain_storage.glb`, parked `bullock_cart.glb`.
- **Animated `MovingBullockCart` (`MovingCart.gd`):** separate `bullock_cart_frame.glb` + dual spinning `bullock_cart_wheel.glb` rolling along the curving earthen road between `z = 34` and `z = -34`.
- **Roadside layering:** scattered weathered granite edging stones along `±4.3–5.2 m` road shoulders.

## 4. Kaveri Canal, Vegetation & Natural PBR Library

- **Kaveri irrigation canal:** curved sunken bed (`-1.75 m` deep) with animated `water_kaveri.gdshader`, granite `ghat_steps.glb` (*padithurai*), riverbank boulders, and `canal_reed.glb`.
- **Vegetation:** alternating `coconut_palm.glb` & `_b.glb` (manifold double-sided frond blades), `tree_broadleaf.glb` & `tree_neem_b.glb`, `shrub_cluster.glb`, and single-draw-call `MultiMeshInstance3D` grass (`1,600` desktop / `280` Android tufts).
- **PBR Material Library:** 21 complete `1024×1024` albedo/normal/roughness sets in `godot/assets/textures/pbr/`, including V2 additions `bronze_dark`, `copper_aged`, `cotton_cloth`, `leather_aged` and refined antique `chola_gold`, deep-maroon `royal_silk`, and matte `human_skin`.

## 5. Natural Cinematic Lighting (5 Time-of-Day Presets — `L`)

1. `Early Morning` — soft cool-warm dawn haze (`exposure 0.90`, lamps `2.6`).
2. `Bright Daytime` — crisp azure sky, neutral sunlight (`exposure 0.86`, lamps `0.4`). Verified in `09_bright_daytime.png`.
3. `Late Afternoon` *(Default)* — balanced natural sunlight, ACES tone mapper (`exposure 0.88`, `contrast 1.05`, `saturation 0.96`, **no heavy orange filter**). Verified in `01_wide_village.png`.
4. `Golden Evening` — gentle warm sunset + glowing oil lamps (`exposure 0.88`, lamps `4.2`). Verified in `08_golden_evening.png`.
5. `Night` — cool moonlight + bright warm oil-lamp pools (`exposure 0.95`, lamps `6.2`).
