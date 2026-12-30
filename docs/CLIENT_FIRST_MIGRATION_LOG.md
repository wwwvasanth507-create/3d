# NEXCODE v0.2 — Client-First Architecture Migration Log

**Backup Git Tag:** `backup-before-client-first-v02` (commit `5673ab9`)  
**Production Target:** `https://nexcode-xu2s.onrender.com` (Render Static Site, `app/static/`)  
**Zero Server Uploads Guarantee:** All encoding, compression, encryption, visual rendering, scanning, and SHA-256 verification execute 100% locally in the user's browser.

---

## Migration Phases

| Phase | Action | Verification |
|---|---|---|
| **0. Backup & Baseline** | Created git tag `backup-before-client-first-v02` at `5673ab9`. Verified baseline Python tests (`64 passed`). Confirmed `data/` contained zero user files. | `git tag -l`, `python3 -m pytest -q` |
| **1. Self-Hosted Vendor** | Downloaded and self-hosted `app/static/vendor/opencv.js` (`4.10.0`, 9.9 MB, embedded WASM) for zero-CDN OpenCV.js scanning. | HTTP 200 locally, zero external URLs |
| **2. Pure-JS Core (`app/static/js/core/`)** | Implemented modular ES-module engine matching Python byte-for-byte: `constants.js`, `hash.js` (CRC-32, streaming SHA-256, HMAC, PBKDF2), `scrypt.js` (RFC 7914), `crypto.js` (WebCrypto AES-256-GCM + scrypt), `ecc.js` (GF(2⁸) Reed-Solomon), `security.js`, `compression.js` (DEFLATE/zlib via `CompressionStream`), `format.js` (NXC v1/v2), `encoder.js`, `decoder.js`, `visual.js`, `zip.js`, `scanner.js` (OpenCV.js + Pure-JS 1:1:3:1:1 finder & square-ring verification + 8-DOF homography). | `node tests/js/test_core.mjs` + `tests/test_cross_language.py` |
| **3. Streaming Web Worker** | Replaced legacy `worker.js` with dedicated ES-module Web Worker using `Blob.slice()`, OPFS temp scratch storage (auto-cleaned), transferable `ArrayBuffer`s, and cooperative `AbortController` cancellation. | Unit + browser checks |
| **4. 100% Client-Side UI** | Removed `app/static/js/api.js`. Rewired `index.html`, `camera.js`, `library.js`, and `app.js` to operate with zero network uploads, strict CSP meta tag, File System Access API (`showSaveFilePicker`) save option, lazy OpenCV.js loader, and local browser capability matrix. | Privacy audit (`tests/test_api.py`) |
| **5. Static Production Deployment** | Converted `render.yaml` to `runtime: static`, `staticPublishPath: app/static`, with restrictive CSP & security headers. Stripped all upload/processing APIs from `app/main.py` (static-only local preview server). | Removed-route assertions (`404`/`405`) |
| **6. Cross-Language & Security Fixes** | Fixed two real defects discovered by tests: (1) chunk-payload offset in JS RS ECC test, (2) false data-matrix finder candidates and inscribed-circle vs Chebyshev square-ring check in Pure-JS scanner. | Re-ran full JS + Python test suite |

## How Existing Users Export Saved Data
- Previous Render free-tier deployments stored files ephemerally on disk, so no permanent server-side library exists.
- If running an older v0.1 **local** checkout with a `data/library/` folder, copy/export every `container.nxc` file before upgrading.
- Import any existing **`.nxc` v1** container into v0.2 under **Scan & Recover → Import .nxc Container**. Original `code_id` UUIDs and payloads remain 100% compatible.

## Browser Compatibility & Practical Limits

| Capability | Chrome / Edge (Desktop & Android) | Firefox | Safari (macOS & iOS 16.4+) |
|---|---|---|---|
| WebCrypto AES-256-GCM + `scrypt` | Supported | Supported | Supported |
| `CompressionStream("deflate")` | Supported | Supported (113+) | Supported (16.4+, falls back to raw `none` on older) |
| Module Web Worker (`Blob.slice()`) | Supported | Supported | Supported |
| OPFS Temp Files | Supported | Supported | Supported (15.2+) |
| File System Access API (`Save As`) | Supported (Desktop) | Blob fallback | Blob fallback |
| IndexedDB (`My Codes`) | Supported | Supported | Supported (subject to OS quota) |
| Camera Scanning (`getUserMedia`) | Supported (HTTPS) | Supported (HTTPS) | Supported (HTTPS) |

- **Large files:** Browser tab/OPFS quotas vary by device (typically hundreds of MB to a few GB on desktop; lower on mobile). Use the offline Python CLI (`python3 -m nexcode.cli`) for multi-GB / 100 GB archives.
- **Compression codec scope in zero-dependency browser:** Native `DEFLATE/zlib` and lossless `none` run completely in the browser. `zstd` and `lzma` remain available in the offline Python CLI (`nexcode/compression.py`).
