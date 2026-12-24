# Known Limitations & Honest Engineering Disclosure — Phase 4 (`0.4.0`)

1. **Multi-Speaker Neural Tamil Voices vs Single-Model Cadence Variations:**  
   Under the ₹0, zero-paid-API, no-auth-bypass policy, all Tamil lines in V4 are synthesized via Apache-2.0 **`Jeyaram-K/piper-tamil-voices` (`ta_IN-ValluvarNeural-medium`)**. While this completely resolved V3's Kokoro HF hiss and crackling (`<0.15%` HF energy vs `39.5%`), it is a **single male speaker model**: differences between Rajaraja, Captain Veerapandi, Farmer, and Elder are created through clean VITS speaking rate/variance (`length_scale`, `noise_scale`) and warm baritone/clarity EQ rather than truly distinct human neural speakers (or dramatic theatrical film actors). Obtaining authentic multi-actor Tamil emotional performances requires either gated HF models (e.g., `ai4bharat/IndicF5` voice cloning with user HF token) or real Tamil voice actors / commercial studio APIs (which cost money and were not used).

2. **Phoneme Lip-Sync Approximation (`Jaw` Envelope Drive):**  
   Character dialogue animation drives a real skeletal `Jaw` bone in real time from `AudioServer.get_bus_peak_volume_left_db("Dialogue", 0)` plus `Speak`/`Listen` body-gesture cycles. Full multi-shape phoneme/viseme blendshapes (`A/I/U/O/M/Th`) and micro-eyelid blinks are not yet authored in the glTF rig.

3. **Procedural Anatomical Realism Bounds:**  
   While V4's unified voxel-remeshed + smoothed anatomy eliminates V3 cylinder seams, bald scalp, boxy lips, and detached gear, characters are built procedurally in Blender Python (`~18k–24k tris`) with `1024×1024` procedural pore/fabric maps. They do not equal AAA scanned actors using 4K photogrammetry, cloth physics (`SoftBody3D`), or groom hair strands.

4. **Physical Android Hardware Execution:**  
   A signed `arm64-v8a` Android APK (`PonniyinPerarasan.apk`) is exported and cryptographically verified via `apksigner` on Windows, configured with the `LOW` 30 FPS mobile graphics profile (`scaling_3d_scale = 0.72`). However, actual frame rate, touch usability, thermal throttling, and speaker playback have NOT been tested on a physical Android phone because no Android device is attached to this workstation (`adb devices` empty).

5. **Publication Store Fee Disclosure (Zero-Cost Policy):**  
   Preparing APK/AAB artifacts locally costs **₹0**. However, publishing publicly on Google Play Store requires a mandatory one-time **$25 USD** Google Play Console developer registration fee (never hidden or claimed free).
