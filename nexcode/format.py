"""NXC v1/v2 Binary Container Specification — packing, unpacking, and strict validation.

Container layout (fixed 64-byte header, zero extra overhead in v2):
  [64-byte Header] [Metadata JSON UTF-8] [Chunk 0] [Chunk 1] ... [Chunk N-1] [64-byte Footer]

In v2 (`magic = NXC\\x02\\r\\n\\x1a\\n`, `version = 2`), byte offset 34 stores the
selected compression algorithm ID (`0=none`, `1=zlib`, `2=zstd`, `3=lzma`).
Existing v1 containers remain fully decodable (byte offset 34 = 0, zlib flag).
"""

from __future__ import annotations

import json
import struct
import uuid
from dataclasses import dataclass
from typing import Any, BinaryIO

from .constants import (
    CHUNK_HEADER_SIZE,
    CHUNK_MAGIC,
    COMP_ID_TO_NAME,
    COMP_NONE,
    COMP_ZLIB,
    FLAG_COMPRESSED,
    FOOTER_END_MAGIC,
    FOOTER_MAGIC,
    FOOTER_SIZE,
    HEADER_SIZE,
    MAX_METADATA_BYTES,
    NXC_FORMAT_VERSION,
    NXC_FORMAT_VERSION_V1,
    NXC_MAGIC,
    NXC_MAGIC_V1,
)
from .ecc import crc32
from .security import SecurityError, validate_metadata

# v2 header packs compression_alg (uint8) + reserved (uint8) in offsets 34..35 (still exact 64 bytes!)
HEADER_STRUCT = struct.Struct(">8sHH16sIHBBQQIII")
CHUNK_HEADER_STRUCT = struct.Struct(">4sQIIB3s")
CHUNK_CRC_STRUCT = struct.Struct(">I")
FOOTER_STRUCT = struct.Struct(">8s32sQQI4s")

assert HEADER_STRUCT.size == HEADER_SIZE
assert CHUNK_HEADER_STRUCT.size == CHUNK_HEADER_SIZE
assert FOOTER_STRUCT.size == FOOTER_SIZE


class FormatError(ValueError):
    """Raised when an NXC container is malformed, truncated, or corrupted."""


class UnsupportedVersionError(FormatError):
    """Raised when an NXC container uses an unsupported format version."""


def format_code_id(code_id_bytes: bytes) -> str:
    """Format a 16-byte UUID into the canonical NEXCODE ID string."""
    u = uuid.UUID(bytes=code_id_bytes)
    return f"NXC-{str(u).upper()}"


def parse_code_id(code_id_str: str) -> bytes:
    """Parse canonical `NXC-UUID` string back into 16 raw bytes."""
    raw = code_id_str.strip().upper()
    if raw.startswith("NXC-"):
        raw = raw[4:]
    return uuid.UUID(raw).bytes


@dataclass
class NXCHeader:
    format_version: int
    flags: int
    code_id_bytes: bytes
    chunk_size: int
    ecc_parity_bytes: int
    original_size: int
    chunk_count: int
    metadata_len: int
    meta_crc32: int
    compression_alg: int = COMP_NONE

    @property
    def code_id(self) -> str:
        return format_code_id(self.code_id_bytes)

    @property
    def compression_name(self) -> str:
        return COMP_ID_TO_NAME.get(self.compression_alg, "unknown")

    def pack(self) -> bytes:
        magic = NXC_MAGIC if self.format_version == NXC_FORMAT_VERSION else NXC_MAGIC_V1
        comp_byte = self.compression_alg if self.format_version >= 2 else 0
        prefix = struct.pack(
            ">8sHH16sIHBBQQI",
            magic,
            self.format_version,
            self.flags,
            self.code_id_bytes,
            self.chunk_size,
            self.ecc_parity_bytes,
            comp_byte,
            0,
            self.original_size,
            self.chunk_count,
            self.metadata_len,
        )
        hdr_crc = crc32(prefix)
        return prefix + struct.pack(">II", hdr_crc, self.meta_crc32)


@dataclass
class NXCChunkHeader:
    chunk_index: int
    raw_len: int
    stored_len: int
    chunk_flags: int

    def pack(self) -> bytes:
        return CHUNK_HEADER_STRUCT.pack(
            CHUNK_MAGIC,
            self.chunk_index,
            self.raw_len,
            self.stored_len,
            self.chunk_flags,
            b"\x00\x00\x00",
        )


@dataclass
class NXCFooter:
    original_sha256: bytes
    original_size: int
    chunk_count: int

    def pack(self) -> bytes:
        prefix = struct.pack(
            ">8s32sQQ",
            FOOTER_MAGIC,
            self.original_sha256,
            self.original_size,
            self.chunk_count,
        )
        return prefix + struct.pack(">I4s", crc32(prefix), FOOTER_END_MAGIC)


