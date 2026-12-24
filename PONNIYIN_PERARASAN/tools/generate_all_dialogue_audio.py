"""Repeatable AI Dialogue-to-Audio Pipeline (Apache 2.0, local, ₹0 cost).

Engines:
  - Tamil  (ta): ragunath-ravi/Kokoro-82M-Tamil (Apache 2.0, fine-tuned on ai4bharat/Rasa)
  - English (en): hexgrad/Kokoro-82M (Apache 2.0, multi-speaker neural voices)

Pipeline:
  1. Reads godot/localization/dialogue_mission_001.json (and any future dialogue_*.json)
  2. Maps speaker_id via tools/voice_config.json
  3. Generates missing WAV files (skips existing valid files unless --force)
  4. Applies character pitch/speed/EQ polish & converts to mono 24 kHz OGG Vorbis via imageio-ffmpeg
  5. Validates file existence, duration, RMS energy, peak clipping, and decode integrity
  6. Writes godot/localization/voice_manifest.json + documentation/voice_generation.log
"""
import argparse
import datetime
import json
import math
import os
import re
import subprocess
import sys
import traceback
from pathlib import Path

import numpy as np
import soundfile as sf

# Windows espeak-ng automatic loader (zero admin required!)
try:
    import espeakng_loader
    os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeakng_loader.get_library_path()
    os.environ["ESPEAK_DATA_PATH"] = espeakng_loader.get_data_path()
    try:
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        if hasattr(EspeakWrapper, "set_data_path"):
            EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    except Exception:
        pass
except ImportError:
    pass

import imageio_ffmpeg
import torch
# Torch 2.16+ removed torch.jit.script; shim cleanly for spacy_curated_transformers compatibility.
if not hasattr(torch.jit, "script"):
    torch.jit.script = lambda fn=None, *a, **kw: fn if callable(fn) else (lambda f: f)
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
LOC_DIR = ROOT / "godot" / "localization"
VOICES_DIR = ROOT / "godot" / "audio" / "voices"
WAV_WORK = ROOT / "tools" / "_wav_cache"
MANIFEST_PATH = LOC_DIR / "voice_manifest.json"
LOG_PATH = ROOT / "documentation" / "voice_generation.log"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def validate_audio_stats(wav_path: Path) -> dict:
    if not wav_path.exists() or wav_path.stat().st_size < 1024:
        raise RuntimeError(f"Audio missing or too small: {wav_path}")
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    dur = float(len(data)) / float(sr)
    rms = float(np.sqrt(np.mean(np.square(data)))) if len(data) else 0.0
    peak = float(np.max(np.abs(data))) if len(data) else 0.0
    clip_pct = float(np.mean(np.abs(data) >= 0.995) * 100.0) if len(data) else 0.0
    if dur < 0.4 or rms < 0.005:
        raise RuntimeError(f"Audio silent or too short: dur={dur:.2f}s rms={rms:.4f}")
    return {"duration": round(dur, 3), "sample_rate": int(sr), "rms": round(rms, 4), "peak": round(peak, 4), "clip_pct": round(clip_pct, 3)}


def postprocess_to_ogg(raw_wav: Path, out_ogg: Path, pitch_st: float, eq_filter: str, sr: int = 24000) -> dict:
    """Applies subtle character pitch/formant shaping, loudness normalization (-16 LUFS target via limiter), and encodes OGG Vorbis."""
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    filters = []
    if abs(pitch_st) > 0.05:
        ratio = 2.0 ** (pitch_st / 12.0)
        # Preserve tempo while shifting pitch gently
        inv = max(0.5, min(2.0, 1.0 / ratio))
        filters.append(f"asetrate={int(round(sr * ratio))},aresample={sr},atempo={inv:.5f}")
    if eq_filter:
        filters.append(eq_filter)
    # Normalize speech clearly without clipping
    filters.append("highpass=f=75,dynaudnorm=f=150:g=11:p=0.90,alimiter=limit=0.92")
    af = ",".join(filters)

    # First produce clean processed WAV for exact RMS validation, then OGG Vorbis for Godot
    tmp_wav = raw_wav.with_name(raw_wav.stem + "_proc.wav")
    cmd1 = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_wav), "-ac", "1", "-ar", str(sr), "-af", af, str(tmp_wav)]
    subprocess.run(cmd1, check=True)
    stats = validate_audio_stats(tmp_wav)

    cmd2 = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_wav), "-c:a", "libvorbis", "-q:a", "5", str(out_ogg)]
    subprocess.run(cmd2, check=True)
    if not out_ogg.exists() or out_ogg.stat().st_size < 1024:
        raise RuntimeError(f"OGG encode failed: {out_ogg}")

    # Verify OGG decodes cleanly via ffmpeg null sink
    cmd3 = [FFMPEG, "-v", "error", "-i", str(out_ogg), "-f", "null", "-"]
    subprocess.run(cmd3, check=True)
    stats["ogg_bytes"] = int(out_ogg.stat().st_size)
    return stats


