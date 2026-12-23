# Game Design Document — *Meridian Coast* (Original IP)

## 1. Vision & Identity
*Meridian Coast* is an original, realistic third-person open-world 3D game designed around freedom of exploration on foot and by vehicle across a coastal valley blending a compact urban downtown, hillside village, pine woodland, lake, and mountain highway.

**Originality Commitment:** All names, map layouts, 3D geometry, materials, characters, vehicles, HUD graphics, audio, and code are original creations generated procedurally or sourced strictly from free/open-source tools under a ₹0 budget.

## 2. World Regions (Target Architecture)
| Region | Theme | Prototype Status |
|---|---|---|
| **Harborview Core** | Low-to-mid-rise concrete/glass commercial district, paved avenues, streetlights | Phase 4 playable block (buildings, roads, curbs, lamps) |
| **Cedar Ridge** | Quiet hillside village with pitched-roof houses | Planned (Phase 5 streaming chunk) |
| **Whispering Pines** | Forest trails, boulders, dense instanced trees | Phase 4 perimeter woodland |
| **Mirror Lake** | Shallow basin with reflective water shader & shore slope | Phase 4 playable shoreline |
| **Crest Highway** | Elevated perimeter road linking districts | Phase 4 loop road |

## 3. Core Gameplay Loop (Phase 4 Vertical Slice)
1. Spawn on foot in Harborview Core during dynamic daylight.
2. Explore the town block, shoreline, roads, and park using third-person movement (walk, run, jump, orbit camera).
3. Interact with **NPC citizens** patrolling sidewalks (greeting/dialogue trigger via `E`).
4. Approach the parked **Meridian GT Coupe** sports sedan, press `E`/`F` to enter, drive around the road loop with realistic suspension/steering/braking physics, headlights at night, and exit cleanly.
5. Cycle or let **Day/Night** progress smoothly with shifting sun elevation, sky colors, ambient fill, and automatic streetlights + car headlights.
6. Experience **Dynamic Weather** (Clear / Overcast / Rain) with rain particle system and wet-road roughness modulation.
7. Pause (`Esc`), adjust **Graphics Quality** (Low / Medium / High / Ultra), save/load full world state (`user://save_slot_1.json` — player position, vehicle position, time of day, weather, health, stamina).

## 4. Target Hardware Profiles
- **PC Development Baseline:** Intel Core 5 210H, 16 GB RAM, NVIDIA RTX 4050 Laptop GPU (6 GB VRAM).
  - Forward+ renderer with ACES tonemapping, SDFGI-optional / SSAO, directional shadows, soft clouds/sky, wet-road reflections.
- **Android Mobile Profile:**
  - Compatibility / Mobile-friendly settings, lower shadow resolution, reduced draw distance, capped particle counts, virtual joystick + touch controls, 30/60 FPS limiter.

## 5. Planned Progression (Phases 5–7)
- Chunked world streaming (`WorldStreamer`) for multi-kilometer terrain with LOD0/LOD1/LOD2.
- Traffic vehicles and waypoint pedestrians.
- Missions, story arcs, economy, shops, inventory, health/stamina/combat.
- LAN ENet multiplayer first, then dedicated open-source server (Nakama/Godot headless server + PostgreSQL) with explicit security & free-tier limit disclosures.
