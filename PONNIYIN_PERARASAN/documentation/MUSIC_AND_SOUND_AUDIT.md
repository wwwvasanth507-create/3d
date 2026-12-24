# MUSIC AND SOUND AUDIT — V3 → V4

**Date:** 2026-12-24  
**Inspected System:** `godot/audio/AudioManager.gd`, `default_bus_layout.tres`, `tools/generate_sfx_and_music.py`, `godot/characters/RajarajaPlayer.gd`.

## Audit Findings

| System | V3 Implementation | Concrete Limitation for Epic Cinema (Phase 4) | V4 Upgrade |
|---|---|---|---|
| **Audio Bus Layout** | 6 buses (`Master`, `Music`, `Dialogue`, `SFX`, `Ambience`, `UI`) | `FOOTSTEPS` and `COMBAT` shared `SFX`; user requires independent mix & volume sliders | **7-bus master layout:** `Master`, `Dialogue`, `Music`, `Ambience`, `Footsteps`, `Combat`, `UI` |
| **Background Score** | Procedural additive sine waves (`pluck_veena`, `mridangam_pulse`) | Lacks orchestral string ensembles, low brass (horns/trombones/tuba), booming war drums/timpani, choir texture, harmonic depth, and cathedral hall reverb | **FluidSynth `2.6.4` + GeneralUser GS v2.0 SF2** multi-track orchestral MIDI (`mido`) scores rendered cleanly + FFmpeg stereo hall convolution reverb (`Rajaraja Main`, `Royal Entry`, `Battle`, `Emotional`, `Village`, `Temple`, `Night`, `Mission Success/Failure`) |
| **Footsteps** | Fixed timer (`0.44 s` / `0.28 s`), only Dirt/Stone/Wood (`2` clips each) | Doesn't fire on **exact stride landing frames**, no **`Grass`** surface detection, and 2 variations repeat too predictably | **Stride-phase-synced** footsteps (`0.0` / `0.5` gait cycle crossings inside `Walk`/`Run`) + **4 natural variations** each for Dirt, Stone, Grass, Wood + subtle ankle/cloth rustle |
| **Combat & Env SFX** | Single-layer synthetic noise bursts | Metallic clashes, leather/silk/ornament Foley, market chatter, pottery/wood handling, and shoreline splashes can sound much richer and multi-layered | Multi-layered 44.1 kHz studio SFX (fuller steel draw, triple-layered slash/clash, deep wooden thud, bronze/brass ring, subtle armour/cloth shuffle, spatial 3D village & shoreline emitters) |
