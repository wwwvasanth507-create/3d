"""Procedural Zero-Cost Studio SFX, Ambience & Original South-Indian-Inspired Music Generator.

Outputs clean, loudness-normalized OGG Vorbis assets directly into godot/audio/{sfx,ambience,music}/.
Musical compositions are 100% original procedural arrangements inspired by South Indian modal scales
(Mohanam / Mayamalavagowla) — NOT copyrighted recordings and NOT claimed to be authentic surviving Chola music.
"""
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "godot" / "audio"
TMP = ROOT / "tools" / "_sfx_tmp"
SR = 24000
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RNG = np.random.default_rng(20261224)


def save_ogg(name_rel: str, sig: np.ndarray, target_peak: float = 0.85, loop_fade: bool = False) -> None:
    sig = np.asarray(sig, dtype=np.float32)
    if loop_fade and len(sig) > 2000:
        xf = min(4000, len(sig) // 8)
        fade = np.linspace(0.0, 1.0, xf, dtype=np.float32)
        sig[:xf] = sig[:xf] * fade + sig[-xf:] * (1.0 - fade)
        sig = sig[:-xf]
    mx = float(np.max(np.abs(sig))) if len(sig) else 0.0
    if mx > 1e-6:
        sig = sig * (target_peak / mx)
    TMP.mkdir(parents=True, exist_ok=True)
    wav_p = TMP / (Path(name_rel).stem + ".wav")
    ogg_p = AUDIO_DIR / name_rel
    ogg_p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(wav_p), sig, SR)
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_p), "-c:a", "libvorbis", "-q:a", "5", str(ogg_p)], check=True)
    print(f"  [OK] {name_rel} ({len(sig)/SR:.2f}s, {ogg_p.stat().st_size} bytes)")


def bp(sig, lo, hi, order=3):
    sos = butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.98)], btype="bandpass", output="sos")
    return sosfilt(sos, sig)


def lp(sig, fc, order=3):
    sos = butter(order, min(fc / (SR / 2), 0.98), btype="lowpass", output="sos")
    return sosfilt(sos, sig)


def hp(sig, fc, order=3):
    sos = butter(order, fc / (SR / 2), btype="highpass", output="sos")
    return sosfilt(sos, sig)


def env_exp(n, decay):
    return np.exp(-np.linspace(0.0, decay, n, dtype=np.float32))


