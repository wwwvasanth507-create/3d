"""Tests for NEXCODE v0.2 real compression engine, honest size metrics, v1 compat, and CLI."""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

import pytest

from nexcode.compression import select_compression
from nexcode.constants import COMP_LZMA, COMP_NONE, COMP_ZLIB, COMP_ZSTD, FLAG_COMPRESSED, NXC_FORMAT_VERSION_V1
from nexcode.decoder import decode_file, decode_stream, inspect_file
from nexcode.ecc import crc32
from nexcode.encoder import EncodeOptions, encode_file
from nexcode.format import NXCHeader, serialize_metadata


def _make_sample_docx() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types>" + "<Override/>" * 100 + "</Types>")
        zf.writestr("word/document.xml", "<w:document>" + "<w:p>NEXCODE test paragraph.</w:p>" * 80 + "</w:document>")
    return buf.getvalue()


def _make_sample_zip_incompressible() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("random.bin", os.urandom(16 * 1024))
    return buf.getvalue()


REQUIRED_FORMATS = [
    ("report.txt", (b"NEXCODE v0.2 compression benchmark line with repeating structure.\n" * 600), True),
    ("document.pdf", b"%PDF-1.7\n" + (b"1 0 obj << /Type /Page /Contents 2 0 R >> endobj\n" * 200) + b"%%EOF", True),
    ("photo.png", b"\x89PNG\r\n\x1a\n" + os.urandom(16 * 1024), False),
    ("photo.jpg", b"\xff\xd8\xff\xe0\x00\x10JFIF" + os.urandom(16 * 1024), False),
    ("video.mp4", b"\x00\x00\x00\x18ftypmp42" + os.urandom(24 * 1024), False),
    ("video.mkv", b"\x1a\x45\xdf\xa3" + os.urandom(24 * 1024), False),
    ("archive.zip", _make_sample_zip_incompressible(), False),
    ("paper.docx", _make_sample_docx(), False),
]


@pytest.mark.parametrize("filename,content,expect_smaller", REQUIRED_FORMATS)
def test_v2_required_formats_roundtrip_and_honest_metrics(
    tmp_path: Path, filename: str, content: bytes, expect_smaller: bool
) -> None:
    src = tmp_path / filename
    nxc = tmp_path / f"{filename}.nxc"
    dst = tmp_path / f"recovered_{filename}"
    src.write_bytes(content)

    enc = encode_file(src, nxc, EncodeOptions(compress=True, compression_strategy="auto"))
    dec = decode_file(nxc, dst)

    expected_sha = hashlib.sha256(content).hexdigest()
    assert enc.format_version == 2
    assert enc.original_sha256 == expected_sha
    assert dec.original_sha256 == expected_sha
    assert dec.verified is True
    assert dst.read_bytes() == content

    # Verify exact honest compression formula: (1 - container_size / original_size) * 100
    expected_pct = round((1.0 - enc.container_size / enc.original_size) * 100.0, 2)
    assert enc.compression_percentage == expected_pct
    assert enc.is_smaller_than_original is (enc.container_size < enc.original_size)
    assert enc.encoding_overhead_bytes == enc.container_size - enc.compressed_payload_size
    assert enc.processing_time_ms >= 0.0

    # Confirm header byte 34 stores the exact selected algorithm ID
    info = inspect_file(nxc)
    assert info.compression_alg == enc.compression_alg

    if expect_smaller:
        assert enc.is_smaller_than_original is True
        assert enc.compression_percentage > 0.0
    else:
        # Never claim false compression on incompressible/random binary!
        if not enc.is_smaller_than_original:
            assert enc.compression_percentage <= 0.0


