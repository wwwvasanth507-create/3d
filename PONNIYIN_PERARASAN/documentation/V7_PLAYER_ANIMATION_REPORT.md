# V7 Hero & NPC Animation Report

**Files Changed:** `blender/scripts/build_chola_characters_v5.py`, `godot/characters/RajarajaPlayer.gd`

---

## 1. Animation States Implemented & Updated (`26` Hero / `9` NPC Actions)
- **Hero (`RajarajaPlayer` — all `26` actions verified in Godot):**
  `"Block", "CarryHold", "Death", "Dodge", "FarmWork", "HitReact", "Idle", "Interact", "Jump", "Listen", "LookAround", "Parry", "PushCart", "Recover", "Run", "Slash", "Slash2", "Speak", "StartMove", "StopMove", "SwordDraw", "SwordIdle", "SwordSheath", "TurnL", "TurnR", "Walk"`.
- **New Hero Actions:**
  - **`PushCart` (`29` frames, looped):** 12-bone leaning two-hand push stride synchronized to `ParkedCart.step_push()`.
  - **`SwordIdle` (`48` frames, looped) & `SwordSheath` (`20` frames):** Combat stance automatically settles through `SwordIdle` after slashes/parries and sheaths smoothly after timeout or manual `[R]` toggle.
- **New NPC Work Actions:** `FarmWork` (`44` frames, bent soil-tending loop) and `CarryHold` (`29` frames, two-hand basket/jar carrying stride).

---

## 2. Skinning & Rigging Fixes Verified visually
1. **Eliminated Walking Calf/Veshti Poke-Through:** Increased `calf_l` / `calf_r` blend weights near the ankle hem (`0.60 -> 0.92`) and widened lower skirt radius slightly across ALL 9 hero & NPC rigs (`09_player_walking_village.png` confirms zero shin poke-through mid-stride).
2. **Eliminated Guard Cuirass & Shoulder Clipping:** Increased `GuardCuirassV5` conform clearance (`offset=0.020, thickness=0.008`), verified cleanly in `01_player_beside_cart.png`.
3. **Outward Sword Clearance & Foot-Slide Sync:** Flared `_build_udayaval_on_hand` grip vector (`(-0.15, -0.74, -0.66)`) outward away from the right thigh, and calibrated `RajarajaPlayer.gd` `_anim_player.speed_scale` (`hs / (walk_speed * 0.88)` and `hs / (sprint_speed * 0.86)`) with phase-locked footstep foley.
- **Remaining Limitations:** Hero sword remains physically parented to `hand_r` rather than reparenting at runtime into `JoinedScabbardV5` during exploration (`SwordSheath` provides visual transition motion).