def make_sfx():
    # Footsteps (dirt / stone / wood)
    for idx in (1, 2):
        n = int(SR * 0.22)
        nz = RNG.standard_normal(n).astype(np.float32)
        t = np.linspace(0, 0.22, n, dtype=np.float32)
        dirt = bp(nz, 180 + idx * 40, 1400) * env_exp(n, 16) * 0.8 + np.sin(2 * np.pi * (82 + idx * 9) * t) * env_exp(n, 22) * 0.55
        save_ogg(f"sfx/step_dirt_{idx}.ogg", dirt, 0.72)
        stone = bp(nz, 900, 4800) * env_exp(n, 28) * 0.7 + np.sin(2 * np.pi * (210 + idx * 25) * t) * env_exp(n, 32) * 0.5
        save_ogg(f"sfx/step_stone_{idx}.ogg", stone, 0.72)
        wood = bp(nz, 280, 1600) * env_exp(n, 20) * 0.55 + np.sin(2 * np.pi * (145 + idx * 18) * t) * env_exp(n, 18) * 0.8
        save_ogg(f"sfx/step_wood_{idx}.ogg", wood, 0.74)

    # Cloth rustle
    n = int(SR * 0.35)
    save_ogg("sfx/cloth_rustle.ogg", bp(RNG.standard_normal(n).astype(np.float32), 1400, 5200) * np.hanning(n), 0.42)

    # Sword draw (metallic scrape sweep)
    n = int(SR * 0.55); t = np.linspace(0, 0.55, n, dtype=np.float32)
    sweep = np.sin(2 * np.pi * (1400 + 2600 * t) * t) * 0.22 + bp(RNG.standard_normal(n).astype(np.float32), 2600, 7500) * 0.5
    save_ogg("sfx/sword_draw.ogg", sweep * np.hanning(n) ** 0.5, 0.78)

    # Sword swing (whoosh)
    n = int(SR * 0.38); nz = RNG.standard_normal(n).astype(np.float32)
    swing = bp(nz, 320, 2600) * np.sin(np.linspace(0, np.pi, n)) ** 1.4
    save_ogg("sfx/sword_swing.ogg", swing, 0.82)

    # Sword wood impact (training post thud + slight steel ring)
    n = int(SR * 0.45); t = np.linspace(0, 0.45, n, dtype=np.float32)
    imp = (np.sin(2 * np.pi * 125 * t) * env_exp(n, 14) * 0.9
           + bp(RNG.standard_normal(n).astype(np.float32), 500, 2800) * env_exp(n, 18) * 0.65
           + np.sin(2 * np.pi * 1120 * t) * env_exp(n, 10) * 0.16)
    save_ogg("sfx/sword_impact_wood.ogg", imp, 0.90)

    # Shield block (bronze clang)
    n = int(SR * 0.70); t = np.linspace(0, 0.70, n, dtype=np.float32)
    clang = (np.sin(2 * np.pi * 440 * t) * 0.45 + np.sin(2 * np.pi * 723 * t) * 0.38 + np.sin(2 * np.pi * 1290 * t) * 0.26) * env_exp(n, 7.5)
    clang += bp(RNG.standard_normal(n).astype(np.float32), 1800, 6000) * env_exp(n, 24) * 0.4
    save_ogg("sfx/shield_block.ogg", clang, 0.88)

    # Hit react grunt-free body thud
    n = int(SR * 0.30); t = np.linspace(0, 0.30, n, dtype=np.float32)
    save_ogg("sfx/hit_react.ogg", (np.sin(2 * np.pi * 92 * t) * env_exp(n, 15) + lp(RNG.standard_normal(n).astype(np.float32), 900) * env_exp(n, 20) * 0.4), 0.82)

    # UI sounds (warm bronze-bell accents)
    def bell_note(freq, dur, dec=7.0):
        nn = int(SR * dur); tt = np.linspace(0, dur, nn, dtype=np.float32)
        return (np.sin(2 * np.pi * freq * tt) + 0.32 * np.sin(2 * np.pi * freq * 2.004 * tt) + 0.14 * np.sin(2 * np.pi * freq * 3.0 * tt)) * env_exp(nn, dec)

    save_ogg("sfx/ui_click.ogg", bell_note(660, 0.14, 18.0), 0.48)
    save_ogg("sfx/ui_open.ogg", np.concatenate([bell_note(440, 0.12, 12.0), bell_note(554.37, 0.22, 10.0)]), 0.55)
    save_ogg("sfx/ui_close.ogg", np.concatenate([bell_note(554.37, 0.12, 12.0), bell_note(392.0, 0.22, 10.0)]), 0.52)
    save_ogg("sfx/interact_chime.ogg", bell_note(587.33, 0.45, 7.5), 0.60)
    save_ogg("sfx/ui_save.ogg", np.concatenate([bell_note(523.25, 0.14, 10.0), bell_note(659.25, 0.14, 10.0), bell_note(783.99, 0.42, 6.5)]), 0.65)
    save_ogg("sfx/ui_error.ogg", bell_note(220, 0.32, 9.0) + 0.4 * bell_note(233, 0.32, 9.0), 0.55)
    save_ogg("sfx/mission_update.ogg", np.concatenate([bell_note(392, 0.18, 8), bell_note(493.88, 0.18, 8), bell_note(587.33, 0.65, 5.2)]), 0.72)
    save_ogg("sfx/mission_complete_sfx.ogg", np.concatenate([bell_note(392, 0.20, 7), bell_note(493.88, 0.20, 7), bell_note(587.33, 0.22, 6), bell_note(783.99, 1.1, 3.8)]), 0.80)


