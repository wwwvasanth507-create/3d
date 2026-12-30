"""Streaming chunked decoder and verifier for NEXCODE (.nxc) v1 containers.

Validates format version, header/metadata CRCs, strict metadata schema, chunk order,
payload lengths, optional Reed-Solomon parity recovery, AES-256-GCM authentication,
and authoritative EOF footer SHA-256 digest before releasing any recovered output.
"""

from __future__ import annotations

import hashlib
import os
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Callable

from .constants import (
    CHUNK_FLAG_COMPRESSED,
    CHUNK_FLAG_ECC,
    CHUNK_FLAG_ENCRYPTED,
    FLAG_ENCRYPTED,
)
from .crypto import DecryptionError, EncryptionContext
from .ecc import ReedSolomonError, crc32, rs_expected_parity_len, rs_interleaved_decode
from .format import (
    CHUNK_CRC_STRUCT,
    FormatError,
    NXCChunkHeader,
    read_chunk_header,
    read_exact,
    read_footer,
    read_header_and_metadata,
)

ProgressCallback = Callable[[int, int, str], None]


class IntegrityError(ValueError):
    """Raised when SHA-256 verification or CRC checks fail on a decoded payload."""


@dataclass
class ContainerInfo:
    code_id: str
    format_version: int
    filename: str
    mime_type: str
    original_size: int
    chunk_count: int
    chunk_size: int
    compressed: bool
    encrypted: bool
    ecc_enabled: bool
    ecc_parity_bytes: int
    mode: str
    created_at: str
    metadata: dict[str, Any]


@dataclass
class DecodeResult:
    info: ContainerInfo
    original_sha256: str
    verified: bool
    bytes_written: int
    corrected_symbols: int
    output_path: Path | None = None


def inspect_container(stream: BinaryIO) -> ContainerInfo:
    """Read and validate only the header & metadata of an `.nxc` stream."""
    header, meta = read_header_and_metadata(stream)
    return ContainerInfo(
        code_id=header.code_id,
        format_version=header.format_version,
        filename=meta["filename"],
        mime_type=meta["mime_type"],
        original_size=header.original_size,
        chunk_count=header.chunk_count,
        chunk_size=header.chunk_size,
        compressed=meta.get("compression") == "zlib",
        encrypted=bool(header.flags & FLAG_ENCRYPTED),
        ecc_enabled=header.ecc_parity_bytes > 0,
        ecc_parity_bytes=header.ecc_parity_bytes,
        mode=meta["mode"],
        created_at=meta["created_at"],
        metadata=meta,
    )


def inspect_file(nxc_path: Path) -> ContainerInfo:
    with Path(nxc_path).open("rb") as f:
        return inspect_container(f)


