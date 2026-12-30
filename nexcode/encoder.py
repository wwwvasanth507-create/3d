"""Streaming chunked encoder for NEXCODE (.nxc) v2 containers.

Processes files sequentially using bounded memory (`O(chunk_size)`), never loading
entire files into RAM. Uses the real content-aware compression engine (Zstandard,
zlib, LZMA, or lossless passthrough `none`), stores the selected algorithm ID directly
in the fixed 64-byte header, and reports honest output sizes and compression percentages.
"""

from __future__ import annotations

import hashlib
import math
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Callable

from .compression import compress_bytes, compute_size_report, select_compression
from .constants import (
    CHUNK_FLAG_COMPRESSED,
    CHUNK_FLAG_ECC,
    CHUNK_FLAG_ENCRYPTED,
    COMP_NONE,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_RS_PARITY,
    DEFAULT_VISUAL_PROFILE,
    FLAG_COMPRESSED,
    FLAG_ECC,
    FLAG_ENCRYPTED,
    FLAG_SEGMENTED,
    MAX_CHUNK_SIZE,
    MIN_CHUNK_SIZE,
    NXC_FORMAT_VERSION,
    VISUAL_PROFILES,
)
from .crypto import EncryptionContext
from .ecc import crc32, rs_interleaved_encode
from .format import (
    CHUNK_CRC_STRUCT,
    NXCChunkHeader,
    NXCFooter,
    NXCHeader,
    format_code_id,
    serialize_metadata,
)
from .security import detect_mime_type, sanitize_filename

ProgressCallback = Callable[[int, int, str], None]


class EncodingCancelledError(RuntimeError):
    """Raised when encoding is interrupted or cancelled before finalization."""


@dataclass
class EncodeOptions:
    chunk_size: int = DEFAULT_CHUNK_SIZE
    compress: bool = True
    compression_strategy: str = "auto"  # "auto", "zstd", "zlib", "lzma", "none"
    compression_level: int | None = None
    password: str | None = None
    enable_ecc: bool = False
    ecc_parity_bytes: int = DEFAULT_RS_PARITY
    visual_profile: str = DEFAULT_VISUAL_PROFILE
    force_mode: str | None = None  # "SINGLE", "SEGMENTED", or None (auto)


@dataclass
class EncodeResult:
    code_id: str
    format_version: int
    filename: str
    mime_type: str
    content_category: str
    original_size: int
    compressed_payload_size: int
    container_size: int
    compression_percentage: float
    payload_compression_percentage: float
    encoding_overhead_bytes: int
    is_smaller_than_original: bool
    processing_time_ms: float
    chunk_count: int
    original_sha256: str
    container_sha256: str
    compression_alg: str
    compression_reason: str
    candidates_tested: dict[str, int] = field(default_factory=dict)
    compressed: bool = False
    compressed_chunks: int = 0
    encrypted: bool = False
    ecc_enabled: bool = False
    mode: str = "SINGLE"
    created_at: str = ""
    output_path: Path | None = None


def _validate_options(opts: EncodeOptions) -> None:
    if not (MIN_CHUNK_SIZE <= opts.chunk_size <= MAX_CHUNK_SIZE):
        raise ValueError(
            f"chunk_size must be between {MIN_CHUNK_SIZE} and {MAX_CHUNK_SIZE} bytes."
        )
    if opts.enable_ecc and not (2 <= opts.ecc_parity_bytes <= 64 and opts.ecc_parity_bytes % 2 == 0):
        raise ValueError("ecc_parity_bytes must be an even integer between 2 and 64.")
    if opts.visual_profile not in VISUAL_PROFILES:
        raise ValueError(f"Unknown visual profile: {opts.visual_profile!r}")
    if opts.force_mode is not None and opts.force_mode not in {"SINGLE", "SEGMENTED"}:
        raise ValueError(f"Invalid force_mode: {opts.force_mode!r}")
    valid_strategies = {"auto", "zstd", "zlib", "lzma", "none"}
    if opts.compression_strategy.lower() not in valid_strategies:
        raise ValueError(f"Unknown compression_strategy: {opts.compression_strategy!r}")


