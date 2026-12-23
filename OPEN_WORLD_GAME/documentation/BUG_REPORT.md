# Bug Report & Issue Tracker — *Meridian Coast*

## Resolved Issues (Milestone 0.1.0)
| ID | Component | Issue | Fix Applied | Verified |
|---|---|---|---|---|
| `BUG-001` | `WeatherSystem.gd` | GDScript 4.8 strict type inference failed on `var w := STATES[idx]` and `var idx := STATES.find(...)` | Added explicit `: String` and `: int` type annotations | Yes (`run_tests.ps1`) |
| `BUG-002` | `TouchControls.gd` | GDScript 4.8 strict type inference failed on `delta` and `clamped` from `InputEventScreenDrag` | Added explicit `: Vector2` annotations | Yes (`run_tests.ps1`) |
| `BUG-003` | `DrivableVehicle.gd` | Initial engine force (`1650`) and suspension stiffness (`38`) felt sluggish (`9.1 km/h` after 80 ticks) and sat low | Increased `max_engine_force` to `3800`, `suspension_stiffness` to `62`, `wheel_position.y` to `0.46`, `wheel_rest_length` to `0.18` | Yes (`24.6 km/h`, `4.49 m` straight-line) |
| `BUG-004` | `setup_android_sdk.ps1` | Android cmdline-tools `17093898` deprecated `sdkmanager.bat` and split semicolon package names via wrapper; Godot 4.8 requires `build-tools/36.1.0` | Switched to `android.exe sdk install` and installed `build-tools;36.1.0` + `platforms;android-36` | Yes (`build_android.ps1` APK verified) |

## Open / Known Limitations
| ID | Area | Description | Priority |
|---|---|---|---|
| `LIM-001` | Vehicle Visual Alignment | Need visual check of tire-to-fender clearance and `car_chassis.glb` ride height inside windowed `MeridianCoast.exe` (headless test showed `y=0.04` after 80 ticks, likely due to suspension settling near road top `y=0.07`). | Medium |
| `LIM-002` | Android Hardware Testing | APK builds and verifies cleanly, but has not yet been run on a physical Android device or emulator. | Medium |
| `LIM-003` | Play Store Fee | Google Play publishing requires a \$25 USD fee (not purchased). Local sideloading works freely. | Info |
| `LIM-004` | World Scale | Phase 4 vertical slice uses a 260×260 m flat valley floor with distant mountain ring; multi-km sculpted heightmap terrain streaming is Phase 5. | Planned |
| `LIM-005` | Character Detail | Characters are clean rigged humanoid prototypes (1,548 tris each) with rigid limb segment weighting — upgrading to smooth-deformed high-detail PBR characters with facial features is a planned art pass. | Planned |
