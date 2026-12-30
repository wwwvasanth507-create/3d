"""Real content-aware compression engine for NEXCODE v0.2.

Supports:
  - none (lossless passthrough)
  - zlib (DEFLATE RFC 1950 — also natively supported in browsers via CompressionStream)
  - zstd (Zstandard — fast, high-ratio modern compression)
  - lzma (LZMA/XZ — maximum ratio for highly compressible text/documents)

Rules:
  1. File category is determined via content magic bytes (never blindly trusting extensions).
  2. Already-compressed formats (JPG, PNG, WEBP, MP4, MKV, MP3, FLAC, ZIP, RAR, 7Z, etc.)
     only undergo a fast single-sample probe; if savings are negligible, COMP_NONE is selected
     immediately to save CPU and preserve original bytes losslessly.
  3. Compression is selected ONLY when the compressed sample is strictly smaller than raw.
  4. Exact per-chunk fallback guarantees incompressible chunks are stored raw.
"""

from __future__ import annotations

import lzma
import zlib
from dataclasses import dataclass

import zstandard as zstd

from .constants import (
    COMP_ID_TO_NAME,
    COMP_LZMA,
    COMP_NAME_TO_ID,
    COMP_NONE,
    COMP_ZLIB,
    COMP_ZSTD,
)

# Already-compressed content signatures (prefix check)
_ALREADY_COMPRESSED_MIMES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "video/mp4",
    "video/x-matroska",
    "video/x-msvideo",
    "video/quicktime",
    "video/webm",
    "audio/mpeg",
    "audio/mp3",
    "audio/flac",
    "audio/ogg",
    "application/zip",
    "application/vnd.rar",
    "application/x-7z-compressed",
    "application/gzip",
    "application/x-bzip2",
    "application/x-xz",
    "application/zstd",
}

_SEMI_COMPRESSED_MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "audio/wav",
    "audio/x-wav",
}


@dataclass
class CompressionChoice:
    alg_id: int
    alg_name: str
    content_category: str
    sample_raw_bytes: int
    sample_compressed_bytes: int
    reason: str
    candidates_tested: dict[str, int]