def decode_stream(
    in_stream: BinaryIO,
    out_stream: BinaryIO,
    password: str | None = None,
    progress_cb: ProgressCallback | None = None,
) -> DecodeResult:
    """Decode, repair (if ECC enabled), decrypt, and SHA-256-verify an `.nxc` stream."""
    header, meta = read_header_and_metadata(in_stream)
    info = ContainerInfo(
        code_id=header.code_id,
        format_version=header.format_version,
        filename=meta["filename"],
        mime_type=meta["mime_type"],
        original_size=header.original_size,
        chunk_count=header.chunk_count,
        chunk_size=header.chunk_size,
        compressed=meta.get("compression") == "zlib",
        encrypted=bool(header.flags & FLAG_ENCRYPTED),
        ecc_enabled=header.ecc_parity_bytes > 0,
        ecc_parity_bytes=header.ecc_parity_bytes,
        mode=meta["mode"],
        created_at=meta["created_at"],
        metadata=meta,
    )

    enc_ctx: EncryptionContext | None = None
    if info.encrypted:
        enc_desc = meta.get("encryption")
        if not enc_desc:
            raise DecryptionError("Container flagged as encrypted but missing encryption descriptor.")
        enc_ctx = EncryptionContext.from_descriptor(password or "", enc_desc)

    hasher = hashlib.sha256()
    bytes_written = 0
    total_corrected = 0

    if progress_cb:
        progress_cb(0, header.original_size, "decoding")

    for expected_idx in range(header.chunk_count):
        ch: NXCChunkHeader = read_chunk_header(in_stream)
        if ch.chunk_index != expected_idx:
            raise FormatError(
                f"Chunk ordering error: expected chunk {expected_idx}, got {ch.chunk_index}."
            )
        if ch.raw_len > header.chunk_size:
            raise FormatError(
                f"Chunk {expected_idx} raw_len ({ch.raw_len}) exceeds header chunk_size ({header.chunk_size})."
            )
        # Guard against absurd stored_len allocations on corrupted headers
        max_reasonable = header.chunk_size + 65536
        if ch.stored_len > max_reasonable:
            raise FormatError(
                f"Chunk {expected_idx} stored_len ({ch.stored_len}) exceeds safety bound."
            )

        payload = read_exact(in_stream, ch.stored_len, f"chunk {expected_idx} payload")
        (stored_crc,) = CHUNK_CRC_STRUCT.unpack(
            read_exact(in_stream, 4, f"chunk {expected_idx} CRC")
        )
        computed_crc = crc32(ch.pack() + payload)

        if ch.chunk_flags & CHUNK_FLAG_ECC:
            if header.ecc_parity_bytes <= 0:
                raise FormatError(f"Chunk {expected_idx} claims ECC parity but header ecc_parity_bytes=0.")
            parity_len = rs_expected_parity_len(len(payload), header.ecc_parity_bytes)
            parity = read_exact(in_stream, parity_len, f"chunk {expected_idx} ECC parity")
            if computed_crc != stored_crc:
                try:
                    repaired = rs_interleaved_decode(payload, parity, header.ecc_parity_bytes)
                except ReedSolomonError as exc:
                    raise IntegrityError(
                        f"Chunk {expected_idx} is corrupted beyond Reed-Solomon recovery: {exc}"
                    ) from exc
                payload = repaired.data
                total_corrected += repaired.corrected_symbols
                # Verify repaired payload matches CRC
                if crc32(ch.pack() + payload) != stored_crc:
                    raise IntegrityError(
                        f"Chunk {expected_idx} CRC still invalid after ECC attempt."
                    )
        else:
            if computed_crc != stored_crc:
                raise IntegrityError(
                    f"Chunk {expected_idx} CRC-32 mismatch (data damaged or tampered)."
                )

        if ch.chunk_flags & CHUNK_FLAG_ENCRYPTED:
            if enc_ctx is None:
                raise DecryptionError(
                    f"Chunk {expected_idx} is encrypted, but container header lacks encryption flag."
                )
            payload = enc_ctx.decrypt_chunk(
                payload, header.code_id_bytes, ch.chunk_index, ch.raw_len, ch.chunk_flags
            )
        elif enc_ctx is not None:
            raise FormatError(
                f"Chunk {expected_idx} is unencrypted inside an encrypted container."
            )

        if ch.chunk_flags & CHUNK_FLAG_COMPRESSED:
            try:
                decompressor = zlib.decompressobj()
                raw_chunk = decompressor.decompress(payload, ch.raw_len + 1)
                if not decompressor.eof or decompressor.unused_data:
                    raise FormatError(f"Chunk {expected_idx} zlib stream length invalid.")
            except zlib.error as exc:
                raise FormatError(f"Chunk {expected_idx} decompression failed: {exc}") from exc
        else:
            raw_chunk = payload

        if len(raw_chunk) != ch.raw_len:
            raise FormatError(
                f"Chunk {expected_idx} plaintext length mismatch: got {len(raw_chunk)}, expected {ch.raw_len}."
            )

        hasher.update(raw_chunk)
        out_stream.write(raw_chunk)
        bytes_written += len(raw_chunk)

        if progress_cb:
            progress_cb(bytes_written, header.original_size, "decoding")

    # Verify EOF footer
    footer = read_footer(in_stream)

    # Check for unexpected trailing garbage bytes
    trailing = in_stream.read(1)
    if trailing:
        raise FormatError("Unexpected trailing data after NEXCODE EOF footer.")

    if footer.original_size != header.original_size or bytes_written != footer.original_size:
        raise IntegrityError(
            f"Decoded byte count ({bytes_written}) does not match container size "
            f"(header={header.original_size}, footer={footer.original_size})."
        )
    if footer.chunk_count != header.chunk_count:
        raise IntegrityError(
            f"Footer chunk count ({footer.chunk_count}) does not match header ({header.chunk_count})."
        )

    actual_digest = hasher.digest()
    if actual_digest != footer.original_sha256:
        raise IntegrityError(
            f"SHA-256 verification failed! Expected {footer.original_sha256.hex()}, "
            f"got {actual_digest.hex()}."
        )

    if progress_cb:
        progress_cb(bytes_written, header.original_size, "verified")

    return DecodeResult(
        info=info,
        original_sha256=actual_digest.hex(),
        verified=True,
        bytes_written=bytes_written,
        corrected_symbols=total_corrected,
    )


def decode_file(
    nxc_path: Path,
    output_path: Path,
    password: str | None = None,
    progress_cb: ProgressCallback | None = None,
) -> DecodeResult:
    """Decode an `.nxc` file safely via a temp file so failed verification leaves no output."""
    nxc_path = Path(nxc_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(output_path.suffix + ".verify_tmp")

    try:
        with nxc_path.open("rb") as fin, tmp_path.open("wb") as fout:
            result = decode_stream(fin, fout, password=password, progress_cb=progress_cb)
            fout.flush()
            os.fsync(fout.fileno())
        os.replace(tmp_path, output_path)
        result.output_path = output_path
        return result
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
