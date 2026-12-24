# TAMIL TTS TEST REPORT — பொன்னியின் பேரரசன் V3

**Date:** 2026-12-24  
**Selected Tamil Engine:** **`ragunath-ravi/Kokoro-82M-Tamil`** (fine-tuned from `hexgrad/Kokoro-82M` on 49.67 h of `ai4bharat/Rasa` Tamil speech)  
**Selected English Engine:** **`hexgrad/Kokoro-82M`** (24 kHz neural multi-speaker voices)  
**License:** **Apache 2.0** (both models — commercial & redistribution permitted, zero API keys, ₹0 cost, 100% local offline synthesis after initial Hugging Face cache download!)

## 1. Candidate Comparison & Licensing Audit

| Engine | Tamil Support | License | Offline / Local | Multi-Speaker | Decision |
|---|---|---|---|---|---|
| **`ragunath-ravi/Kokoro-82M-Tamil`** | **Yes (native 24 kHz, 49.67 h Rasa)** | **Apache 2.0** | **Yes** | 2 averaged (`ta_male`, `ta_female`) + prosody/EQ profiles | **SELECTED (Tamil)** |
| **`hexgrad/Kokoro-82M`** | English | **Apache 2.0** | **Yes** | **50+ distinct neural voices** | **SELECTED (English)** |
| `ai4bharat/indic-parler-tts` | Yes | Apache 2.0 | Yes (~2–3 GB) | Prompt-controlled | **Skipped** (`gated=auto`, requires user HF login token) |
| `facebook/mms-tts-tam` | Yes | **CC-BY-NC 4.0** | Yes | Single speaker | **Rejected** (non-commercial only) |
| `edge-tts` (`ta-IN-ValluvanNeural`) | Yes | **Proprietary MS Edge** | Online only | 2 | **Rejected** (Microsoft consumer endpoint; no redistribution/commercial rights) |
| Windows SAPI TTS | **No** (`David`/`Zira` `en-US` only) | OS bundled | Yes | No Tamil | **Rejected** |

## 2. Environment & Compatibility Fixes

- **Isolated Python venv:** `C:\Users\wwwva\Tools\tts_venv` (Python `3.12.10`, CPU PyTorch `2.16.0+cpu` — only 132 MB download vs 2.5 GB CUDA wheel!).
- **Automatic Windows Tamil G2P:** `espeakng-loader` (`0.2.4`) injects `PHONEMIZER_ESPEAK_LIBRARY` & `ESPEAK_DATA_PATH` with zero administrator installation.
- **Two verified compatibility patches in `tools/generate_all_dialogue_audio.py`:**
  1. `kokoro 0.9.4`'s `LANG_CODES` dictionary omits `'ta'`, so `KPipeline(lang_code="e", ...)` is passed solely as a non-spaCy container while **pure Tamil eSpeak IPA** (`\u026d → l`, `\u0289 → u` per model card) is fed straight into `pipe.generate_from_tokens()`.
  2. PyTorch `2.16.0` removed `@torch.jit.script` required by `spacy_curated_transformers`; a 2-line no-op decorator shim resolves it cleanly so English `hexgrad/Kokoro-82M` runs with zero errors.
- **Audio encoding:** `imageio-ffmpeg` (`ffmpeg-win-x86_64-v9.0.2.exe`) encodes loudness-normalized mono 24 kHz OGG Vorbis (`libvorbis -q:a 5`) and verifies every output file decodes cleanly via `-f null -`.

## 3. Honest Tamil Pronunciation & Speaker Diversity Limitations

- **Single male Tamil base voicepack (`ta_male.pt`):** Distinct Tamil character voices (`Rajaraja`, `Captain Veerapandi`, `Elder Kandan`, `Farmer`, `Narrator`) are achieved via deterministic `asetrate`/`atempo`/EQ formant & pitch shaping in `tools/voice_config.json` (e.g., Rajaraja `-1.8 st`, `0.94×` calm warm bass; Veerapandi `-0.2 st`, `1.03×` crisp treble; Elder `-1.1 st`, `0.87×` gentle warmth; Farmer `+1.3 st`, `1.01×` rustic). English uses genuinely distinct neural speaker embeddings (`bm_george`, `bm_daniel`, `am_eric`, `bm_fable`, `bm_lewis`).
- **eSpeak-NG Tamil G2P:** Rare loanwords or complex sandhi boundaries can sound slightly crisp/measured compared to a live studio actor; replacing any individual `.ogg` file with a human recording requires only dropping the `.ogg` into `godot/audio/voices/ta/`.
