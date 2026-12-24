# Rendering Configuration — *Ponniyin Perarasan* V2

- **Engine:** Godot `4.8.stable.official.6b1d9928d`
- **PC Renderer:** `Vulkan 1.4.312` — `Forward+` (`config/features = ["4.8", "Forward Plus"]`)
- **Mobile/Android Renderer:** `gl_compatibility` (`renderer/rendering_method.mobile="gl_compatibility"`) with `ETC2/ASTC` VRAM texture compression enabled
- **Tonemapping & Color Grading:** `ACES Filmic`, `tonemap_exposure = 0.88`, `contrast = 1.05`, `saturation = 0.96` (deliberately muted natural cinematic look — zero excessive orange cast!)
- **Presets:**
  - `HIGH` (PC default): `1.0×` scale, MSAA `2×`, 4-split shadows (`140 m`), `SSAO`, `Glow`, `ReflectionProbe`, `1,400` grass tufts, `5` time-of-day presets.
  - `MEDIUM`: `0.90×` scale, MSAA `2×`, 2-split shadows (`92 m`), `Glow`, `ReflectionProbe`, `900` grass tufts.
  - `LOW` (Android default): `0.72×` Android / `0.80×` PC, MSAA off, orthogonal shadows (`52 m`), `SSAO`/probe off, `260` grass tufts, `30 FPS` cap on Android.