def make_ambience():
    dur = 12.0; n = int(SR * dur); t = np.linspace(0, dur, n, dtype=np.float32)

    # Village daytime (gentle filtered breeze + warm birdsong chirps)
    wind = lp(RNG.standard_normal(n).astype(np.float32), 520) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.16 * t))
    birds = np.zeros(n, dtype=np.float32)
    for start_s in (1.2, 3.6, 5.9, 8.1, 10.2):
        i0 = int(start_s * SR); bl = int(0.18 * SR)
        if i0 + bl < n:
            bt = np.linspace(0, 0.18, bl, dtype=np.float32)
            f0 = 2400.0 + RNG.uniform(-350, 700)
            chirp = np.sin(2 * np.pi * (f0 + 680 * np.sin(2 * np.pi * 16 * bt)) * bt) * np.hanning(bl)
            birds[i0:i0 + bl] += chirp * 0.22
    save_ogg("ambience/village_day.ogg", wind * 0.45 + birds, 0.62, loop_fade=True)

    # Kaveri flowing river (band-shaped water bed + gentle lapping mod)
    riv_a = bp(RNG.standard_normal(n).astype(np.float32), 240, 2400) * (0.72 + 0.28 * np.sin(2 * np.pi * 0.35 * t))
    riv_b = lp(RNG.standard_normal(n).astype(np.float32), 380) * 0.65
    save_ogg("ambience/kaveri_river.ogg", riv_a * 0.6 + riv_b * 0.5, 0.72, loop_fade=True)

    # Temple sacred ambience (distant resonant bronze bell + low air hush)
    bell = np.zeros(n, dtype=np.float32)
    for s in (0.6, 6.2):
        i0 = int(s * SR); bl = int(4.2 * SR)
        if i0 + bl < n:
            bt = np.linspace(0, 4.2, bl, dtype=np.float32)
            b = (np.sin(2 * np.pi * 196 * bt) + 0.4 * np.sin(2 * np.pi * 394 * bt) + 0.18 * np.sin(2 * np.pi * 590 * bt)) * env_exp(bl, 3.8)
            bell[i0:i0 + bl] += b * 0.55
    air = lp(RNG.standard_normal(n).astype(np.float32), 340) * 0.18
    save_ogg("ambience/temple_sacred.ogg", bell + air, 0.65, loop_fade=True)

    # Night crickets & cool breeze
    night = lp(RNG.standard_normal(n).astype(np.float32), 380) * 0.30
    crick_gate = (np.sin(2 * np.pi * 14.0 * t) > 0.2).astype(np.float32) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.8 * t))
    crick = np.sin(2 * np.pi * 4120 * t) * crick_gate * 0.08
    save_ogg("ambience/night_ambience.ogg", night + crick, 0.58, loop_fade=True)

    # Wooden bullock cart wheel creak
    cn = int(SR * 4.0); ct = np.linspace(0, 4.0, cn, dtype=np.float32)
    creak = bp(RNG.standard_normal(cn).astype(np.float32), 180, 950) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 1.1 * ct)))
    squeak = np.sin(2 * np.pi * (420 + 60 * np.sin(2 * np.pi * 0.8 * ct)) * ct) * (np.abs(np.sin(2 * np.pi * 0.55 * ct)) ** 6) * 0.22
    save_ogg("ambience/cart_creak.ogg", creak * 0.55 + squeak, 0.55, loop_fade=True)

    # Soft distant market murmur (bandpass speech-formant modulated crowd wash)
    mn = int(SR * 8.0); mt = np.linspace(0, 8.0, mn, dtype=np.float32)
    murm = bp(RNG.standard_normal(mn).astype(np.float32), 320, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.7 * mt) * np.cos(2 * np.pi * 0.6 * mt))
    save_ogg("ambience/market_murmur.ogg", murm, 0.45, loop_fade=True)


