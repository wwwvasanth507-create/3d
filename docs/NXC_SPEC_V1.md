# NXC v1 / v2 Binary Container & NXVT Visual Frame Specification

**Current Version:** `2` (`0x0002`, backward-compatible decoder for `1`)  
**Application:** NEXCODE v0.2  
**Byte Order:** Big-endian (network byte order) for all multi-byte integers.

---

## 1. Binary Container Layout (`.nxc`)

```
[ 64-byte Header ]
[ Metadata Block (metadata_len bytes, canonical UTF-8 JSON) ]
[ Chunk Record 0 ]
[ Chunk Record 1 ]
...
[ Chunk Record (chunk_count - 1) ]
[ 64-byte EOF Footer ]
```

Empty files (`original_size == 0`) have `chunk_count == 0` and proceed directly from the metadata block to the 64-byte EOF footer.

### 1.1 File Header (64 bytes)

Struct format (v2): `>8sHH16sIHBBQQIII` (identical 64-byte size as v1 — zero extra overhead)

| Offset | Size | Type | Field | Description |
|---:|---:|---|---|---|
| 0 | 8 | bytes | `magic` | `NXC\x02\r\n\x1a\n` (v2) or `NXC\x01\r\n\x1a\n` (v1) |
| 8 | 2 | uint16 | `format_version` | `2` (or `1` for legacy containers) |
| 10 | 2 | uint16 | `flags` | Bit 0: compression active; Bit 1: AES-256-GCM; Bit 2: segmented; Bit 3: RS ECC |
| 12 | 16 | bytes | `code_id` | UUIDv4 raw bytes (`NXC-<UUID>`) |
| 28 | 4 | uint32 | `chunk_size` | Nominal plaintext chunk size (`4096`..`4194304`) |
| 32 | 2 | uint16 | `ecc_parity_bytes` | GF(2⁸) Reed-Solomon parity bytes per block (`0` if disabled) |
| 34 | 1 | uint8 | `compression_alg` | v2 only: `0=none`, `1=zlib`, `2=zstd`, `3=lzma` (v1: must be `0`) |
| 35 | 1 | uint8 | `reserved` | Must be `0` |
| 36 | 8 | uint64 | `original_size` | Exact original file size in bytes (up to ~16 EiB) |
| 44 | 8 | uint64 | `chunk_count` | Expected number of chunk records |
| 52 | 4 | uint32 | `metadata_len` | Byte length of UTF-8 JSON metadata (`<= 65536`) |
| 56 | 4 | uint32 | `header_crc32` | IEEE CRC-32 over bytes `0..55` |
| 60 | 4 | uint32 | `meta_crc32` | IEEE CRC-32 over the metadata JSON bytes |

### 1.2 Metadata Block (`metadata_len` bytes)

Canonical UTF-8 JSON object containing:
- `filename`: sanitized single-component display name (never trusted as a filesystem path)
- `mime_type`: detected MIME string (informational only; encoding accepts all binary files)
- `created_at`: ISO-8601 UTC timestamp
- `mode`: `"SINGLE"` or `"SEGMENTED"`
- `app_version`: `"0.1"`
- `compression`: `"zlib"` or `"none"`
- `encryption`: `null` or `{"alg": "AES-256-GCM", "kdf": "scrypt", "salt_b64": "...", "base_nonce_b64": "...", "n": 16384, "r": 8, "p": 1}`
- `visual_profile`: `{"name": "...", "grid_size": ..., "module_px": ...}`

### 1.3 Chunk Record

Each chunk consists of:
1. **Chunk Header (24 bytes, `>4sQIIB3s`):**
   - `chunk_magic` (4B): `b"NCK1"`
   - `chunk_index` (8B uint64): strictly sequential `0 .. chunk_count - 1`
   - `raw_len` (4B uint32): original plaintext length (`<= chunk_size`)
   - `stored_len` (4B uint32): payload byte length after optional compression + optional encryption
   - `chunk_flags` (1B uint8): Bit 0 = actually compressed; Bit 1 = encrypted; Bit 2 = RS parity appended
   - `reserved` (3B): `b"\x00\x00\x00"`
2. **Payload (`stored_len` bytes):**
   - Adaptive zlib: compressed only when strictly smaller than `raw_len`.
   - When encrypted: AES-256-GCM ciphertext + 16-byte tag using:
     - `nonce = base_nonce XOR chunk_index` (12 bytes, unique per chunk)
     - `aad = pack(">16sQIB", code_id, chunk_index, raw_len, chunk_flags)`
3. **Chunk CRC-32 (4 bytes, `>I`):** IEEE CRC-32 over `chunk_header || payload`.
4. **Optional RS Parity:** When `chunk_flags & 0x04`, concatenated GF(2⁸) Reed-Solomon parity blocks (`ecc_parity_bytes` per `<= (255 - ecc_parity_bytes)` data bytes).

### 1.4 EOF Footer (64 bytes, `>8s32sQQI4s`)

An interrupted or truncated stream lacks a valid EOF footer and is always rejected.

| Offset | Size | Type | Field | Description |
|---:|---:|---|---|---|
| 0 | 8 | bytes | `footer_magic` | Fixed signature: `NXCEOF\x01\n` |
| 8 | 32 | bytes | `original_sha256` | Authoritative SHA-256 digest of original file bytes |
| 40 | 8 | uint64 | `original_size` | Must equal header `original_size` and decoded byte count |
| 48 | 8 | uint64 | `chunk_count` | Must equal header `chunk_count` |
| 56 | 4 | uint32 | `footer_crc32` | IEEE CRC-32 over bytes `0..55` |
| 60 | 4 | bytes | `end_magic` | Fixed terminator: `NXC!` |

---

## 2. Visual Tile Frame Specification (`NXVT` v1)

Each visual NEXCODE PNG renders:
- Outer quiet zone: `5` modules of pure white (`#FFFFFF`) on all four sides.
- Four `7×7` nested square finder patterns at the corners (`1`-module white separator inside).
  - Top-Left finder contains a `1×1` white center dot for unambiguous `0°` rotation detection.
- Alternating `1`-module timing bars in the top and bottom margins (isolated from finders).
- Pure `G × G` inner data matrix (`G ∈ {64, 96, 128, 160}`) carrying:
  1. `NXVT` 36-byte header (`>4sBB16sIIHI`): magic, version (`1`), flags (`SINGLE`/`SEGMENTED`/`FINAL`), `code_id` (16B), `tile_index` (uint32), `total_tiles` (uint32), `data_len` (uint16), `crc32` (uint32 over header without CRC + payload).
  2. `.nxc` container byte slice (`<= payload_capacity`).
  3. Zero padding to fixed `frame_capacity`.
  4. Round-robin **byte-interleaved GF(2⁸) Reed-Solomon parity** (`nsym = 24`, corrects up to `12` byte errors per 255-byte codeword, resilient to burst damage).
  5. Deterministic XOR mask stream (`SHA-256("NXVT-MASK-V1" || counter)`) for balanced ~50% black/white density.

### Exact Per-Tile Payload Capacity

| Profile | Grid (`G×G`) | Default `module_px` | Raw Grid Bytes | Frame Capacity | Net `.nxc` Payload / Tile |
|---|---:|---:|---:|---:|---:|
| `compact` | `64×64` | `10` | `512 B` | `462 B` | `426 B` |
| `standard` | `96×96` | `8` | `1,152 B` | `1,032 B` | `996 B` |
| `dense` | `128×128` | `6` | `2,048 B` | `1,848 B` | `1,812 B` |
| `ultra` | `160×160` | `5` | `3,200 B` | `2,888 B` | `2,852 B` |
