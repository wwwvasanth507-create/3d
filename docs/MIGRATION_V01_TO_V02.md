# NEXCODE Migration Guide: v0.1 → v0.2

## Why This Change Was Made

v0.1 had two architectural flaws:
1. **Server-side file persistence:** Uploaded original/recovered files and the `My Codes` library were saved to Render's disk (`data/library/`, `data/recovered/`, `data/index.json`).
2. **Limited compression & unclear size reporting:** Only basic `zlib` was supported, header metadata did not store the selected compression algorithm ID cleanly, and UI stats didn't clearly separate compressed payload size, encoding overhead, and real container size.

## What Changed in v0.2

### 1. Zero Original File Storage on Render
- Removed server-side `LocalLibraryStore`, `data/library/`, `data/recovered/`, `data/index.json`, and `_RECOVERED_TOKENS` from `app/main.py`.
- Removed `NEXCODE_DATA_DIR` from `render.yaml`.
- Every API request runs inside a scoped `tempfile.TemporaryDirectory` that is deleted immediately upon completion (or via FastAPI `BackgroundTask` after streaming responses complete).
- Moved **My Codes** to **browser-local `IndexedDB`** (`app/static/js/library.js`).
- Replaced server download URLs with direct self-contained artifact delivery (`nxc_b64` / `file_b64` for `<= 16 MiB`, and `/api/encode/stream` / `/api/scan/container/stream` for larger files).

### 2. Real Content-Aware Compression Engine (`NXC v2`)
- Added `nexcode/compression.py` with **Zstandard (`zstd`)**, **zlib (`DEFLATE`)**, **LZMA/XZ**, and **lossless passthrough (`none`)**.
- Content type is detected by magic bytes (never blindly trusting extensions).
- Already-compressed formats (`JPG`, `PNG`, `WEBP`, `MP4`, `MKV`, `MP3`, `FLAC`, `ZIP`, `RAR`, `7Z`) run a fast single-sample probe and default to `none` when recompression doesn't save meaningful bytes.
- Header byte offset `34` in the fixed 64-byte `NXC v2` header now stores the exact selected `compression_alg` ID (`0=none`, `1=zlib`, `2=zstd`, `3=lzma`) with **zero extra header bytes**.
- Full honest size metrics reported everywhere:
  - Original size
  - Compressed payload size
  - Final `.nxc` container size
  - `Compression % = (1 - container_size / original_size) × 100`
  - Encoding overhead (bytes)
  - Processing time (ms)

### 3. Client-Side Web Worker Processing
- Added `app/static/js/worker.js` executing unencrypted `none`/`zlib` **NXC v2 encoding** and **NXC v1/v2 decoding** directly in the user's browser (`crypto.subtle` SHA-256 + `CompressionStream("deflate")`).
- Original files never leave the user's device when using On-Device Web Worker mode.
- Added `nexcode/cli.py` (`python -m nexcode.cli`) for multi-GB / 100 GB local streaming without browser RAM limits.

## Backward Compatibility & Existing Data
- **No user data was deleted automatically.** Check any local `data/library/` folder from v0.1 and export `.nxc` files before deleting it manually.
- Existing **`.nxc` v1** containers remain **100% decodable** by both `nexcode/decoder.py` and the browser Web Worker, preserving their original `code_id` UUIDs.
- To migrate an old v0.1 `.nxc` container into the browser's new **My Codes** library, open **Scan → Import .nxc Container** to verify it offline, or re-encode its recovered original with v0.2 `zstd`.
