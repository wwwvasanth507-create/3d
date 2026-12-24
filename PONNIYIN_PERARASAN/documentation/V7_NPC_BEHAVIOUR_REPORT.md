# V7 Living Village NPC Behaviour & Navigation Report

**Files Changed:** `godot/world/LivingNPC.gd`, `godot/world/CholaVillageWorld.gd`, `blender/scripts/build_chola_houses_v5.py`

---

## 1. Living Village Roster & Spatial Separation (`12` Interactive & Ambient NPCs)
All NPCs run as `CharacterBody3D` (`collision_layer = 4`, `collision_mask = 1 | 2 | 4`) with `CapsuleShape3D(0.28, 1.72)`, forward feeler raycast obstacle avoidance (`_steer_direction`), player proximity repulsion (`1.35 m`), stuck recovery, and distance animation/visibility culling (`anim < 48 m`, `visible < 105 m`):
1. `NPC_Veerapandi` (`guard`) — South avenue guard captain & Mission 001 briefing (`[E]`).
2. `NPC_Farmer` (`farmer`) — Eastern farming yard (`FarmWork` tending, Morning/Day/Evening schedule switching, 3-line `[E]` dialogue).
3. `NPC_Merchant` & `NPC_Merchant2` (`merchant`) — Tending market stalls 1 & 2 with `Speak` shopkeeper gestures and evening return schedules.
4. `NPC_WaterCarrier` (`water_carrier`) — Carrying water pot from Kaveri bathing ghat steps to the village stone well.
5. `NPC_BasketCarrier` (`basket_carrier`) — Hauling newly modeled single handheld `carry_basket.glb` (`484 tris`) with `CarryHold` animation between grain storage and stalls.
6. `NPC_Worker` (`worker`) — Carrying `carry_basket.glb` near eastern yard & cart zone.
7. `NPC_Guard1` & `NPC_Guard2` (`guard`) — Patrolling western road shoulder and eastern Rajarajan Tiruvasal entrance.
8. `NPC_Villager` & `NPC_VillagerB` (`villager`) — Paired village conversation near western *thinnai* verandah and avenue stroll.
9. `NPC_ElderKandan` (`elder`) — Shrine gateway quest completion dialogue (`[E]`).

---

## 2. Verification & Remaining Limitations
- **Verified (`TEST_EXIT=0`):** `[PP V7 OK] Living village 12 NPCs (CharacterBody3D navigation + time schedules) verified`; visual confirmation across `01_`, `06_`, `07_`, `08_`, `09_` screenshots.
- **Remaining Limitations:** NPC avoidance uses lightweight multi-ray feeler steering + `move_and_slide()` rather than a full baked `NavigationMesh` (`NavigationServer3D`), chosen intentionally to keep terrain/dynamic-cart startup fast while avoiding wall or cart clipping.
