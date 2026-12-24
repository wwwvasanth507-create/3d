# CHARACTER V2 REPORT — பொன்னியின் பேரரசன் (The Emperor of the Cholas)

**Date:** 2026-12-24  
**Script:** `blender/scripts/build_chola_characters_v2.py` (Blender 5.3.1, glTF 2.0 `export_yup=True`)  
**Engine:** Godot 4.8 Forward+ (`RajarajaPlayer.gd` + `LivingNPC.gd`)

## 1. Historical Grounding of Rajaraja Chola I

| Element | Evidence Grade | Source / Basis |
|---|---|---|
| Hair bun (*kesabandha*), absence of tall pointed fantasy crown in everyday attire | **[A] / [B]** | 11th-century Brihadisvara Temple inner-corridor mural of Rajaraja I with guru Karuvurar (earliest surviving royal portrait in India) shows hair bound in a *kesabandha* bun rather than a towering spire crown. |
| Antique-gold *patta* circlet, bead *haram* necklaces, *keyura* armlets, *kundala* drop earrings | **[B]** | Informed by 10th–11th century Chola bronze iconography (Tanjore/Nagapattinam corpus). |
| Pleated *veshti*/*antariya*, deep-maroon *angavastram*/*uttariya* silk shawl, *kamarbandh* waist sash | **[B]** | Historically informed South Indian royal dress reconstruction. |
| Moderate rounded *karanda-makuta* (Ceremonial) & bronze pauldrons (Battle-Ready) | **[B] / [C]** | Ceremonial form inspired by Chola bronzes; gameplay armor variant toggles via `F2` or Pause Menu. |

## 2. Three Swappable Player Appearances (`F2` / Pause Menu)

1. **Everyday Royal (`rajaraja_chola.glb`)** — Default. *Kesabandha* hair bun + gold bun clasp, delicate antique-gold beaded *patta* circlet with ruby cabochon, dual parabolic sculpted gold bead *haram* necklaces, deep-maroon silk *angavastram* & pleated *uttariya*, *udayaval* sword & leather scabbard.
2. **Ceremonial (`rajaraja_ceremonial.glb`)** — Moderate rounded *karanda-makuta* crown (no fantasy spire).
3. **Battle-Ready (`rajaraja_battle.glb`)** — Bronze *patta* brow guard, sculpted dark-bronze shoulder pauldrons, armored torso cuirass.

All 3 share identical 19-animation rigs, skeleton hierarchy, and seamless runtime hot-swapping via `GameState.cycle_appearance()` while preserving facing yaw and position.

## 3. Anatomy & Visual QA Fixes Applied During V2 Inspection

Visual inspection of the first V2 close-up (`02_rajaraja_closeup.png`) and side profile (`03_rajaraja_side_view.png`) caught and resolved 4 real pixel defects:

- **Neck-to-jaw hourglass crease:** Replaced narrow `0.059 m` mid-neck pinch with continuous `0.088 → 0.072 → 0.070 → 0.078 m` lofted contour meeting a widened `0.106 m` trapezius torso base.
- **Eyes & facial proportions:** Enlarged warm almond sclera (`0.0155 m`), dark iris (`0.0092 m`), softened upper/lower eyelids shifted forward, slightly arched eyebrows, trimmed chin beard hugging the jaw line closely.
- **Joint continuity:** Widened shoulder spheres (`0.078 m`) and added elbow bridge spheres (`0.049 m`).
- **Scabbard clipping & resting sword angle:** Moved leather scabbard outward to `x = +0.252 m` (clearing the `0.200 m` *veshti*/thigh radius so it hangs as one continuous piece with gold belt mount) and lowered resting sword pitch from `1.26 rad` (`~72°`) to `0.68 rad` (`~39°`) so it no longer points horizontally into Captain Veerapandi during dialogue.

## 4. 19 Blended Skeletal Animations (Verified in Godot 4.8)

`Block`, `Death`, `Dodge`, `HitReact`, `Idle`, `Interact`, `Jump`, `LookAround`, `Parry`, `Recover`, `Run`, `Slash`, `Slash2`, `StartMove`, `StopMove`, `SwordDraw`, `TurnL`, `TurnR`, `Walk`.

## 5. Living-World NPC Cast (6 Distinct Roles, Zero Clones)

| Role | GLB Asset | Behavior |
|---|---|---|
| Captain Veerapandi (Chola Officer `[C]`) | `chola_guard.glb` | Rounded dark-bronze helm, crest, shield, spear; triggers Scene 05 4-shot dialogue cinematic |
| Village Farmer (`[C]`) | `npc_farmer.glb` | Cotton head wrap, shoulder towel, earth-toned *veshti*; short patrol; Mission 001 stage 1→2 |
| Merchant | `npc_merchant.glb` | Terracotta turban, bead necklace; tending market stalls |
| Water Carrier | `npc_water_carrier.glb` | Carrying terracotta water pot from Kaveri *padithurai* steps to village well |
| Patrolling Villager | `npc_villager_a.glb` | Walking west street avenue with idle pauses |
| Elder Kandan (`[C]`) | `npc_character.glb` | Grey hair, cotton shawl, wooden staff near *Rajarajan Tiruvasal*; completes Mission 001 |

All NPCs run distance-based animation culling (`_anim_player.active = d < 52.0 m`).

## 6. Known Character Limitations (Honest Scope)

- Procedural lofted-and-subdivided anatomy (`~10.2k` tris hero, `~6–7k` tris NPCs) is clearly recognizable and historically dressed, but does not reach hand-sculpted ZBrush/MetaHuman photorealism (strict ₹0 budget, zero purchased scans).
- Cloth uses static pleated geometry with bone weighting rather than real-time Verlet/cloth simulation.
- Facial expressions are baked neutral (no lip-sync blendshapes yet).
