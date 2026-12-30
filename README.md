# NEXCODE v0.1

**Universal File-to-Code Encoding, Scanning & Recovery Technology**

NEXCODE converts any digital file — byte for byte — into a self-contained, versioned, SHA-256-verified `.nxc` binary container and scannable 2D visual matrix code (Mode A single code or Mode B multi-tile indexed set). Decoding, verification, preview, and download work 100% offline.

## Quick Start

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` in your browser.

## Run Automated Tests

```bash
python3 -m pytest -v
```

Latest run: **52 passed, 0 failed**.

## Features

- **Any File Format:** PDF, JPG/JPEG/PNG/WEBP, MP4/MKV/AVI/MOV, MP3/WAV/FLAC, ZIP/RAR/7Z, DOC/DOCX/XLSX/PPTX, TXT/CSV/JSON, EXE, and arbitrary extensionless binary files.
- **Mode A (Single Visual Code):** Fits self-contained `.nxc` payloads inside one scannable monochrome 2D matrix PNG.
- **Mode B (Segmented Visual / Large Files):** Splits larger containers into indexed visual tiles sharing one logical `code_id` (plus contact sheet & ZIP bundle), and streams arbitrarily large files as `.nxc` containers with bounded memory.
- **Error Detection & Recovery:** IEEE CRC-32 + SHA-256 end-to-end verification + interleaved GF(2⁸) Reed-Solomon error correction (pure Python).
- **Optional Security Layers:** Adaptive zlib compression and AES-256-GCM authenticated encryption with `scrypt` KDF.
- **Scanner:** Live WebRTC camera capture (Mode A & multi-segment Mode B), multi-image upload (order-independent reassembly), and `.nxc` container import with OpenCV perspective rectification.
- **Web Interface:** Home, Create NEXCODE, Scan NEXCODE, My Codes, and Settings (with Local Offline Mode, optional Cloud Mode adapter, Light/Dark theme, and capacity calculator).

## Documentation

- [Binary Container & Visual Frame Spec (`NXC v1` / `NXVT v1`)](docs/NXC_SPEC_V1.md)
- [Architecture, Security & Honest Capacity Analysis](docs/ARCHITECTURE.md)

## Deploy on Render

This repository includes [render.yaml](render.yaml) (Python 3.12, `singapore` region, `/api/health` check):

1. Open [render.com](https://render.com) → **New +** → **Blueprint** (or **Web Service**).
2. Connect `wwwvasanth507-create/3d` (`main` branch).
3. Render automatically reads `render.yaml` (Build: `pip install -r requirements.txt`, Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
4. Note: Render's **Free tier** uses ephemeral storage (`/tmp/nexcode_data`). Saved codes under **My Codes** reset when the service sleeps/redeploys — always export/download your self-contained `.nxc` container or visual PNG/ZIP to keep copies permanently.

