# NEXCODE v0.2 — Architecture & Engineering Notes

## 1. Stateless Zero-Storage Architecture

In **v0.2**, Render acts strictly as an **optional stateless processing API**:
- **Zero original files persisted on Render disk.**
- **Zero server-side databases** (no PostgreSQL, no `data/library/`, no `data/recovered/`, no `data/index.json`).
- Every API request uses a scoped `tempfile.TemporaryDirectory` cleaned immediately before returning — or in a Starlette `BackgroundTask` immediately after a `StreamingResponse` finishes sending.
- Every `.nxc` container returned is **100% self-contained** (header + metadata + compression algorithm ID + complete encoded payload + CRCs + SHA-256 EOF footer).
- **My Codes** lives strictly on the user's device inside browser **IndexedDB** (`app/static/js/library.js`).
- Decoding works **100% offline** with zero server, database, or external URL dependency via either:
  1. **Browser Web Worker** (`app/static/js/worker.js`) for unencrypted `none`/`zlib` NXC v1/v2 containers (original files never leave the device).
  2. **Offline Python CLI** (`python -m nexcode.cli`) for all codecs (`none`, `zlib`, `zstd`, `lzma`), AES-256-GCM, RS ECC, and multi-GB / 100 GB bounded-memory streaming.

## 2. Real Content-Aware Compression Pipeline (`nexcode/compression.py`)

1. Detect content category via **magic bytes** (never trusting file extensions alone):
   - `already_compressed`: JPG, PNG, WEBP, GIF, MP4, MKV, AVI, MOV, MP3, FLAC, ZIP, RAR, 7Z, GZ, BZ2, XZ, ZSTD
   - `semi_compressed`: PDF, DOCX, XLSX, PPTX, WAV
   - `compressible`: TXT, CSV, JSON, XML, logs, uncompressed binary
2. Compute original SHA-256 during streaming.
3. Run bounded-sample (`<= 256 KiB`) algorithm selection:
   - `already_compressed`: single fast `zstd(level=1)` probe; defaults to `COMP_NONE` (lossless passthrough) unless savings exceed 2%.
   - `compressible` / `semi_compressed`: benchmarks **Zstandard (`zstd`)**, **zlib (`DEFLATE`)**, and **LZMA/XZ** (for files `<= 8 MiB`), selecting the smallest output strictly smaller than raw.
4. Store selected algorithm ID directly inside the fixed 64-byte `NXC v2` header (byte offset `34`).
5. Per-chunk fallback: any individual chunk where compression does not shrink `raw_len` is stored raw (`CHUNK_FLAG_COMPRESSED == 0`).
6. Report real output sizes honestly:
   - `Compression % = (1 - container_size / original_size) × 100`
   - Never claim compression savings unless `container_size < original_size`.

### Verified Benchmark Sample (Auto Mode, v0.2)

| File | Selected Alg | Original | Compressed Payload | Final `.nxc` | Container Comp % | Overhead | Time |
|---|---|---:|---:|---:|---:|---:|---:|
| `notes.txt` | `zstd` | 54,000 B | 56 B | 446 B | **99.17%** | 390 B | 7.75 ms |
| `doc.pdf` | `zstd` | 13,214 B | 65 B | 458 B | **96.53%** | 393 B | 4.10 ms |
| `img.png` | `none` | 32,776 B | 32,776 B | 33,163 B | **-1.18%** | 387 B | 0.55 ms |
| `img.jpg` | `none` | 32,778 B | 32,778 B | 33,166 B | **-1.18%** | 388 B | 0.42 ms |
| `vid.mp4` | `none` | 32,780 B | 32,780 B | 33,167 B | **-1.18%** | 387 B | 0.39 ms |
| `vid.mkv` | `none` | 32,772 B | 32,772 B | 33,166 B | **-1.20%** | 394 B | 0.40 ms |
| `arc.zip` | `none` | 32,882 B | 32,882 B | 33,275 B | **-1.20%** | 393 B | 0.42 ms |
| `rep.docx` | `zlib` | 179 B | 123 B | 570 B | **-218.44%** | 447 B | 1.66 ms |

## 3. Established Techniques vs. Engineering Contributions

NEXCODE **does not** claim novel mathematical algorithms:
- **Reused established techniques:** SHA-256, IEEE CRC-32, GF(2⁸) Reed-Solomon (`0x11D`, interleaved), Zstandard, zlib/DEFLATE, LZMA/XZ, AES-256-GCM + `scrypt`, OpenCV perspective homography.
- **NEXCODE engineering composition:** Unified v2 container pairing real content-aware compression header metadata with optional visual matrix tiling, stateless zero-storage delivery, browser Web Worker + IndexedDB offline workflow, and strict honest size reporting.

## 4. Browser Memory Limits vs. CLI Streaming

- **In-browser Web Worker & IndexedDB:** Suitable for files up to ~100 MiB (UI warns above 100 MiB).
- **Stateless API inline JSON:** Up to `16 MiB`; larger uploads use `/api/encode/stream` & `/api/scan/container/stream`.
- **Multi-GB / 100 GB files:** Use `python3 -m nexcode.cli` locally with bounded `O(chunk_size)` heap usage (verified: 12 MiB file encoded & decoded under 6 MiB peak Python heap).
- **Visual monochrome tiles:** Practical only for small/medium payloads (~426 B to ~2,852 B per tile). Printing 100 GB as monochrome 2D tiles (~37.6M tiles at `ultra`) is not practical.

## 5. Security Controls

- Filename sanitization (`sanitize_filename`), traversal guard (`safe_join`), strict metadata validation, magic-byte MIME detection.
- `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- Inline preview allowlist (blocks `.html`, `.svg`, `.xml`, `.js`, `.exe`, and arbitrary binaries).
- Atomic temp-file encoding/decoding with SHA-256 verification before releasing any output.
- Recovered files are never executed.
