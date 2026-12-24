# V7 Cart Geometry, Collision & Player Positioning Report

**Project:** பொன்னியின் பேரரசன் (*The Emperor of the Cholas*)  
**Files Changed:** `blender/scripts/build_chola_houses_v5.py`, `godot/world/CartCollisionHelper.gd`, `godot/world/ParkedCart.gd`, `godot/world/MovingCart.gd`, `godot/characters/RajarajaPlayer.gd`, `godot/world/CholaVillageWorld.gd`

---

## 1. Root Causes Resolved
1. **Cart Sunken Origin & Wheel Radius Error (`build_chola_houses_v5.py`):**
   - Joining cart parts onto `CartBed` shifted the exported GLB origin down (`Y_min = -0.945`), burying half the cart underground; `apply_and_join` -> `_join_at_world_origin` now zeroes world origin cleanly (`Y = [-0.024, 2.024]`).
   - Corrected felloe/rim rotation `(a2, 0, 0)` so iron-rimmed 12-spoke wheels measure a true `0.704 m` radius resting flush on `y = 0` (`bullock_cart.glb`: `4,988 tris`, `bullock_cart_frame.glb`: `2,680 tris`, `bullock_cart_wheel.glb`: `1,140 tris`).
   - Replaced gapped canopy slats with a seamless curved woven-reed shell (`CartCanopyShell`), curved bamboo arch ribs, earthly gunny/jute paddy sacks, brass pot cargo, front kickstand, and a carved teak `RearPushHandle` at `Z = -1.36`.
2. **Moving Cart Zero-Collision Bug (`MovingCart.gd`):**
   - Upgraded `MovingCart.gd` from uncollidable `Node3D` to `AnimatableBody3D` (`collision_layer = 1`, `sync_to_physics = true`) aligned to road ruts (`x_lane = 2.5`) with front draft yoke leading velocity tangent (`rotation.y = atan2(dx, dz)`).
   - Added a forward safety sensor (`|local.x| < 1.35`, `local.z in [0.45, 5.0]`) so the moving cart decelerates and yields smoothly whenever Rajaraja or any villager crosses ahead.
3. **Parked Cart Compound Physics & Grounded Push Mode (`ParkedCart.gd` & `CartCollisionHelper.gd`):**
   - Attached 6 compound `CollisionShape3D`s matching exact GLB geometry: `Col_Bed`, `Col_Canopy`, `Col_WheelL`, `Col_WheelR`, `Col_DraftPole`, `Col_YokeCrossbeam`.
   - Layer 1 physics blocks both `RajarajaPlayer` (`CharacterBody3D`) AND camera `SpringArm3D` (`collision_mask = 1`), preventing player or camera clipping from any angle.
   - Pressing `[E]` at the parked cart enters/exits Push Mode: positions Rajaraja cleanly outside rear geometry at `get_push_slot_world()` (`local z = -1.86`), drives cart translation via `CharacterBody3D.move_and_slide()` (preventing cart clipping into houses/walls), steers gently when moving, and plays speed-modulated `cart_creak.ogg`.

---

## 2. Verification & Remaining Limitations
- **Verified (`TEST_EXIT=0`):** `[PP V7 OK] Cart compound collision (parked=6, moving=6), push alignment (z=-1.86) & ground snap verified` + unobstructed visual verification in `01_player_beside_cart.png`, `02_player_pushing_cart.png`, `03_cart_front_view.png`, `04_cart_side_view.png`, and `05_cart_back_view.png`.
- **Remaining Limitations:** Draft oxen are intentionally omitted (per §5 rule against unrigged static cattle); the moving supply cart runs unattended along its scripted road loop while yielding cleanly to characters.
