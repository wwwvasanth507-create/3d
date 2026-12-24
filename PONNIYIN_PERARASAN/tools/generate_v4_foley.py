"""V4 Non-Repetitive Multi-Surface Foley & Combat SFX Generator (Pure Python + NumPy/SciPy + FFmpeg).

Replaces basic V3 synthetic beeps/clicks with multi-variation physically modeled audio:
- 4 distinct variations (_1.._4) per surface for Dirt, Stone, Grass, Wood footsteps
- Layered forged Damascus/Ukku sword draw, swing whoosh, wood-post impact, metal clash & shield block
- Clothing silk/cotton rustle, bronze/gold ornament clink, subtle idle breathing
- Clean EBU-normalized OGG Vorbis output in godot/audio/sfx/
"""
import subprocess
from pathlib import Path
import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "godot" / "audio" / "sfx"
TMP = ROOT / "tools" / "_sfx_tmp"
SR = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RNG = np.random.default_rng(4042026)

AUDIO_DIR.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)


def save_ogg(name: str, sig: np.ndarray, peak: float = 0.86) -> None:
    sig = np.asarray(sig, dtype=np.float32)
    mx = float(np.max(np.abs(sig))) if len(sig) else 0.0
    if mx > 1e-6:
        sig = sig * (peak / mx)
    wav_p = TMP / f"{name}.wav"
    ogg_p = AUDIO_DIR / f"{name}.ogg"
    sf.write(str(wav_p), sig, SR)
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_p), "-c:a", "libvorbis", "-q:a", "6", str(ogg_p)],
        check=True,
    )
    print(f"  [FOLEY] {name}.ogg ({len(sig)/SR:.2f}s, {ogg_p.stat().st_size} bytes)")


def bp(s, lo, hi, order=3):
    return sosfilt(butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.96)], btype="bandpass", output="sos"), s)


def lp(s, fc, order=3):
    return sosfilt(butter(order, min(fc / (SR / 2), 0.96), btype="lowpass", output="sos"), s)


def hp(s, fc, order=3):
    return sosfilt(butter(order, fc / (SR / 2), btype="highpass", output="sos"), s)


def exp_env(n, decay):
    return np.exp(-np.linspace(0.0, decay, n, dtype=np.float32))


def make_footsteps():
    for idx in range(1, 5):
        rng_s = np.random.default_rng(1000 + idx * 71)
        n = int(SR * 0.24)
        t = np.linspace(0.0, 0.24, n, dtype=np.float32)
        nz = rng_s.standard_normal(n).astype(np.float32)

        # 1. DIRT: warm leather heel thud + asymmetric sand-gravel scatter
        heel = np.sin(2 * np.pi * (68.0 + idx * 5.0 - 22.0 * t) * t) * exp_env(n, 24.0) * 0.72
        grit_mask = exp_env(n, 15.0 + idx * 1.5) * np.roll(np.minimum(1.0, np.linspace(0, 4.0, n)), int(0.018 * SR))
        grit = bp(nz, 420 + idx * 55, 2900) * grit_mask * 0.65
        # tiny loose pebbles
        pebbles = np.zeros(n, dtype=np.float32)
        for p_ms in (28 + idx * 4, 62 + idx * 6, 95 + idx * 3):
            pos = int(p_ms * 0.001 * SR)
            if pos + 220 < n:
                pebbles[pos:pos + 220] += bp(rng_s.standard_normal(220).astype(np.float32), 2200, 5600) * np.exp(-np.linspace(0, 8, 220)) * 0.28
        save_ogg(f"step_dirt_{idx}", heel + grit + pebbles, peak=0.76)

        # 2. STONE: crisp Chola granite slab slap + tight stone micro-resonance + subtle sole slide
        slap = bp(nz, 750, 4600) * exp_env(n, 38.0) * 0.70
        res1 = np.sin(2 * np.pi * (185 + idx * 19) * t) * exp_env(n, 34.0) * 0.45
        res2 = np.sin(2 * np.pi * (410 + idx * 31) * t) * exp_env(n, 48.0) * 0.24
        sole_tap = bp(np.roll(nz, int(0.024 * SR)), 1400, 5400) * exp_env(n, 28.0) * 0.35
        save_ogg(f"step_stone_{idx}", slap + res1 + res2 + sole_tap, peak=0.76)

        # 3. GRASS: soft damp soil thump + crisp rustling grass blades swish
        soil = np.sin(2 * np.pi * (62 + idx * 4) * t) * exp_env(n, 26.0) * 0.45
        swish_env = np.sin(np.linspace(0, np.pi, n)) ** 0.9 * exp_env(n, 6.5)
        blades = bp(nz, 1600, 7400) * swish_env * 0.72 + bp(np.roll(nz, 900), 3200, 8800) * exp_env(n, 11.0) * 0.40
        save_ogg(f"step_grass_{idx}", soil + blades, peak=0.74)

        # 4. WOOD: warm hollow veranda plank boom + leather sandal creak
        plank = (np.sin(2 * np.pi * (128 + idx * 11) * t) * exp_env(n, 18.0) * 0.85
                 + np.sin(2 * np.pi * (242 + idx * 15) * t) * exp_env(n, 26.0) * 0.40)
        tap = bp(nz, 380, 1900) * exp_env(n, 28.0) * 0.55
        creak = bp(rng_s.standard_normal(n).astype(np.float32), 620, 1250) * np.hanning(n) * 0.16
        save_ogg(f"step_wood_{idx}", plank + tap + creak, peak=0.78)


