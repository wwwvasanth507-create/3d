# NEXCODE v0.2

**Stateless Universal File-to-Code Encoding, Compression, Scanning & Recovery**

NEXCODE v0.2 fixes two core architectural requirements:
1. **Zero Original File Storage on Render:** Uploaded files are processed strictly inside scoped temporary directories deleted immediately after encoding/decoding (or via FastAPI `BackgroundTask` after streaming finishes). No server-side database, library folder, or file URL substitutes for the encoded payload. Your **My Codes** library lives strictly inside your browser's **IndexedDB**.
2. **Real Content-Aware Compression (`NXC v2`):** Supports **Zstandard (`zstd`)**, **zlib (`DEFLATE`)**, **LZMA/XZ**, and **lossless passthrough (`none`)**. Already-compressed formats (`JPG`, `PNG`, `WEBP`, `MP4`, `MKV`, `MP3`, `ZIP`, `RAR`, `7Z`) are preserved losslessly when recompression does not shrink them.

## Quick Start

### Web App (Local or Render)
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Offline Streaming CLI (Recommended for Multi-GB / 100 GB Files)
```bash
python3 -m nexcode.cli encode input.bin output.nxc --strategy auto
python3 -m nexcode.cli inspect output.nxc
python3 -m nexcode.cli decode output.nxc recovered.bin
```

### Client-Side Web Worker
Select **On-Device Web Worker** on the **Create** page (or drop any unencrypted `none`/`zlib` `.nxc` on the **Scan** page) to encode and decode **100% locally in your browser** — original files never leave your device.

## Run Automated Tests
```bash
python3 -m pytest -v
```

## Deploy on Render (Stateless)
This repository includes [render.yaml](render.yaml) (Python 3.12, `singapore` region, `/api/health` check):
1. Open [render.com](https://render.com) → **New +** → **Blueprint** → connect `wwwvasanth507-create/3d` (`main`).
2. Render deploys NEXCODE statelessly with **zero persistent user-file storage**.
3. Save/export your self-contained `.nxc` container or visual PNG/ZIP to keep copies permanently.

## Documentation
- [Binary Container & Visual Frame Spec (`NXC v1/v2` / `NXVT v1`)](docs/NXC_SPEC_V1.md)
- [Migration Guide: v0.1 → v0.2](docs/MIGRATION_V01_TO_V02.md)
- [Architecture, Security & Capacity Analysis](docs/ARCHITECTURE.md)