def test_highly_compressible_vs_already_compressed_algorithms(tmp_path: Path) -> None:
    # 1. Highly compressible text: should strongly compress via zstd / lzma / zlib
    text = (b"Alpha Beta Gamma Delta Epsilon Zeta Eta Theta.\n" * 1500)
    t_choice = select_compression(text[:65536], "text/plain", len(text), strategy="auto")
    assert t_choice.alg_id in {COMP_ZSTD, COMP_ZLIB, COMP_LZMA}
    assert t_choice.sample_compressed_bytes < len(text[:65536])

    # Explicit strategies (zstd, zlib, lzma, none) all round-trip byte-for-byte
    src = tmp_path / "text.txt"
    src.write_bytes(text)
    for strat in ("zstd", "zlib", "lzma", "none"):
        nxc = tmp_path / f"text_{strat}.nxc"
        dst = tmp_path / f"text_{strat}_out.txt"
        enc = encode_file(src, nxc, EncodeOptions(compress=(strat != "none"), compression_strategy=strat))
        dec = decode_file(nxc, dst)
        assert dec.verified is True
        assert dst.read_bytes() == text
        assert enc.compression_alg == strat
        if strat != "none":
            assert enc.is_smaller_than_original is True
            assert enc.compression_percentage > 80.0
        else:
            assert enc.is_smaller_than_original is False

    # 2. Already-compressed JPG (random high-entropy payload): must choose COMP_NONE losslessly
    jpg = b"\xff\xd8\xff\xe0\x00\x10JFIF" + os.urandom(32 * 1024)
    j_choice = select_compression(jpg[:32768], "image/jpeg", len(jpg), strategy="auto")
    assert j_choice.content_category == "already_compressed"
    assert j_choice.alg_id == COMP_NONE
    assert "lossless" in j_choice.reason.lower()


def test_backward_compatibility_with_nxc_v1_container(tmp_path: Path) -> None:
    """Ensure existing NXC v1 containers decode cleanly in v0.2 while preserving code_id."""
    import zlib
    from nexcode.format import CHUNK_CRC_STRUCT, NXCChunkHeader, NXCFooter

    payload = b"Legacy NXC v1 container payload!" * 20
    compressed = zlib.compress(payload)
    cid_bytes = uuid.uuid4().bytes
    meta = {
        "app_version": "0.1",
        "compression": "zlib",
        "created_at": "2026-12-29T00:00:00+00:00",
        "encryption": None,
        "filename": "legacy_v1.txt",
        "mime_type": "text/plain",
        "mode": "SINGLE",
    }
    meta_bytes = serialize_metadata(meta)
    header = NXCHeader(
        format_version=NXC_FORMAT_VERSION_V1,
        flags=FLAG_COMPRESSED,
        code_id_bytes=cid_bytes,
        chunk_size=65536,
        ecc_parity_bytes=0,
        original_size=len(payload),
        chunk_count=1,
        metadata_len=len(meta_bytes),
        meta_crc32=crc32(meta_bytes),
        compression_alg=COMP_NONE,  # v1 leaves header byte 34 = 0
    )
    ch = NXCChunkHeader(chunk_index=0, raw_len=len(payload), stored_len=len(compressed), chunk_flags=1).pack()
    crc = CHUNK_CRC_STRUCT.pack(crc32(ch + compressed))
    footer = NXCFooter(
        original_sha256=hashlib.sha256(payload).digest(),
        original_size=len(payload),
        chunk_count=1,
    ).pack()
    v1_bytes = header.pack() + meta_bytes + ch + compressed + crc + footer

    out = io.BytesIO()
    res = decode_stream(io.BytesIO(v1_bytes), out)
    assert res.verified is True
    assert res.info.format_version == 1
    assert res.info.code_id == header.code_id
    assert res.info.compression_alg == "zlib"
    assert out.getvalue() == payload


def test_offline_cli_encode_inspect_decode(tmp_path: Path) -> None:
    src = tmp_path / "cli_sample.txt"
    nxc = tmp_path / "cli_sample.nxc"
    dst = tmp_path / "cli_recovered.txt"
    content = b"CLI offline bounded-memory test!\n" * 300
    src.write_bytes(content)

    r_enc = subprocess.run(
        [sys.executable, "-m", "nexcode.cli", "encode", str(src), str(nxc), "--strategy", "zstd"],
        capture_output=True, text=True, check=True,
    )
    enc_json = json.loads(r_enc.stdout)
    assert enc_json["compression_alg"] == "zstd"
    assert enc_json["is_smaller_than_original"] is True

    r_insp = subprocess.run(
        [sys.executable, "-m", "nexcode.cli", "inspect", str(nxc)],
        capture_output=True, text=True, check=True,
    )
    insp_json = json.loads(r_insp.stdout)
    assert insp_json["code_id"] == enc_json["code_id"]

    r_dec = subprocess.run(
        [sys.executable, "-m", "nexcode.cli", "decode", str(nxc), str(dst)],
        capture_output=True, text=True, check=True,
    )
    dec_json = json.loads(r_dec.stdout)
    assert dec_json["verified"] is True
    assert dst.read_bytes() == content