def classify_content(mime_type: str, head_bytes: bytes = b"") -> str:
    """Classify content compressibility strictly from MIME/magic inspection."""
    if head_bytes.startswith((b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00", b"\x28\xb5\x2f\xfd")):
        return "already_compressed"
    if mime_type in _ALREADY_COMPRESSED_MIMES:
        return "already_compressed"
    if mime_type in _SEMI_COMPRESSED_MIMES:
        return "semi_compressed"
    return "compressible"


def compress_bytes(data: bytes, alg_id: int, level: int | None = None) -> bytes:
    """Compress a single chunk using the specified algorithm ID."""
    if alg_id == COMP_NONE or not data:
        return data
    if alg_id == COMP_ZLIB:
        return zlib.compress(data, level=6 if level is None else level)
    if alg_id == COMP_ZSTD:
        cctx = zstd.ZstdCompressor(level=3 if level is None else level)
        return cctx.compress(data)
    if alg_id == COMP_LZMA:
        return lzma.compress(data, format=lzma.FORMAT_XZ, preset=3 if level is None else level)
    raise ValueError(f"Unsupported compression algorithm ID: {alg_id}")


def decompress_bytes(data: bytes, alg_id: int, max_length: int) -> bytes:
    """Safely decompress a single chunk with strict maximum output length guard."""
    if alg_id == COMP_NONE:
        return data
    if alg_id == COMP_ZLIB:
        decomp = zlib.decompressobj()
        out = decomp.decompress(data, max_length + 1)
        if not decomp.eof or decomp.unused_data:
            raise ValueError("Invalid or truncated zlib stream in chunk.")
        if len(out) > max_length:
            raise ValueError("Decompressed zlib chunk exceeds declared raw length.")
        return out
    if alg_id == COMP_ZSTD:
        dctx = zstd.ZstdDecompressor()
        with dctx.stream_reader(data) as reader:
            out = reader.read(max_length + 1)
        if len(out) > max_length:
            raise ValueError("Decompressed zstd chunk exceeds declared raw length.")
        return out
    if alg_id == COMP_LZMA:
        decomp = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
        out = decomp.decompress(data, max_length=max_length + 1)
        if not decomp.eof or decomp.unused_data:
            raise ValueError("Invalid or truncated LZMA stream in chunk.")
        if len(out) > max_length:
            raise ValueError("Decompressed LZMA chunk exceeds declared raw length.")
        return out
    raise ValueError(f"Unsupported compression algorithm ID: {alg_id}")


def select_compression(
    sample: bytes,
    mime_type: str,
    original_size: int,
    strategy: str = "auto",
) -> CompressionChoice:
    """Benchmark candidate compression algorithms on a bounded sample and pick the winner."""
    strategy = (strategy or "auto").strip().lower()
    category = classify_content(mime_type, sample[:64])

    if not sample or original_size == 0 or strategy == "none":
        return CompressionChoice(
            alg_id=COMP_NONE,
            alg_name="none",
            content_category=category,
            sample_raw_bytes=len(sample),
            sample_compressed_bytes=len(sample),
            reason="Empty file or compression disabled by user.",
            candidates_tested={"none": len(sample)},
        )

    # Explicit user-selected algorithm
    if strategy in COMP_NAME_TO_ID and strategy != "none":
        alg_id = COMP_NAME_TO_ID[strategy]
        cand_bytes = compress_bytes(sample, alg_id)
        if len(cand_bytes) < len(sample):
            return CompressionChoice(
                alg_id=alg_id,
                alg_name=strategy,
                content_category=category,
                sample_raw_bytes=len(sample),
                sample_compressed_bytes=len(cand_bytes),
                reason=f"Selected {strategy} (smaller on sample: {len(sample)} -> {len(cand_bytes)} B).",
                candidates_tested={"none": len(sample), strategy: len(cand_bytes)},
            )
        return CompressionChoice(
            alg_id=COMP_NONE,
            alg_name="none",
            content_category=category,
            sample_raw_bytes=len(sample),
            sample_compressed_bytes=len(sample),
            reason=(
                f"Tested {strategy}, but result ({len(cand_bytes)} B) was not smaller than raw "
                f"({len(sample)} B). Stored losslessly without compression."
            ),
            candidates_tested={"none": len(sample), strategy: len(cand_bytes)},
        )

    if strategy != "auto":
        raise ValueError(f"Unknown compression strategy: {strategy!r}. Use auto, zstd, zlib, lzma, or none.")

    # Auto mode: fast content-aware strategy
    tested: dict[str, int] = {"none": len(sample)}
    if category == "already_compressed":
        # Fast single-probe with zstd(level=1) to verify whether data is truly incompressible
        probe = compress_bytes(sample, COMP_ZSTD, level=1)
        tested["zstd"] = len(probe)
        # Require at least 2% saving on already-compressed containers to justify CPU/overhead
        if len(probe) < int(len(sample) * 0.98):
            return CompressionChoice(
                alg_id=COMP_ZSTD,
                alg_name="zstd",
                content_category=category,
                sample_raw_bytes=len(sample),
                sample_compressed_bytes=len(probe),
                reason="Already-compressed format contained compressible data; selected zstd.",
                candidates_tested=tested,
            )
        return CompressionChoice(
            alg_id=COMP_NONE,
            alg_name="none",
            content_category=category,
            sample_raw_bytes=len(sample),
            sample_compressed_bytes=len(sample),
            reason=(
                f"Already-compressed format ({mime_type}); zstd probe yielded no meaningful reduction. "
                "Preserved losslessly without recompression."
            ),
            candidates_tested=tested,
        )

    # Compressible or semi-compressed content: benchmark zstd, zlib, and (for <=8 MiB) lzma
    best_id = COMP_NONE
    best_len = len(sample)

    zstd_level = 6 if original_size <= 4 * 1024 * 1024 else 3
    z_out = compress_bytes(sample, COMP_ZSTD, level=zstd_level)
    tested["zstd"] = len(z_out)
    if len(z_out) < best_len:
        best_id, best_len = COMP_ZSTD, len(z_out)

    zl_out = compress_bytes(sample, COMP_ZLIB, level=6)
    tested["zlib"] = len(zl_out)
    if len(zl_out) < best_len:
        best_id, best_len = COMP_ZLIB, len(zl_out)

    if original_size <= 8 * 1024 * 1024 and len(sample) <= 256 * 1024:
        lz_out = compress_bytes(sample, COMP_LZMA, level=3)
        tested["lzma"] = len(lz_out)
        if len(lz_out) < best_len:
            best_id, best_len = COMP_LZMA, len(lz_out)

    best_name = COMP_ID_TO_NAME[best_id]
    if best_id == COMP_NONE:
        reason = "No tested compression algorithm reduced sample size. Stored losslessly as raw binary."
    else:
        pct = (1.0 - best_len / len(sample)) * 100.0
        reason = f"Selected {best_name} (best sample ratio: {pct:.1f}% reduction across {len(tested) - 1} algorithms)."

    return CompressionChoice(
        alg_id=best_id,
        alg_name=best_name,
        content_category=category,
        sample_raw_bytes=len(sample),
        sample_compressed_bytes=best_len,
        reason=reason,
        candidates_tested=tested,
    )


def compute_size_report(
    original_size: int,
    compressed_payload_size: int,
    container_size: int,
    processing_time_ms: float,
) -> dict[str, object]:
    """Compute honest, standardized size and compression metrics."""
    if original_size > 0:
        payload_pct = round((1.0 - compressed_payload_size / original_size) * 100.0, 2)
        container_pct = round((1.0 - container_size / original_size) * 100.0, 2)
    else:
        payload_pct = 0.0
        container_pct = 0.0

    overhead_bytes = container_size - compressed_payload_size
    is_smaller = container_size < original_size
    return {
        "original_size": original_size,
        "compressed_payload_size": compressed_payload_size,
        "container_size": container_size,
        "compression_percentage": container_pct,
        "payload_compression_percentage": payload_pct,
        "encoding_overhead_bytes": overhead_bytes,
        "is_smaller_than_original": is_smaller,
        "processing_time_ms": round(processing_time_ms, 2),
    }
