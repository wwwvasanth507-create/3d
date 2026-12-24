# V6 Live Audio & Regression Test Report

**Test Commands Executed Post-Edit:**
1. `tests/verify_audio_live.gd` (windowed Godot 4.8 Vulkan Forward+, NVIDIA RTX 4050)
2. `tests/test_ponniyin_perarasan.gd` (`--headless`, exit code `0` — `TEST_EXIT=0`)

---

## 1. Live 7-Bus Audio Verification (`[AUDIO LIVE V4]`)
- **Output Device:** Default | **MixRate:** `48000 Hz`
- **All 7 Audio Buses Verified Audible (`> -45 dBFS`, Unmuted):**

| Bus | Observed Peak | Muted |
|---|---:|---|
| `Master` | `-7.45 dBFS` | `false` |
| `Dialogue` | `-1.35 dBFS` | `false` |
| `Music` | `-26.60 dBFS` | `false` |
| `Ambience` | `-18.30 dBFS` | `false` |
| `Footsteps` | `-11.80 dBFS` | `false` |
| `Combat` | `-2.48 dBFS` | `false` |
| `UI` | `-6.52 dBFS` | `false` |

---

## 2. Automated Functional & Audio Suite (`test_ponniyin_perarasan.gd`)
- `[PP V4 OK] All 7 AudioBuses present (Master, Dialogue, Music, Ambience, Footsteps, Combat, UI)`
- `[PP V4 OK] Decoded 16/16 AI voice OGG files (ta + en)`
- `[PP V4 OK] 16 Footstep variations, Combat SFX, Ambience & 10 Epic Orchestral Scores verified`
- `[PP V3 OK] Rajaraja animations (21): ["Block", "Death", "Dodge", "HitReact", "Idle", "Interact", "Jump", "Listen", "LookAround", "Parry", "Recover", "Run", "Slash", "Slash2", "Speak", "StartMove", "StopMove", "SwordDraw", "TurnL", "TurnR", "Walk"]`
- `[PP V3 OK] Jaw lip-sync bone verified on Rajaraja rig`
- `[PP V3 OK] Mission 001 0->6 completed (+100 Pon) & Dialogue cinematic verified`
- `[PP V6 OK] Physics collisions (Street, Temple Stairs/Plinth, Ghat, Gopuram, Post, Stele), Camera SpringArm & Shaders verified`
- **`[PP V3 TEST] RESULT: ALL PONNIYIN PERARASAN V3 CHECKS PASSED`** (`TEST_EXIT=0`, **0 failures, 0 skipped**)