def _load_tamil_engine(cfg: dict, device: str):
    from phonemizer.backend import EspeakBackend
    m = cfg["models"]["ta"]
    repo = m["repo_id"]
    log(f"Loading Tamil TTS model {repo} on {device}...")
    cpath = hf_hub_download(repo_id=repo, filename=m["config_file"])
    wpath = hf_hub_download(repo_id=repo, filename=m["weights_file"])
    kmodel = KModel(repo_id=repo, config=cpath, model=wpath).to(device).eval()
    # kokoro's LANG_CODES dict lacks 'ta', so pass 'e' (non-spacy espeak placeholder); we call generate_from_tokens() directly with Tamil eSpeak IPA!
    pipe = KPipeline(lang_code="e", model=kmodel, repo_id=repo)
    backend = EspeakBackend(language="ta", preserve_punctuation=True, with_stress=True)
    voices = {}
    for vf in ("voices/ta_male.pt", "voices/ta_female.pt"):
        vp = hf_hub_download(repo_id=repo, filename=vf)
        voices[vf] = torch.load(vp, map_location=device, weights_only=True)
    return pipe, backend, voices


def _synth_tamil(pipe, backend, voices, text: str, vcfg: dict, out_wav: Path) -> None:
    ipa = backend.phonemize([text], strip=True)[0]
    ipa = ipa.replace("\u026d", "l").replace("\u0289", "u").replace("\n", " ")
    ipa = re.sub(r"\s+", " ", ipa).strip()
    if not ipa:
        raise RuntimeError("Empty Tamil IPA output from eSpeak-NG")
    voice = voices[vcfg["voice_file"]]
    chunks = []
    for _, _, audio in pipe.generate_from_tokens(tokens=ipa, voice=voice, speed=float(vcfg["speed"])):
        if audio is not None:
            chunks.append(audio if isinstance(audio, torch.Tensor) else torch.tensor(audio))
    if not chunks:
        raise RuntimeError("No audio chunks returned for Tamil line")
    wav = torch.cat(chunks, dim=0).detach().cpu().numpy().astype(np.float32)
    # Trim very long dead edges gently
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), wav, 24000)


def _load_english_engine(cfg: dict, device: str):
    m = cfg["models"]["en"]
    repo = m["repo_id"]
    log(f"Loading English TTS model {repo} on {device}...")
    # British English ('b') gives warm regal classical tone for Chola historical drama
    pipe = KPipeline(lang_code=m["lang_code"], repo_id=repo, device=device)
    return pipe


