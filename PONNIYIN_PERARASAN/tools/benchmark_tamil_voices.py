"""Benchmark ungated open-source Tamil TTS engines on the 3 Phase-4 Quality Gate lines.

Evaluates:
  1. Jeyaram-K/piper-tamil-voices (ta_IN-ValluvarNeural-medium, Apache 2.0)
  2. Clean denoised Kokoro-82M-Tamil (noisereduce + zero dynaudnorm + warm baritone EQ, Apache 2.0)
Metrics measured per generated WAV:
  - Total speech duration (s)
  - Speech RMS vs quiet pause noise floor (SNR dB)
  - High-frequency buzz ratio (> 5.5 kHz spectral energy fraction)
  - Zero-crossing rate (detects crackling/FM fizz)
  - Clipping %
Saves comparison WAVs into documentation/voice_benchmarks/ for transparent audit.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import noisereduce as nr
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import hf_hub_download

if not hasattr(torch.jit, "script"):
    torch.jit.script = lambda fn=None, *a, **kw: fn if callable(fn) else (lambda f: f)

try:
    import espeakng_loader
    os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeakng_loader.get_library_path()
    os.environ["ESPEAK_DATA_PATH"] = espeakng_loader.get_data_path()
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    if hasattr(EspeakWrapper, "set_data_path"):
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
except Exception:
    pass

from kokoro import KModel, KPipeline
from phonemizer.backend import EspeakBackend
from piper import PiperVoice

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "documentation" / "voice_benchmarks"
OUT_DIR.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

GATE_LINES = [
    ("qg1", "அரசே, காவிரியின் கரையோரத்தில் மக்கள் உங்களுக்காகக் காத்திருக்கின்றனர்."),
    ("qg2", "இந்த மண்ணின் வளமே நமது பேரரசின் வலிமை."),
    ("qg3", "மக்களின் நலனே மன்னனின் முதல் கடமை."),
]


def measure(wav_path: Path) -> dict:
    d, sr = sf.read(str(wav_path), dtype="float32")
    if d.ndim > 1:
        d = d.mean(axis=1)
    dur = len(d) / float(sr)
    rms = float(np.sqrt(np.mean(d * d))) if len(d) else 0.0
    peak = float(np.max(np.abs(d))) if len(d) else 0.0
    quiet = d[np.abs(d) < max(0.015, peak * 0.03)]
    noise_rms = float(np.sqrt(np.mean(quiet * quiet))) if len(quiet) > 64 else 1e-5
    snr_db = float(20.0 * np.log10(max(rms, 1e-6) / max(noise_rms, 1e-6)))
    zcr = float(np.mean(np.abs(np.diff(np.sign(d)))) * 0.5) if len(d) > 2 else 0.0
    freqs = np.fft.rfftfreq(len(d), 1.0 / sr)
    mag2 = np.abs(np.fft.rfft(d)) ** 2
    hf_ratio = float(np.sum(mag2[freqs > 5500.0]) / max(np.sum(mag2), 1e-9))
    clip_pct = float(np.mean(np.abs(d) >= 0.995) * 100.0)
    return {
        "dur": round(dur, 2),
        "rms": round(rms, 4),
        "noise_rms": round(noise_rms, 5),
        "snr_db": round(snr_db, 1),
        "zcr": round(zcr, 4),
        "hf_gt5k5": round(hf_ratio, 4),
        "peak": round(peak, 4),
        "clip_pct": round(clip_pct, 3),
    }


def polish_studio_wav(raw_wav: Path, clean_wav: Path, pitch_factor: float = 0.93) -> None:
    d, sr = sf.read(str(raw_wav), dtype="float32")
    if d.ndim > 1:
        d = d.mean(axis=1)
    # 1. Stationary spectral noise reduction (removes model HF fizz cleanly without harming formants)
    d_dn = nr.reduce_noise(y=d, sr=sr, prop_decrease=0.88, stationary=True)
    tmp_dn = clean_wav.with_name(clean_wav.stem + "_dn.wav")
    sf.write(str(tmp_dn), d_dn.astype(np.float32), sr)
    # 2. Gentle warm baritone EQ + de-harsh lowpass + EBU R128 loudness normalization (ZERO dynaudnorm pumping!)
    af = f"highpass=f=70,lowpass=f=7200,bass=g=3.5:f=150,treble=g=-2.5:f=4200,loudnorm=I=-16:TP=-1.5:LRA=9"
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_dn), "-ac", "1", "-ar", "44100", "-af", af, str(clean_wav)], check=True)
    tmp_dn.unlink(missing_ok=True)


def run_piper_bench():
    repo = "Jeyaram-K/piper-tamil-voices"
    onnx_p = hf_hub_download(repo_id=repo, filename="ta_IN-ValluvarNeural-medium/ta_IN-ValluvarNeural-medium.onnx")
    json_p = hf_hub_download(repo_id=repo, filename="ta_IN-ValluvarNeural-medium/ta_IN-ValluvarNeural-medium.onnx.json")
    voice = PiperVoice.load(onnx_p, config_path=json_p)
    rows = []
    for gid, txt in GATE_LINES:
        raw_p = OUT_DIR / f"piper_valluvar_{gid}_raw.wav"
        clean_p = OUT_DIR / f"piper_valluvar_{gid}_clean.wav"
        chunks = [c.audio_int16_bytes for c in voice.synthesize(txt)]
        pcm = np.frombuffer(b"".join(chunks), dtype=np.int16).astype(np.float32) / 32768.0
        sf.write(str(raw_p), pcm, voice.config.sample_rate)
        polish_studio_wav(raw_p, clean_p)
        m_raw = measure(raw_p)
        m_cln = measure(clean_p)
        print(f"PIPER {gid} RAW:   {m_raw}")
        print(f"PIPER {gid} CLEAN: {m_cln}")
        rows.append({"engine": "piper_valluvar", "id": gid, "raw": m_raw, "clean": m_cln})
    return rows


def run_kokoro_clean_bench():
    repo = "ragunath-ravi/Kokoro-82M-Tamil"
    cp = hf_hub_download(repo_id=repo, filename="config.json")
    wp = hf_hub_download(repo_id=repo, filename="kokoro_tamil_kmodel.pth")
    vp = hf_hub_download(repo_id=repo, filename="voices/ta_male.pt")
    km = KModel(repo_id=repo, config=cp, model=wp).to("cpu").eval()
    pipe = KPipeline(lang_code="e", model=km, repo_id=repo)
    be = EspeakBackend(language="ta", preserve_punctuation=True, with_stress=True)
    voice = torch.load(vp, map_location="cpu", weights_only=True)
    rows = []
    for gid, txt in GATE_LINES:
        ipa = re.sub(r"\s+", " ", be.phonemize([txt], strip=True)[0].replace("\u026d", "l").replace("\u0289", "u").replace("\n", " ")).strip()
        chunks = [a if isinstance(a, torch.Tensor) else torch.tensor(a) for _, _, a in pipe.generate_from_tokens(tokens=ipa, voice=voice, speed=0.95) if a is not None]
        wav = torch.cat(chunks, dim=0).detach().cpu().numpy().astype(np.float32)
        raw_p = OUT_DIR / f"kokoro_ta_{gid}_raw.wav"
        clean_p = OUT_DIR / f"kokoro_ta_{gid}_clean.wav"
        sf.write(str(raw_p), wav, 24000)
        polish_studio_wav(raw_p, clean_p)
        m_raw = measure(raw_p)
        m_cln = measure(clean_p)
        print(f"KOKORO {gid} RAW:   {m_raw}")
        print(f"KOKORO {gid} CLEAN: {m_cln}")
        rows.append({"engine": "kokoro_tamil_denoised", "id": gid, "raw": m_raw, "clean": m_cln})
    return rows


if __name__ == "__main__":
    res = {"piper_valluvar": run_piper_bench(), "kokoro_tamil_denoised": run_kokoro_clean_bench()}
    (OUT_DIR / "benchmark_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("BENCHMARK_COMPLETE")
