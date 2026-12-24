# Graphics Audit — *Ponniyin Perarasan* Baseline (Pre-V1)

**Reference Screenshot:** `backups/baseline_before_v1.jpg` (captured live by Game Director at `143 FPS` on Windows 11 / RTX 4050, `1280×720`, `High` preset, Godot `4.8.stable` Forward+).

## Visual Defects Identified
| # | Area | Severity | Current Issue Observed |
|---|---|---|---|
| 1 | **Floating 3D Labels** | **CRITICAL** | Oversized `"கல்வெட்டு [A] / Inscription Stele"` `Label3D` obstructs the screen center and temple gopuram. |
| 2 | **Player Character (`rajaraja_chola.glb`)** | **CRITICAL** | Disconnected cylinder/box limbs with shoulder gaps, featureless mannequin head (no eyes, brows, nose, lips, ears, beard), no hands/fingers, plastic sheen, stiff stance, basic 5-action animation set. |
| 3 | **Terrain & Road (`CholaVillageWorld.gd`)** | **CRITICAL** | Perfectly flat 260×260 m plane (`BoxMesh`) with flat tan strip road, neon-saturated grass, zero soil/edge blending, zero ground relief, zero grass tufts/shrubs/pebbles. |
| 4 | **Kaveri Canal & Water (`water.gdshader`)** | **HIGH** | Flat striped light-blue `PlaneMesh` resting *on top* of grass with no sunken banks, no embankment stones, no *padithurai* steps, no reeds, weak reflection/Fresnel. |
| 5 | **Architecture (Temple, Gopuram, Houses, Stele)** | **CRITICAL** | Over-exposed, flat cream/peach solid Principled BSDF colors with zero normal maps, zero roughness variation, zero AO, zero mortar/ashlar stone courses, flat planar roofs instead of corrugated terracotta tiles, blank yellow rectangle on inscription stele. |
| 6 | **Vegetation (`coconut_palm.glb`, `tree_broadleaf.glb`)** | **HIGH** | Broadleaf tree looks like a smooth lollipop puffball; palm fronds are flat green planks casting stiff cross shadows; uniform repeats with zero shrubs or ground cover. |
| 7 | **Lighting & Color Grading** | **HIGH** | Over-exposed highlights (`light_energy = 1.75` + high albedo colors), harsh flat shadow contrast, washed-out sky without clouds, zero color grading, zero contact shadows/reflection probe. |
| 8 | **Environmental Storytelling / Props** | **HIGH** | Empty village lane with only houses and lamps — missing carts, clay pots, market stalls, village well, granaries, stone boundary walls, ground clutter, varied villagers. |
| 9 | **Camera & Polish** | **MEDIUM** | Rigid spring arm without smooth follow damping, FOV sprint kick, adjustable presets, or conversation framing. |

## What Works & Must Be Preserved
- Full Mission 001 (`காவிரியின் மைந்தன்`) 5-stage progression (`NPC_Veerapandi` → `KaveriBankAnchor` → `InscriptionStele [A]` → `TrainingPost` ×3 → `NPC_ElderKandan`).
- Bilingual Tamil+English subtitle manager (`SubtitleManager.gd`) with `[A]`/`[B]`/`[C]` evidence badges and `.ogg` voice slots.
- Tamil font rendering (`Nirmala UI` / `Noto Sans Tamil`), Pause Menu, subtitle toggle, JSON Save/Load (`F5`/`F9`), Android touch controls, zero errors.
