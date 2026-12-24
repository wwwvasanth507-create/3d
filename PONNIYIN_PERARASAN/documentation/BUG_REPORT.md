# Bug Report & Known Limitations — *Ponniyin Perarasan*

## Errors Encountered (Milestone 0.1.0)
- **None** in Blender generation (`build_chola_village.py`, `all_valid=True`), Godot import (`12/12` models), or automated tests (`PP_TEST_EXIT=0`).

## Open Limitations (Explicitly Disclosed)
| ID | Area | Description | Priority |
|---|---|---|---|
| `PP-LIM-001` | Tamil Voice Acting | Windows only has English SAPI voices (`David`/`Zira`). No human Tamil voice recordings are bundled yet. `SubtitleManager.gd` has ready `.ogg` slots under `res://audio/voices/` for drop-in Tamil voice acting. | High |
| `PP-LIM-002` | Visual Character Upgrade | `rajaraja_chola.glb` is a rigged historical placeholder (`2,432 tris`, rigid limb weighting). High-detail smooth-deformed sculpted facial/armor pass planned. | Medium |
| `PP-LIM-003` | Interactive GPU Playthrough | Headless tests verified logic/animation/export; manual visual inspection inside windowed `PonniyinPerarasan.exe` is still recommended. | Medium |
| `PP-LIM-004` | Android Hardware Test | APK signed and verified on PC; physical Android phone testing awaits a USB-connected device. | Medium |
| `PP-LIM-005` | Play Store Fee | Google Play publishing requires a separate **\$25 USD** developer fee (not purchased). | Info |
