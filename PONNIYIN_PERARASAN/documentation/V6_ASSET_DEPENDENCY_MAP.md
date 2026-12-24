# V6 Asset & Runtime Dependency Map

```mermaid
flowchart TD
    Project["godot/project.godot"] --> MainScene["scenes/MainVillage.tscn -> CholaVillageWorld.gd"]
    Project --> Autoloads["GameState | QualityManager | AudioManager | SubtitleManager"]

    MainScene --> Player["RajarajaPlayer.gd -> GameState.APPEARANCE_MODELS (3 variants + _lod1.glb)"]
    MainScene --> Temple["brihadeeswarar_temple.glb + gopuram_rajarajan.glb + stone_wall.glb"]
    MainScene --> Houses["chola_house_thinnai/b/c.glb + market_stall + well + bullock_cart + ghat_steps + stele"]
    MainScene --> CC0["cc0_models/* (trees, ferns, boulders, pots, barrel, table)"]
    MainScene --> Shaders["terrain_chola.gdshader (cc0_2k maps) + water_kaveri.gdshader + sky_chola.gdshader"]
    MainScene --> NPCs["LivingNPC.gd -> chola_guard + 5 villager/elder/merchant GLBs"]
    MainScene --> Cinem["CinematicDirector.gd -> SubtitleManager -> AudioManager (7 buses)"]

    AudioManager --> Voices["godot/audio/voices/{ta,en}/m001_*.ogg (tools/generate_dialogue_audio.py)"]
    AudioManager --> Music["godot/audio/music/*.ogg (tools/generate_epic_music_v4.py)"]
    AudioManager --> Foley["godot/audio/sfx/*.ogg (tools/generate_v4_foley.py)"]
```

## Exact Loading Verification
1. **Hero Asset Loading (`RajarajaPlayer.gd:82-92`):** Loads `GameState.APPEARANCE_MODELS[idx]` (`rajaraja_chola.glb`, `rajaraja_ceremonial.glb`, `rajaraja_battle.glb`), switching to `*_lod1.glb` only when `QualityManager.current_preset == "LOW"` or Android. Confirmed NOT loading V1–V4 placeholders.
2. **Temple & Village Loading (`CholaVillageWorld.gd:395-450`):** Uses `_place_glb()` loading `brihadeeswarar_temple.glb`, `gopuram_rajarajan.glb`, `chola_house_thinnai/b/c.glb`, `coconut_palm/_b.glb`, `grass_tuft.glb`, and `cc0_models/*.gltf`. Confirmed V5 geometry IS displayed in-game, **HOWEVER collision shapes (`col_size`) in `_place_glb()` are mismatched or omitted.**
3. **Training Post & Stele (`TrainingPost.gd`, `CholaVillageWorld.gd:529-541`):** Load `training_post.glb` and `chola_inscription_stele.glb` directly with no physics body attached.
4. **Audio Routing (`AudioManager.gd` + `default_bus_layout.tres`):** Plays 44.1 kHz OGGs (`voices/ta/*.ogg`, `voices/en/*.ogg`) on `Dialogue`, orchestral `music/*.ogg` on `Music`, 4-variant surface foley on `Footsteps`, weapons on `Combat`, 3D world loops on `Ambience`, and interface cues on `UI`.