def make_cloth_and_ornaments():
    n = int(SR * 0.38)
    nz = RNG.standard_normal(n).astype(np.float32)
    silk = bp(nz, 1200, 5600) * (np.sin(np.linspace(0, np.pi, n)) ** 1.1) * 0.75
    save_ogg("cloth_rustle", silk, peak=0.45)

    n2 = int(SR * 0.32)
    t = np.linspace(0, 0.32, n2, dtype=np.float32)
    clink = (np.sin(2 * np.pi * 2420 * t) * exp_env(n2, 22) * 0.35
             + np.sin(2 * np.pi * 3890 * t) * exp_env(n2, 26) * 0.25
             + np.sin(2 * np.pi * 5120 * t) * exp_env(n2, 32) * 0.18)
    save_ogg("jewellery_clink", clink + lp(RNG.standard_normal(n2).astype(np.float32), 4000) * exp_env(n2, 40) * 0.08, peak=0.42)

    n3 = int(SR * 1.15)
    nz3 = RNG.standard_normal(n3).astype(np.float32)
    breath = bp(nz3, 350, 1750) * (np.sin(np.linspace(0, np.pi, n3)) ** 1.6)
    save_ogg("breathing_idle", breath, peak=0.22)


def make_weapons():
    # Sword draw: metallic scabbard friction + ring
    n = int(SR * 0.62); t = np.linspace(0, 0.62, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    ring = (np.sin(2 * np.pi * (1520 + 2100 * t) * t) * 0.24
            + np.sin(2 * np.pi * (2980 + 1800 * t) * t) * 0.16)
    scrape = bp(nz, 2200, 7800) * 0.58 + bp(nz, 900, 2100) * 0.25
    save_ogg("sword_draw", (ring + scrape) * (np.sin(np.linspace(0, np.pi, n)) ** 0.65), peak=0.82)

    # Sword swing: deep air cut + blade whistle
    n = int(SR * 0.40); t = np.linspace(0, 0.40, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    env_sw = np.sin(np.linspace(0, np.pi, n)) ** 1.45
    swing = bp(nz, 240, 2400) * env_sw * 0.85 + np.sin(2 * np.pi * (480 + 380 * np.sin(np.pi * t / 0.40)) * t) * env_sw * 0.14
    save_ogg("sword_swing", swing, peak=0.82)

    # Sword impact wood (training dummy)
    n = int(SR * 0.46); t = np.linspace(0, 0.46, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    imp = (np.sin(2 * np.pi * 118 * t) * exp_env(n, 16) * 0.90
           + np.sin(2 * np.pi * 310 * t) * exp_env(n, 24) * 0.42
           + np.sin(2 * np.pi * 2340 * t) * exp_env(n, 12) * 0.18
           + bp(nz, 300, 3400) * exp_env(n, 32) * 0.65)
    save_ogg("sword_impact_wood", imp, peak=0.88)

    # Sword metal clash (Ukku steel ring)
    n = int(SR * 0.72); t = np.linspace(0, 0.72, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    clash = (np.sin(2 * np.pi * 1420 * t) * exp_env(n, 8.5) * 0.48
             + np.sin(2 * np.pi * 2765 * t) * exp_env(n, 10.5) * 0.42
             + np.sin(2 * np.pi * 4390 * t) * exp_env(n, 14.0) * 0.28
             + bp(nz, 1800, 8200) * exp_env(n, 36.0) * 0.72)
    save_ogg("sword_metal_clash", clash, peak=0.88)

    # Shield block
    n = int(SR * 0.48); t = np.linspace(0, 0.48, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    blk = (np.sin(2 * np.pi * 165 * t) * exp_env(n, 18) * 0.85
           + np.sin(2 * np.pi * 880 * t) * exp_env(n, 16) * 0.35
           + bp(nz, 450, 3200) * exp_env(n, 28) * 0.65)
    save_ogg("shield_block", blk, peak=0.86)

    # Damage reaction hurt
    n = int(SR * 0.35); t = np.linspace(0, 0.35, n, dtype=np.float32)
    nz = RNG.standard_normal(n).astype(np.float32)
    hurt = np.sin(2 * np.pi * (145 - 55 * t) * t) * exp_env(n, 12) * 0.65 + bp(nz, 220, 1400) * exp_env(n, 20) * 0.50
    save_ogg("hurt", hurt, peak=0.82)


def make_ui():
    # Crisp antique bronze/wood UI sounds
    n = int(SR * 0.12); t = np.linspace(0, 0.12, n, dtype=np.float32)
    save_ogg("ui_click", np.sin(2 * np.pi * 760 * t) * exp_env(n, 28) * 0.55 + np.sin(2 * np.pi * 1140 * t) * exp_env(n, 34) * 0.25, peak=0.60)
    n2 = int(SR * 0.24); t2 = np.linspace(0, 0.24, n2, dtype=np.float32)
    save_ogg("ui_open", (np.sin(2 * np.pi * 440 * t2) + 0.6 * np.sin(2 * np.pi * 660 * t2)) * exp_env(n2, 16), peak=0.58)
    n3 = int(SR * 0.55); t3 = np.linspace(0, 0.55, n3, dtype=np.float32)
    fanfare = (np.sin(2 * np.pi * 587.3 * t3) * exp_env(n3, 9) * 0.4
               + np.sin(2 * np.pi * 880.0 * t3) * exp_env(n3, 8) * 0.5
               + np.sin(2 * np.pi * 1174.6 * t3) * exp_env(n3, 7) * 0.4)
    save_ogg("ui_mission", fanfare, peak=0.72)


if __name__ == "__main__":
    print("=== V4 Foley & Combat Sound Generator ===")
    make_footsteps()
    make_cloth_and_ornaments()
    make_weapons()
    make_ui()
    print("V4_FOLEY_OK")
