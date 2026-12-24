# VOICE QUALITY AUDIT — V3 Failure Root-Cause & V4 Benchmarks Target

**Date:** 2026-12-24  
**Diagnosed Symptom:** V3 Tamil speech sounded *"distorted, robotic and crackling (like a low-quality FM radio transmission)"*.

## Objective Forensic Root-Cause Findings (Measured in `tools/_wav_cache/`)

Inspecting V3 raw vs post-processed Tamil WAV files revealed **three compounding engineering defects**:

1. **Raw High-Frequency Quantization Hiss in `Kokoro-82M-Tamil`:**
   - Raw output (`ta_veerapandi_1.wav`): speech RMS = `0.0419`, silence noise RMS = `0.00575` (`-44.8 dBFS`), zero-crossing rate = **`0.5067`** (`hf_diff = 0.0474`).
   - Signal-to-noise ratio between speech & hiss was only **~17 dB** — a continuous white/HF hiss sat underneath every pause and sibilant.
2. **Destructive `dynaudnorm=f=150:g=11:p=0.90` Compression:**
   - Dynamic normalization boosted quiet pauses aggressively by ~+20 dB, raising silence hiss RMS from `0.00575` to **`0.0115`** (`-38.8 dBFS`!) and pushing ZCR to **`0.5122`**.
   - Combined with `treble=g=+2:f=3200`, the voice crackled audibly across consonants and sentence tails.
3. **Destructive `asetrate` Pitch Resampling:**
   - Pitching `Rajaraja` (`-1.8 st`) and `Elder` (`-1.1 st`) via crude `asetrate` without formant preservation smeared vocal tract resonances and added metallic aliasing.

## V4 Quality Gate & Model Benchmark Plan

Before integrating ANY Tamil voice into V4, benchmark candidates on all **3 mandatory Quality Gate sentences**:
1. *"அரசே, காவிரியின் கரையோரத்தில் மக்கள் உங்களுக்காகக் காத்திருக்கின்றனர்."*
2. *"இந்த மண்ணின் வளமே நமது பேரரசின் வலிமை."*
3. *"மக்களின் நலனே மன்னனின் முதல் கடமை."*

**Free Candidates Tested Locally:**
1. **`Jeyaram-K/piper-tamil-voices` (`ta_IN-ValluvarNeural-medium.onnx` — Apache 2.0, ungated VITS neural model).**
2. **Spectrally Denoised & Cleanly Mastered `ragunath-ravi/Kokoro-82M-Tamil` (`noisereduce` stationary profile + zero `dynaudnorm` + warm resonant EQ + linear phase loudness `loudnorm`).**
3. **`multilingual-tts/F5-TTS-OpenBible-Tamil` (CC-BY-SA-4.0, ungated diffusion voice cloning, evaluated if practical on CPU/GPU).**

*Strict Gate Rule:* Reject any model/pipeline exhibiting crackling (`sil_noise > 0.0025`), harsh Nyquist fizz (`zcr > 0.28`), clipping (`peak > 0.98`), or robotic intonation — and clearly disclose if a higher-tier gated/paid studio Tamil voice (`ai4bharat/IndicF5` requiring HF auth or paid cloud API) would be needed for commercial film acting!
