# NEXCODE v0.2

**100% Client-Side Universal File-to-Code Encoding, Visual Scanning & Recovery**

NEXCODE v0.2 runs **entirely inside your browser** with **zero file uploads, zero backend APIs, zero third-party CDNs, and zero Node.js/npm runtime in production**. Render hosts static assets (`app/static/`) only.

- **Live Static Site:** `https://nexcode-xu2s.onrender.com`
- **Format Compatibility:** Encodes `NXC v2`; decodes both legacy `NXC v1` and `NXC v2` byte-for-byte across Browser JS and Python CLI.

## What Runs 100% Locally in the Browser (`app/static/js/core/`)

- **Container Format (`format.js`):** Fixed 64-byte header, canonical metadata JSON, chunk framing, 64-byte EOF footer (`v1` & `v2`).
- **Streaming Encoder/Decoder (`encoder.js`, `decoder.js`, `worker.js`):** Dedicated ES-module Web Worker using `Blob.slice()`, OPFS temp files (auto-cleaned), transferable `ArrayBuffer`s, cooperative cancellation (`AbortController`), and File System Access API (`showSaveFilePicker`) where supported.
- **Compression (`compression.js`):** Content-aware magic-byte detection + native `CompressionStream("deflate")` / `DecompressionStream("deflate")` (RFC 1950 `zlib`, byte-compatible with Python). Already-compressed formats (`JPG`, `PNG`, `WEBP`, `MP4`, `MKV`, `MP3`, `ZIP`) stay lossless raw when compression doesn't save space.
- **Cryptography & Integrity (`hash.js`, `scrypt.js`, `crypto.js`):** Streaming incremental SHA-256, IEEE CRC-32, pure-JS RFC 7914 `scrypt` (`N=16384, r=8, p=1`), and WebCrypto AES-256-GCM with per-chunk nonces & AAD binding.
- **Error Correction (`ecc.js`):** Pure-JS GF(2⁸) Reed-Solomon (`0x11D`) with round-robin byte interleaving.
- **Visual Codes & Scanner (`visual.js`, `zip.js`, `scanner.js`):** Mode A single PNG & Mode B multi-tile PNGs + contact sheet + offline pure-JS ZIP bundle. Scanning supports both **built-in Pure-JS** (1:1:3:1:1 finder + square-ring check + 8-DOF homography) and **optional self-hosted OpenCV.js 4.10.0** (`app/static/vendor/opencv.js`, lazy-loaded on Scan only).
- **Local Library (`library.js`):** `My Codes` lives strictly inside browser `IndexedDB`.

## Optional Offline Python CLI (For Zstd, LZMA & Multi-GB / 100 GB Files)

```bash
pip install -r requirements.txt
python3 -m nexcode.cli encode input.bin output.nxc --strategy auto
python3 -m nexcode.cli inspect output.nxc
python3 -m nexcode.cli decode output.nxc recovered.bin
```

## Run Local Static Preview

```bash
python3 -m http.server -d app/static 8000
# or with restrictive CSP preview headers:
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Run All Automated Tests (Python + Pure-JS + Cross-Language + Privacy Audit)

```bash
node tests/js/test_core.mjs
python3 -m pytest -v
```

## Documentation

- [Client-First Migration Log & Browser Matrix](docs/CLIENT_FIRST_MIGRATION_LOG.md)
- [Binary Container & Visual Frame Spec (`NXC v1/v2` / `NXVT v1`)](docs/NXC_SPEC_V1.md)
- [Architecture, Security & Capacity Analysis](docs/ARCHITECTURE.md)
