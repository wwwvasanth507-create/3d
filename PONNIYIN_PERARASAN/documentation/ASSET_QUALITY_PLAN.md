# ASSET QUALITY PLAN — PRODUCTION PHASE 4 (V4)

**Date:** 2026-12-24  
**Budget:** ₹0 (Blender 5.3.1, Godot 4.8 Forward+/Compatibility, FluidSynth 2.6.4, GeneralUser GS v2.0 SF2, Apache-2.0 / MIT local TTS tools)

## Staged Implementation Roadmap

1. **Stage A — AI Tamil Voice Quality Gate (`VOICE_QUALITY_AUDIT` → Verified Audio):**
   - Benchmark clean `Piper ValluvarNeural` vs `noisereduce`-denoised `Kokoro-82M-Tamil` (zero `dynaudnorm`, zero metallic `asetrate`) vs `F5-TTS-OpenBible-Tamil` on the 3 exact Quality Gate sentences.
   - Lock the cleanest natural deep Tamil voice pipeline, update `tools/generate_dialogue_audio.py`, regenerate WAV masters (44.1/48 kHz or clean 24 kHz) & OGGs with zero crackling/static.
2. **Stage B — Photorealistic Character Overhaul (`blender/scripts/build_chola_characters_v4.py`):**
   - Build a **continuous unified seamless body mesh** (`Subsurf` L2 smooth anatomical shading — NO cylinder/sphere seams at shoulders/elbows!), sculpted cheekbone/brow/eye-socket/nostril/philtrum/jawline face, layered glossy eyeballs + pupils, sculpted brow & hair strands, micro-detail skin pore/imperfection bump map & silk *zari* weave texture, ornate embossed *haram*/*keyura*/*udarabandha*, **forged steel blade with blood-groove fuller, carved cross-guard, wire-wrapped grip, engraved leather scabbard with bronze chape**, and `Paduka` sandals.
   - Differentiate all NPC meshes (Captain Veerapandi officer armor plates, Elder, Farmer, Merchant, Water Carrier, Villager) with varied proportions/skin tones and `Speak`/`Listen`/`Jaw` lip-sync rigs.
3. **Stage C — Architectural & World Realism (`blender/scripts/build_chola_world_v4.py`, `build_chola_temple_v4.py`, shaders):**
   - **Temple:** fluted octagonal pillars, projecting carved capitals, multi-course *adhishthana*, recessed figure shrines, tiered roof *kudu* dormer details, courtyard *prakara* colonnade arcade.
   - **Village Houses A/B/C:** exposed timber ceiling rafters & eaves, carved door lintels/shutters, lattice windows, weathered base plaster staining, clay ridge tile caps.
   - **Ground, Grass & River:** curved multi-blade 12-blade varied `grass_tuft.glb` clusters, soil/gravel/wheel-rut/footprint PBR blending in `terrain_chola.gdshader`, richer caustic shoreline & aquatic flora along `KaveriCanal`.
4. **Stage D — Epic Orchestral Score + 7-Bus Audio Mixer (`FluidSynth` + `AudioManager.gd`):**
   - Multi-bar orchestral MIDI compositions rendered through `GeneralUser-GS.sf2` + hall reverb for `Rajaraja Main`, `Royal Entry`, `Battle`, `Emotional`, `Village`, `Temple`, `Night`, `Mission Success`, `Mission Failure`.
   - Upgrade `AudioManager.gd` & `AudioSettingsMenu.gd` to all **7 buses** (`Master`, `Dialogue`, `Music`, `Ambience`, `Footsteps`, `Combat`, `UI`) + stride-phase-synced 4-surface footsteps + combat/world SFX.
5. **Stage E — Lighting Presets, Cinematic Cuts, Verification & Dual Builds:**
   - 5 lighting presets (`Early morning`, `Bright daytime`, `Golden evening`, `Sunset`, `Night`), multi-shot close-up/OTS/reaction cuts in `CinematicDirector.gd`, separate `PC HIGH`/`PC MEDIUM`/`ANDROID` graphics tiers, live 7-bus audio test, RTX 4050 V4 screenshot QA, Windows EXE + Android APK rebuild, 9 required V4 reports, Git commit.