def pluck_veena(freq: float, dur: float) -> np.ndarray:
    nn = int(SR * dur); t = np.linspace(0, dur, nn, dtype=np.float32)
    # Warm plucked string harmonics with subtle gamaka vibrato
    vib = 1.0 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(t * 2.0, 1.0)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    sig = (np.sin(ph) * 0.65 + np.sin(2 * ph) * 0.34 + np.sin(3 * ph) * 0.16 + np.sin(4 * ph) * 0.08) * env_exp(nn, 3.2)
    att = min(240, nn // 6)
    sig[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)
    return sig


def tanpura_drone(root_hz: float, dur: float) -> np.ndarray:
    nn = int(SR * dur); t = np.linspace(0, dur, nn, dtype=np.float32)
    drone = np.zeros(nn, dtype=np.float32)
    notes = [root_hz * 1.5, root_hz, root_hz, root_hz * 0.5]
    step = int(SR * 1.6)
    idx = 0; k = 0
    while idx < nn:
        seg = pluck_veena(notes[k % 4], min(4.2, (nn - idx) / SR))
        end = min(nn, idx + len(seg))
        drone[idx:end] += seg[:end - idx] * 0.28
        idx += step; k += 1
    return drone


def mridangam_pulse(bpm: float, dur: float, energy: float = 0.5) -> np.ndarray:
    nn = int(SR * dur); out = np.zeros(nn, dtype=np.float32)
    beat = int(SR * 60.0 / bpm)
    k = 0; idx = 0
    while idx < nn:
        if k % 4 in (0, 2):
            bl = min(int(SR * 0.28), nn - idx)
            bt = np.linspace(0, bl / SR, bl, dtype=np.float32)
            drum = np.sin(2 * np.pi * (98 - 22 * bt * 3.0) * bt) * env_exp(bl, 10.0) * (1.0 if k % 4 == 0 else 0.72)
            out[idx:idx + bl] += drum * energy
        elif k % 4 == 3:
            bl = min(int(SR * 0.14), nn - idx)
            bt = np.linspace(0, bl / SR, bl, dtype=np.float32)
            chapu = np.sin(2 * np.pi * 245 * bt) * env_exp(bl, 18.0) * 0.45
            out[idx:idx + bl] += chapu * energy
        idx += beat; k += 1
    return out


def compose_modal(name_rel: str, root_hz: float, ratios: list, seq: list, bpm: float, dur: float, drum_energy: float) -> None:
    n = int(SR * dur)
    mix = tanpura_drone(root_hz, dur)
    if drum_energy > 0.01:
        mix += mridangam_pulse(bpm, dur, drum_energy)
    beat_s = 60.0 / bpm
    for i, (r_idx, b_len) in enumerate(seq):
        if r_idx < 0:
            continue
        start_s = (sum(x[1] for x in seq[:i])) * beat_s
        if start_s >= dur:
            break
        f = root_hz * ratios[r_idx % len(ratios)]
        note = pluck_veena(f, min(b_len * beat_s * 1.45, dur - start_s))
        i0 = int(start_s * SR)
        i1 = min(n, i0 + len(note))
        mix[i0:i1] += note[:i1 - i0] * 0.62
    save_ogg(name_rel, mix, 0.78, loop_fade=True)


def make_music():
    # Mohanam pentatonic (S R2 G3 P D2 S'): luminous, regal, serene!
    mohanam = [1.0, 9/8, 5/4, 3/2, 5/3, 2.0]
    # Mayamalavagowla-flavored modal (S R1 G3 M1 P D1 N3 S'): ancient temple/epic mood!
    mmg = [1.0, 16/15, 5/4, 4/3, 3/2, 8/5, 15/8, 2.0]

    compose_modal("music/main_menu.ogg", 146.83, mohanam,
                  [(0,2),(2,2),(3,2),(4,2),(5,3),(4,1),(3,2),(2,2),(1,2),(0,4),(2,2),(3,2),(4,2),(3,2),(2,2),(1,2),(0,4)],
                  72, 26.0, 0.22)
    compose_modal("music/village_exploration.ogg", 164.81, mohanam,
                  [(0,2),(1,1),(2,2),(3,2),(2,1),(1,2),(0,2),(3,2),(4,2),(3,1),(2,2),(1,1),(0,4),(2,1),(3,1),(4,2),(5,2),(4,1),(3,2),(2,1),(0,4)],
                  82, 24.0, 0.28)
    compose_modal("music/kaveri_peace.ogg", 130.81, mohanam,
                  [(0,3),(2,3),(3,4),(4,2),(3,4),(2,3),(1,3),(0,6),(3,3),(4,3),(5,4),(3,4),(2,2),(0,6)],
                  64, 28.0, 0.0)
    compose_modal("music/temple_env.ogg", 138.59, mmg,
                  [(0,4),(1,2),(2,4),(3,3),(4,5),(5,3),(4,3),(2,4),(1,2),(0,6)],
                  58, 28.0, 0.14)
    compose_modal("music/training_combat.ogg", 146.83, mmg,
                  [(0,1),(2,1),(4,1),(5,1),(4,1),(2,1),(1,1),(0,1),(0,1),(3,1),(4,1),(6,1),(7,1),(6,1),(4,1),(2,1)] * 2,
                  118, 18.0, 0.62)
    compose_modal("music/story_emotional.ogg", 130.81, mmg,
                  [(0,3),(2,3),(4,4),(5,2),(4,3),(2,3),(1,2),(0,4),(2,2),(3,3),(4,4),(3,2),(2,2),(1,2),(0,5)],
                  62, 26.0, 0.10)
    compose_modal("music/mission_complete.ogg", 196.0, mohanam,
                  [(0,1),(1,1),(2,1),(3,2),(4,2),(5,4),(4,1),(5,5)],
                  96, 12.0, 0.38)
    compose_modal("music/night_music.ogg", 123.47, mohanam,
                  [(0,4),(3,4),(2,4),(1,4),(0,6),(4,4),(3,4),(2,4),(0,6)],
                  52, 26.0, 0.0)


if __name__ == "__main__":
    print("=== Generating SFX ===")
    make_sfx()
    print("=== Generating Ambience ===")
    make_ambience()
    print("=== Generating Original Modal Music ===")
    make_music()
    print("ALL_SFX_MUSIC_OK")
