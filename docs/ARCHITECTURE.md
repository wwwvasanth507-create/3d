# NEXCODE v0.1 — Architecture & Engineering Notes

## 1. System Overview

NEXCODE is a local-first, offline-capable universal file-to-code platform built with:
- **Backend:** Python 3.12+, FastAPI, Uvicorn
- **Visual Generation:** Pillow (`PIL`)
- **Visual Scanning:** OpenCV (`cv2`) + NumPy
- **Cryptography & Integrity:** `cryptography` (AES-256-GCM + `scrypt`), SHA-256, IEEE CRC-32
- **Error Correction:** Pure-Python GF(2⁸) Reed-Solomon codec with round-robin byte interleaving (`nexcode/ecc.py`)
- **Frontend:** Semantic HTML5, Vanilla CSS3, Vanilla JavaScript (zero framework bloat, offline-ready)

## 2. Established Techniques vs. New Engineering Contributions

NEXCODE **does not** claim novel mathematical breakthroughs. Transparency is mandatory:

### Established Techniques Reused
- **SHA-256** (FIPS 180-4) for end-to-end cryptographic integrity verification.
- **CRC-32 (IEEE 802.3)** for fast header/metadata/chunk corruption detection.
- **GF(2⁸) Reed-Solomon coding** (Reed & Solomon, 1960) with primitive polynomial `0x11D` and round-robin interleaving for burst error correction.
- **zlib / DEFLATE** adaptive per-chunk compression.
- **AES-256-GCM** authenticated encryption with **scrypt** memory-hard KDF.
- **Nested square fiducials & perspective homography** (`cv2.RETR_TREE` + `cv2.getPerspectiveTransform`).
- **Counter-mode mask XOR** for balanced monochrome module density.

### NEXCODE Engineering Composition
- Unified **dual-mode self-contained format** pairing a streaming `uint64` binary container (`.nxc`) with indexed monochrome visual frames (`NXVT`) sharing one logical `code_id`.
- Per-chunk **AAD binding** (`code_id || chunk_index || raw_len || chunk_flags`) preventing chunk reordering, splicing, or cross-container substitution.
- **Adaptive per-chunk compression** so incompressible binaries (JPEG/MP4/ZIP/encrypted data) incur zero compression bloat.
- **Atomic temp-file finalization** during both encoding and decoding so interrupted encoding or failed SHA-256 verification never leaves corrupt output artifacts.
- **Strict inline preview allowlist** preventing HTML/SVG/JS/executable execution in browser previews.

## 3. Honest Large-File & 100 GB Analysis

| Target Size | Streaming `.nxc` Container | Monochrome Visual Tiles (`ultra`, ~2.85 KB/tile) | Status |
|---:|---|---|---|
| 1 MB | Supported (bounded RAM) | ~368 tiles | `.nxc` fast; visual exceeds default 256-tile web cap unless cap raised |
| 100 MB | Supported (bounded RAM) | ~36,765 tiles | `.nxc` practical; physical printing impractical |
| 1 GB | Supported architecturally (`uint64`) | ~376,480 tiles | `.nxc` practical; visual tiles **not** physically practical |
| 10 GB | Supported architecturally (`uint64`) | ~3.76 million tiles | `.nxc` practical; visual tiles **not** physically practical |
| 100 GB | Supported architecturally (`uint64`) | ~37.6 million tiles | `.nxc` practical on adequate disk; physical visual encoding **not** demonstrated or practical |

In automated tests (`tests/test_roundtrip.py`), a 12 MiB file is encoded and decoded with `tracemalloc` confirming peak Python heap usage stays strictly under 6 MiB (`O(chunk_size)` streaming memory).

## 4. Storage Architecture

- **Local Mode (default):** Complete self-contained `.nxc` containers and generated visual PNGs/ZIPs are persisted under `data/library/<CODE_ID>/`. No external server or internet connection is required to decode any saved `.nxc` or visual tile set.
- **Optional Cloud Mode:** Defined via `CloudStorageAdapter` (`nexcode/storage.py`). Disabled by default (`DisabledCloudAdapter`). Cloud endpoints must use HTTPS (or `http://localhost` for local testing) and encryption enforcement is enabled by default. Containers remain fully self-contained even when synced.

## 5. Security Controls

1. `sanitize_filename()` strips paths, separators, control chars, hidden dots, and Windows reserved device names.
2. `safe_join()` resolves and enforces strict containment inside the base directory.
3. Strict metadata JSON schema & CRC-32 validation before trusting decoded fields.
4. `chunk_size` and `stored_len` bounds checked against absurd allocations.
5. `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.
6. Inline preview disabled for `.html`, `.svg`, `.xml`, `.js`, `.exe`, and all binary/executable types.
7. SHA-256 verification completes atomically **before** any download URL is issued.
8. Recovered files are never executed.

## 6. Test Coverage Summary

Run `python3 -m pytest -v` to verify all 52 automated tests across:
- `tests/test_format_and_ecc.py` — RS single-block repair, overflow detection, burst interleaving, unsupported version rejection
- `tests/test_roundtrip.py` — 24 file formats (including extensionless binary), empty file, AES-256-GCM + ECC, 12 MiB bounded-memory streaming
- `tests/test_visual_and_scan.py` — Mode A (all 4 density profiles), Mode B out-of-order reassembly & missing segment error, 90°/180°/270° rotation + JPEG quality 82, perspective warp homography, mixed `code_id` rejection
- `tests/test_errors_and_security.py` — corrupted header/chunk, ECC repair, truncated EOF footer, wrong password, interrupted encoding atomic cleanup, path traversal & preview allowlist, standalone offline decode
- `tests/test_api.py` — full FastAPI workflow (encode, export, scan, incomplete Mode B HTTP 422, safe preview, HTML preview blocked, verified download, My Codes CRUD, Settings, 100 GB honest capacity estimate)