def serialize_metadata(meta: dict[str, Any]) -> bytes:
    validated = validate_metadata(dict(meta))
    raw = json.dumps(validated, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_METADATA_BYTES:
        raise FormatError(f"Metadata too large: {len(raw)} > {MAX_METADATA_BYTES}")
    return raw


def read_exact(stream: BinaryIO, n: int, label: str = "data") -> bytes:
    """Read exactly `n` bytes from a binary stream or raise FormatError on EOF."""
    chunks: list[bytes] = []
    remaining = n
    while remaining > 0:
        piece = stream.read(remaining)
        if not piece:
            raise FormatError(
                f"Unexpected end of NEXCODE container while reading {label} "
                f"(missing {remaining} of {n} bytes)."
            )
        chunks.append(piece)
        remaining -= len(piece)
    return b"".join(chunks)


def read_header_and_metadata(stream: BinaryIO) -> tuple[NXCHeader, dict[str, Any]]:
    """Read and strictly verify the 64-byte NXC v1/v2 header and JSON metadata block."""
    raw_header = read_exact(stream, HEADER_SIZE, "header")
    (
        magic,
        version,
        flags,
        code_id_bytes,
        chunk_size,
        ecc_parity_bytes,
        comp_alg,
        reserved,
        original_size,
        chunk_count,
        metadata_len,
        header_crc,
        meta_crc,
    ) = HEADER_STRUCT.unpack(raw_header)

    if magic[:3] != b"NXC":
        raise FormatError("Not a valid NEXCODE container (bad magic signature).")

    is_v1 = magic == NXC_MAGIC_V1 and version == NXC_FORMAT_VERSION_V1
    is_v2 = magic == NXC_MAGIC and version == NXC_FORMAT_VERSION
    if not (is_v1 or is_v2):
        raise UnsupportedVersionError(
            f"Unsupported NEXCODE format version {version} (this decoder supports v1 and v2)."
        )

    expected_crc = crc32(raw_header[:56])
    if header_crc != expected_crc:
        raise FormatError(
            f"Header CRC-32 mismatch (got 0x{header_crc:08X}, expected 0x{expected_crc:08X}). "
            "Container header is corrupted."
        )

    if reserved != 0:
        raise FormatError("Unexpected non-zero reserved header field.")
    if is_v1:
        if comp_alg != 0:
            raise FormatError("Unexpected non-zero reserved header field in v1 container.")
        effective_comp = COMP_ZLIB if (flags & FLAG_COMPRESSED) else COMP_NONE
    else:
        if comp_alg not in COMP_ID_TO_NAME:
            raise FormatError(f"Unsupported compression algorithm ID {comp_alg} in v2 header.")
        effective_comp = comp_alg

    if chunk_size <= 0:
        raise FormatError("Invalid chunk size in container header.")
    if metadata_len == 0 or metadata_len > MAX_METADATA_BYTES:
        raise FormatError(f"Invalid metadata length: {metadata_len}")
    if original_size == 0 and chunk_count != 0:
        raise FormatError("Inconsistent header: zero original size with non-zero chunk count.")
    if original_size > 0 and chunk_count == 0:
        raise FormatError("Inconsistent header: non-zero original size with zero chunk count.")

    raw_meta = read_exact(stream, metadata_len, "metadata")
    actual_meta_crc = crc32(raw_meta)
    if actual_meta_crc != meta_crc:
        raise FormatError(
            f"Metadata CRC-32 mismatch (got 0x{actual_meta_crc:08X}, expected 0x{meta_crc:08X})."
        )

    try:
        meta = json.loads(raw_meta.decode("utf-8"))
    except Exception as exc:
        raise FormatError(f"Metadata is not valid UTF-8 JSON: {exc}") from exc

    try:
        meta = validate_metadata(meta)
    except SecurityError as exc:
        raise FormatError(f"Metadata validation failed: {exc}") from exc

    header = NXCHeader(
        format_version=version,
        flags=flags,
        code_id_bytes=code_id_bytes,
        chunk_size=chunk_size,
        ecc_parity_bytes=ecc_parity_bytes,
        original_size=original_size,
        chunk_count=chunk_count,
        metadata_len=metadata_len,
        meta_crc32=meta_crc,
        compression_alg=effective_comp,
    )
    return header, meta


def read_chunk_header(stream: BinaryIO) -> NXCChunkHeader:
    raw = read_exact(stream, CHUNK_HEADER_SIZE, "chunk header")
    magic, chunk_index, raw_len, stored_len, chunk_flags, reserved = CHUNK_HEADER_STRUCT.unpack(raw)
    if magic != CHUNK_MAGIC:
        raise FormatError(f"Invalid chunk magic at index {chunk_index}: {magic!r}")
    if reserved != b"\x00\x00\x00":
        raise FormatError("Invalid reserved bytes in chunk header.")
    return NXCChunkHeader(
        chunk_index=chunk_index,
        raw_len=raw_len,
        stored_len=stored_len,
        chunk_flags=chunk_flags,
    )


def read_footer(stream: BinaryIO) -> NXCFooter:
    raw = read_exact(stream, FOOTER_SIZE, "EOF footer (encoding may have been interrupted)")
    footer_magic, digest, original_size, chunk_count, footer_crc, end_magic = FOOTER_STRUCT.unpack(raw)
    if footer_magic != FOOTER_MAGIC or end_magic != FOOTER_END_MAGIC:
        raise FormatError(
            "Missing or corrupted EOF footer. The container may be truncated or interrupted during encoding."
        )
    expected_crc = crc32(raw[:56])
    if footer_crc != expected_crc:
        raise FormatError(
            f"Footer CRC-32 mismatch (got 0x{footer_crc:08X}, expected 0x{expected_crc:08X})."
        )
    return NXCFooter(original_sha256=digest, original_size=original_size, chunk_count=chunk_count)