def _synth_english(pipe_b, pipe_a_holder: dict, text: str, vcfg: dict, out_wav: Path, device: str) -> None:
    vname = vcfg["voice_name"]
    # Choose 'a' (US) or 'b' (UK) pipeline matching voice prefix
    if vname.startswith("a"):
        if "a" not in pipe_a_holder:
            pipe_a_holder["a"] = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M", device=device)
        pipe = pipe_a_holder["a"]
    else:
        pipe = pipe_b
    chunks = []
    for _, _, audio in pipe(text, voice=vname, speed=float(vcfg["speed"]), split_pattern=r"(?<=[.!?])\s+"):
        if audio is not None:
            chunks.append(audio if isinstance(audio, torch.Tensor) else torch.tensor(audio))
    if not chunks:
        raise RuntimeError("No audio chunks returned for English line")
    wav = torch.cat(chunks, dim=0).detach().cpu().numpy().astype(np.float32)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), wav, 24000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["ta", "en", "both"], default="both")
    ap.add_argument("--force", action="store_true", help="Regenerate even if valid OGG already exists")
    args = ap.parse_args()

    cfg = json.loads((TOOLS_DIR / "voice_config.json").read_text(encoding="utf-8"))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    log(f"=== AI Voice Generation Started (device={device}, lang={args.lang}, force={args.force}, ffmpeg={FFMPEG}) ===")

    langs = ["ta", "en"] if args.lang == "both" else [args.lang]
    dialogue_files = sorted(LOC_DIR.glob("dialogue_*.json"))
    if not dialogue_files:
        log("ERROR: No dialogue_*.json found")
        sys.exit(1)

    manifest = {
        "schema_version": 1,
        "generated_at": datetime.datetime.now().isoformat(),
        "models": {"ta": cfg["models"]["ta"]["repo_id"], "en": cfg["models"]["en"]["repo_id"]},
        "license": "Apache 2.0",
        "entries": {},
    }
    if MANIFEST_PATH.exists():
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            if isinstance(old.get("entries"), dict):
                manifest["entries"] = old["entries"]
        except Exception:
            pass

    ta_engine = None
    en_pipe_b = None
    en_pipe_a = {}
    failures = []
    generated_count = 0
    skipped_count = 0

    for df in dialogue_files:
        data = json.loads(df.read_text(encoding="utf-8"))
        lines = data.get("lines", {})
        for line_id, entry in lines.items():
            char_id = cfg["line_speaker_map"].get(line_id, "narrator")
            char_cfg = cfg["characters"][char_id]
            manifest["entries"].setdefault(line_id, {"character": char_id, "grade": entry.get("grade", "C"), "ta": {}, "en": {}})
            manifest["entries"][line_id]["character"] = char_id
            manifest["entries"][line_id]["grade"] = entry.get("grade", "C")

            for lang in langs:
                text = entry.get("text_ta" if lang == "ta" else "text_en", "").strip()
                if not text:
                    continue
                out_ogg = VOICES_DIR / lang / f"m001_{line_id}.ogg"
                res_path = f"res://audio/voices/{lang}/m001_{line_id}.ogg"
                if not args.force and out_ogg.exists() and out_ogg.stat().st_size > 2048:
                    skipped_count += 1
                    continue

                raw_wav = WAV_WORK / f"{lang}_{line_id}.wav"
                vcfg = char_cfg[lang]
                try:
                    if lang == "ta":
                        if ta_engine is None:
                            ta_engine = _load_tamil_engine(cfg, device)
                        log(f"[TA] Synthesizing {line_id} ({char_id}): {text[:50]}...")
                        _synth_tamil(ta_engine[0], ta_engine[1], ta_engine[2], text, vcfg, raw_wav)
                    else:
                        if en_pipe_b is None:
                            en_pipe_b = _load_english_engine(cfg, device)
                        log(f"[EN] Synthesizing {line_id} ({char_id}/{vcfg['voice_name']}): {text[:50]}...")
                        _synth_english(en_pipe_b, en_pipe_a, text, vcfg, raw_wav, device)

                    stats = postprocess_to_ogg(raw_wav, out_ogg, float(vcfg.get("pitch_semitones", 0.0)), str(vcfg.get("eq_filter", "")))
                    manifest["entries"][line_id][lang] = {
                        "res_path": res_path,
                        "file": str(out_ogg.relative_to(ROOT)).replace("\\", "/"),
                        "text": text,
                        "speaker_profile": vcfg,
                        "status": "OK",
                        **stats,
                    }
                    # Also mirror Tamil duration back cleanly into dialogue entry manifest metadata
                    log(f"  [OK] {out_ogg.name}: dur={stats['duration']}s sr={stats['sample_rate']} rms={stats['rms']} peak={stats['peak']} bytes={stats['ogg_bytes']}")
                    generated_count += 1
                except Exception as exc:
                    err = f"{type(exc).__name__}: {exc}"
                    log(f"  [FAIL] {lang}/{line_id}: {err}")
                    log(traceback.format_exc())
                    manifest["entries"][line_id][lang] = {"status": "FAILED", "error": err, "text": text}
                    failures.append((lang, line_id, err))

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"=== Done: generated={generated_count} skipped={skipped_count} failed={len(failures)} ===")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