def encode_stream(
    in_stream: BinaryIO,
    out_stream: BinaryIO,
    filename: str,
    original_size: int,
    options: EncodeOptions | None = None,
    declared_mime: str | None = None,
    code_id_bytes: bytes | None = None,
    progress_cb: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> EncodeResult:
    """Encode an arbitrary binary stream into a self-contained NXC v2 container."""
    t_start = time.perf_counter()
    opts = options or EncodeOptions()
    _validate_options(opts)

    if original_size < 0:
        raise ValueError("original_size cannot be negative.")

    safe_name = sanitize_filename(filename)
    code_id_raw = code_id_bytes or uuid.uuid4().bytes
    code_id_str = format_code_id(code_id_raw)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # Peek first chunk for content MIME sniffing AND real compression algorithm selection
    first_chunk = in_stream.read(opts.chunk_size) if original_size > 0 else b""
    sniffed_mime = detect_mime_type(safe_name, first_chunk[:64])
    mime_type = (
        sniffed_mime
        if sniffed_mime != "application/octet-stream"
        else (declared_mime if declared_mime and "/" in declared_mime else sniffed_mime)
    )

    chunk_count = 0 if original_size == 0 else math.ceil(original_size / opts.chunk_size)

    # Run content-aware compression selection on a bounded sample (<= 256 KiB)
    effective_strategy = opts.compression_strategy.lower() if opts.compress else "none"
    choice = select_compression(
        sample=first_chunk[: min(len(first_chunk), 256 * 1024)],
        mime_type=mime_type,
        original_size=original_size,
        strategy=effective_strategy,
    )
    selected_alg_id = choice.alg_id
    selected_alg_name = choice.alg_name

    # Encryption context (optional AES-256-GCM)
    enc_ctx = EncryptionContext.create(opts.password) if opts.password else None

    mode = opts.force_mode or ("SINGLE" if original_size <= 2048 else "SEGMENTED")

    flags = 0
    if selected_alg_id != COMP_NONE:
        flags |= FLAG_COMPRESSED
    if enc_ctx is not None:
        flags |= FLAG_ENCRYPTED
    if mode == "SEGMENTED":
        flags |= FLAG_SEGMENTED
    if opts.enable_ecc:
        flags |= FLAG_ECC

    grid_size, module_px = VISUAL_PROFILES[opts.visual_profile]
    meta = {
        "filename": safe_name,
        "mime_type": mime_type,
        "created_at": created_at,
        "mode": mode,
        "app_version": "0.2",
        "compression": selected_alg_name,
        "encryption": enc_ctx.to_descriptor() if enc_ctx else None,
        "visual_profile": {
            "name": opts.visual_profile,
            "grid_size": grid_size,
            "module_px": module_px,
        },
    }
    meta_bytes = serialize_metadata(meta)

    header = NXCHeader(
        format_version=NXC_FORMAT_VERSION,
        flags=flags,
        code_id_bytes=code_id_raw,
        chunk_size=opts.chunk_size,
        ecc_parity_bytes=opts.ecc_parity_bytes if opts.enable_ecc else 0,
        original_size=original_size,
        chunk_count=chunk_count,
        metadata_len=len(meta_bytes),
        meta_crc32=crc32(meta_bytes),
        compression_alg=selected_alg_id,
    )

    orig_hasher = hashlib.sha256()
    cont_hasher = hashlib.sha256()
    container_bytes = 0
    compressed_payload_bytes = 0

    def write_bytes(b: bytes) -> None:
        nonlocal container_bytes
        out_stream.write(b)
        cont_hasher.update(b)
        container_bytes += len(b)

    write_bytes(header.pack())
    write_bytes(meta_bytes)

    bytes_read = 0
    compressed_chunks = 0
    chunk_index = 0
    pending_chunk: bytes | None = first_chunk if original_size > 0 else None

    if progress_cb:
        progress_cb(0, original_size, "encoding")

    while True:
        if cancel_event and cancel_event.is_set():
            raise EncodingCancelledError("Encoding was interrupted before completion.")

        if pending_chunk is not None:
            raw_chunk = pending_chunk
            pending_chunk = None
        else:
            raw_chunk = in_stream.read(opts.chunk_size)

        if not raw_chunk:
            break

        orig_hasher.update(raw_chunk)
        raw_len = len(raw_chunk)
        bytes_read += raw_len

        chunk_flags = 0
        payload = raw_chunk

        # Adaptive compression: only keep compressed chunk when strictly smaller than raw
        if selected_alg_id != COMP_NONE and raw_len > 0:
            candidate = compress_bytes(raw_chunk, selected_alg_id, level=opts.compression_level)
            if len(candidate) < raw_len:
                payload = candidate
                chunk_flags |= CHUNK_FLAG_COMPRESSED
                compressed_chunks += 1

        # Track pure payload size after compression (before encryption tag / RS parity framing)
        compressed_payload_bytes += len(payload)

        if opts.enable_ecc and len(payload) > 0:
            chunk_flags |= CHUNK_FLAG_ECC

        if enc_ctx is not None:
            chunk_flags |= CHUNK_FLAG_ENCRYPTED
            payload = enc_ctx.encrypt_chunk(payload, code_id_raw, chunk_index, raw_len, chunk_flags)

        chunk_hdr = NXCChunkHeader(
            chunk_index=chunk_index,
            raw_len=raw_len,
            stored_len=len(payload),
            chunk_flags=chunk_flags,
        ).pack()

        write_bytes(chunk_hdr)
        write_bytes(payload)
        write_bytes(CHUNK_CRC_STRUCT.pack(crc32(chunk_hdr + payload)))

        if chunk_flags & CHUNK_FLAG_ECC:
            parity = rs_interleaved_encode(payload, opts.ecc_parity_bytes)
            write_bytes(parity)

        chunk_index += 1
        if progress_cb:
            progress_cb(bytes_read, original_size, "encoding")

    if bytes_read != original_size:
        raise IOError(
            f"Stream size mismatch during encoding: expected {original_size} bytes, read {bytes_read}."
        )
    if chunk_index != chunk_count:
        raise IOError(
            f"Chunk count mismatch during encoding: expected {chunk_count}, wrote {chunk_index}."
        )

    orig_digest = orig_hasher.digest()
    footer = NXCFooter(
        original_sha256=orig_digest,
        original_size=bytes_read,
        chunk_count=chunk_index,
    )
    write_bytes(footer.pack())

    elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    metrics = compute_size_report(
        original_size=bytes_read,
        compressed_payload_size=compressed_payload_bytes,
        container_size=container_bytes,
        processing_time_ms=elapsed_ms,
    )

    if progress_cb:
        progress_cb(bytes_read, original_size, "complete")

    return EncodeResult(
        code_id=code_id_str,
        format_version=NXC_FORMAT_VERSION,
        filename=safe_name,
        mime_type=mime_type,
        content_category=choice.content_category,
        original_size=bytes_read,
        compressed_payload_size=compressed_payload_bytes,
        container_size=container_bytes,
        compression_percentage=float(metrics["compression_percentage"]),
        payload_compression_percentage=float(metrics["payload_compression_percentage"]),
        encoding_overhead_bytes=int(metrics["encoding_overhead_bytes"]),
        is_smaller_than_original=bool(metrics["is_smaller_than_original"]),
        processing_time_ms=float(metrics["processing_time_ms"]),
        chunk_count=chunk_index,
        original_sha256=orig_digest.hex(),
        container_sha256=cont_hasher.hexdigest(),
        compression_alg=selected_alg_name if compressed_chunks > 0 else "none",
        compression_reason=choice.reason,
        candidates_tested=choice.candidates_tested,
        compressed=compressed_chunks > 0,
        compressed_chunks=compressed_chunks,
        encrypted=enc_ctx is not None,
        ecc_enabled=opts.enable_ecc,
        mode=mode,
        created_at=created_at,
    )


def encode_file(
    input_path: Path,
    output_path: Path,
    options: EncodeOptions | None = None,
    display_filename: str | None = None,
    declared_mime: str | None = None,
    progress_cb: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> EncodeResult:
    """Encode a file on disk to an `.nxc` container atomically using a temp file."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(output_path.suffix + ".part")
    original_size = input_path.stat().st_size

    try:
        with input_path.open("rb") as fin, tmp_path.open("wb") as fout:
            result = encode_stream(
                in_stream=fin,
                out_stream=fout,
                filename=display_filename or input_path.name,
                original_size=original_size,
                options=options,
                declared_mime=declared_mime,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
            )
            fout.flush()
            os.fsync(fout.fileno())
        os.replace(tmp_path, output_path)
        result.output_path = output_path
        return result
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
