# VISUAL REALISM AUDIT — V3 → V4

**Date:** 2026-12-24  
**Inspected Baseline:** `documentation/screenshots_v3/01..11.png`

## Detailed Element Inspection

1. **Rajaraja Face & Anatomy (`02_rajaraja_front_closeup.png`, `03..05.png`):**
   - Neck/jaw seam from V2 is clean, beads (`HaramUpper`/`HaramLower`) and `Paduka` sandals are visible, scabbard hangs cleanly.
   - **Remaining gaps:** Separate `Shoulder_1`, `Elbow_1`, `UA_1`, `FA_1` sub-meshes create visible crease lines at bicep/elbow joints; flat `Brow`/`LidU`/`EyeW` overlays look sculptural-primitive under close-up shadow; bare blade (`SwordBlade`) is a simple untextured grey bevel box without blood-groove fuller or forged steel grain; neck/collarbone/pectoral musculature lacks subtle sculpted definition.
2. **Hero Outfit & Jewellery Details:**
   - Silk `Angavastram`/`Uttariya` reads smooth rather than having woven thread normal micro-detail & stitched zari borders; gold cylinders (`Keyura`, `Bangle`) lack beaded relief edges.
3. **Temple & Architecture (`07_temple_v3_architecture.png`):**
   - Sacred *Rajarajan Tiruvasal* (`2,312 tris`) vs 13-tier *Sri Vimana* (`7,372 tris`) silhouette & 9.5 m *prakara* courtyard spacing are historically grounded, **but** individual tier shrine boxes (`KF`, `KB`), flat *Mahamandapa* side panels, and house plaster walls lack fine fluted columns, sculpted roof tile ridge caps, timber eave rafters, window *jali* fretwork, and cavity AO texture grime near plinths.
4. **Terrain, Grass & Shoreline (`06_kaveri_shoreline_fixed.png`):**
   - V3.1 analytical water wave shader eliminated all diagonal grid seams and zebra stripes cleanly.
   - **Remaining gaps:** `grass_tuft.glb` (`1,800` instances) is built from stiff flat pointed wedges (`v3_09` foreground bank); earthen road uses uniform brown normal noise without fine pebble gravel contrast or subtle damp mud shading near river edge.
5. **Camera & Lighting (`01`, `09`, `10`, `11`):**
   - Notice Part 4 requests 5 presets: `Early morning`, `Bright daytime`, `Golden evening`, `Sunset`, `Night` (V3 had `Late Afternoon` instead of dedicated warm non-orange `Sunset`, so V4 will cleanly expose all 5 requested presets!).
   - Cutscene camera can add slow close-up / reaction shots between over-the-shoulder angles.
