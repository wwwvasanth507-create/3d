# Feature Tracker — *Meridian Coast*

Status legend: `[x]` Implemented & tested | `[~]` Implemented, awaiting test/verification | `[ ]` Planned

## Phase 1–2: Environment & Project Setup
- [x] Windows hardware & tool inspection (`ENVIRONMENT_REPORT.md`)
- [x] Complete `OPEN_WORLD_GAME/` folder structure
- [x] Git configuration & `.gitignore` (excludes build binaries & keystores)
- [x] One-click automation scripts (`tools/*.ps1`)
- [x] Portable installation of Blender 5.3.1, Godot 4.8, Export Templates, Python 3.12, OpenJDK 17, Android SDK (`35` & `36.1.0`)

## Phase 3: Blender Python Asset Pipeline
- [x] Procedural tileable PBR textures (`numpy` → 10 × 512×512 PNGs)
- [x] Modern glass tower (`building_tower_a.glb`)
- [x] Warm mid-rise apartment/office (`building_tower_b.glb`)
- [x] Hillside village house (`building_village_house.glb`)
- [x] Modern arched streetlight (`streetlight.glb`)
- [x] Pine & broadleaf trees (`tree_pine.glb`, `tree_broadleaf.glb`)
- [x] Natural boulder (`rock_boulder.glb`) & park bench (`bench_park.glb`)
- [x] Original sports coupe chassis + wheels (`car_chassis.glb`, `car_wheel.glb`)
- [x] Rigged humanoid player & NPC with `Idle`/`Walk`/`Run`/`Jump` actions
- [x] Automated asset manifest & validation (`asset_manifest.json`, `validate_assets.py`)

## Phase 4: First Playable Prototype
- [x] Third-person player (walk, sprint, jump, orbit camera, stamina)
- [x] Drivable Meridian GT Coupe (`VehicleBody3D`, steering, throttle, brake, headlights, enter/exit, tuned acceleration verified)
- [x] Harborview Core, Cedar Ridge, Mirror Lake, Whispering Pines, distant mountain ring
- [x] Sidewalk-patrolling NPC citizens with greeting dialogue
- [x] Dynamic Day/Night cycle (sun, sky, fog, auto streetlights & headlights)
- [x] Dynamic Weather (Clear / Overcast / Rain + GPU rain particles + wet-road shader)
- [x] Animated Mirror Lake water shader
- [x] Lightweight procedural engine & rain audio (`AudioSynth.gd`)
- [x] HUD, Pause Menu, Graphics Quality presets (Low / Medium / High / Ultra)
- [x] Save/Load JSON system (`F5` / `F9` / Pause Menu)
- [x] Windows Desktop playable build (`builds/windows/MeridianCoast.exe`, 101.44 MB)
- [x] Android mobile touch controls & signed debug APK export (`builds/android/MeridianCoast.apk`, 27.98 MB)

## Phase 5: Scalable Open-World Systems
- [~] `WorldStreamer.gd` chunk-streaming architecture foundation
- [ ] Multi-kilometer heightmap terrain with LOD0/LOD1/LOD2
- [ ] Building interiors & doors
- [ ] Traffic AI & larger pedestrian network
- [ ] Wildlife

## Phase 6: Gameplay Systems
- [ ] Missions & story progression
- [ ] Shops, inventory, weapons/combat, customization
- [ ] Police AI & wanted system
- [ ] Multiple save slots & achievements

## Phase 7: Multiplayer
- [~] `LanMultiplayer.gd` ENet host/join scaffolding
- [ ] Player & vehicle replication over LAN
- [ ] Dedicated open-source server & authentication (requires external network testing before claiming operational)

## Phase 8: Android Hardware Verification
- [ ] Physical Android phone test (requires connected device)
- [ ] Thermal & memory soak test
- [ ] Release keystore & AAB bundle for Google Play (Play Store developer fee \$25 USD not purchased)
