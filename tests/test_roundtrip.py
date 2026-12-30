"""Round-trip encode/decode tests across all file categories, empty files, and large streaming files."""

from __future__ import annotations

import hashlib
import os
import tracemalloc
from pathlib import Path

import pytest

from nexcode.decoder import decode_file
from nexcode.encoder import EncodeOptions, encode_file

# Representative headers/payloads for every required file category + extensionless binary
SAMPLE_FILES = [
    ("doc.pdf", b"%PDF-1.7\n1 0 obj<<>>endobj\n%%EOF"),
    ("photo.jpg", b"\xff\xd8\xff\xe0\x00\x10JFIF" + os.urandom(512)),
    ("picture.jpeg", b"\xff\xd8\xff\xe1" + os.urandom(256)),
    ("graphic.png", b"\x89PNG\r\n\x1a\n" + os.urandom(512)),
    ("image.webp", b"RIFF\x24\x00\x00\x00WEBP" + os.urandom(256)),
    ("clip.mp4", b"\x00\x00\x00\x18ftypmp42" + os.urandom(1024)),
    ("movie.mkv", b"\x1a\x45\xdf\xa3" + os.urandom(1024)),
    ("video.avi", b"RIFF\x24\x00\x00\x00AVI " + os.urandom(512)),
    ("quick.mov", b"\x00\x00\x00\x14ftypqt  " + os.urandom(512)),
    ("track.mp3", b"ID3\x04\x00\x00" + os.urandom(512)),
    ("audio.wav", b"RIFF\x24\x00\x00\x00WAVEfmt " + os.urandom(512)),
    ("lossless.flac", b"fLaC\x00\x00\x00\x22" + os.urandom(512)),
    ("archive.zip", b"PK\x03\x04" + os.urandom(512)),
    ("archive.rar", b"Rar!\x1a\x07\x01\x00" + os.urandom(512)),
    ("archive.7z", b"7z\xbc\xaf\x27\x1c" + os.urandom(512)),
    ("legacy.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + os.urandom(256)),
    ("modern.docx", b"PK\x03\x04[Content_Types].xml" + os.urandom(256)),
    ("sheet.xlsx", b"PK\x03\x04xl/workbook.xml" + os.urandom(256)),
    ("deck.pptx", b"PK\x03\x04ppt/presentation.xml" + os.urandom(256)),
    ("notes.txt", b"Universal NEXCODE text test \xe2\x9c\x93\n" * 50),
    ("data.csv", b"id,name,value\n1,alpha,10.5\n2,beta,20.0\n" * 30),
    ("config.json", b'{"app":"NEXCODE","version":"0.1","ok":true}'),
    ("binary.exe", b"MZ\x90\x00\x03\x00\x00\x00" + os.urandom(1024)),
    ("no_extension_blob", os.urandom(777)),
]


@pytest.mark.parametrize("filename,content", SAMPLE_FILES)
def test_all_file_categories_exact_roundtrip(tmp_path: Path, filename: str, content: bytes) -> None:
    src = tmp_path / filename
    nxc = tmp_path / f"{filename}.nxc"
    dst = tmp_path / f"recovered_{filename}"
    src.write_bytes(content)

    enc_res = encode_file(src, nxc, EncodeOptions(compress=True, chunk_size=4096))
    dec_res = decode_file(nxc, dst)

    assert dec_res.verified is True
    assert dec_res.original_sha256 == hashlib.sha256(content).hexdigest()
    assert enc_res.original_sha256 == dec_res.original_sha256
    assert dst.read_bytes() == content


def test_empty_file_roundtrip(tmp_path: Path) -> None:
    src = tmp_path / "empty.bin"
    nxc = tmp_path / "empty.nxc"
    dst = tmp_path / "empty_out.bin"
    src.write_bytes(b"")

    enc_res = encode_file(src, nxc)
    dec_res = decode_file(nxc, dst)

    assert enc_res.chunk_count == 0
    assert dec_res.verified is True
    assert dec_res.bytes_written == 0
    assert dst.read_bytes() == b""
    assert dec_res.original_sha256 == hashlib.sha256(b"").hexdigest()


def test_encrypted_and_ecc_roundtrip(tmp_path: Path) -> None:
    content = b"Top secret binary payload \x00\xff" * 400
    src = tmp_path / "secret.bin"
    nxc = tmp_path / "secret.nxc"
    dst = tmp_path / "secret_out.bin"
    src.write_bytes(content)

    encode_file(
        src,
        nxc,
        EncodeOptions(
            chunk_size=4096,
            compress=True,
            password="Strong!TestPassword#2026",
            enable_ecc=True,
            ecc_parity_bytes=16,
        ),
    )

    dec_res = decode_file(nxc, dst, password="Strong!TestPassword#2026")
    assert dec_res.verified is True
    assert dst.read_bytes() == content


def test_large_streaming_bounded_memory(tmp_path: Path) -> None:
    """Encode & decode a 12 MB file with 256 KiB chunks verifying RAM stays well below file size."""
    src = tmp_path / "large_12mb.bin"
    nxc = tmp_path / "large_12mb.nxc"
    dst = tmp_path / "large_12mb_out.bin"

    hasher = hashlib.sha256()
    block = os.urandom(64 * 1024)
    with src.open("wb") as f:
        for i in range(192):  # 12 MiB
            # Slight variation per block so compression stays realistic
            chunk = i.to_bytes(4, "big") + block[4:]
            f.write(chunk)
            hasher.update(chunk)
    expected_sha = hasher.hexdigest()

    tracemalloc.start()
    enc_res = encode_file(src, nxc, EncodeOptions(chunk_size=256 * 1024, compress=False))
    _, enc_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    dec_res = decode_file(nxc, dst)
    _, dec_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert enc_res.original_sha256 == expected_sha
    assert dec_res.original_sha256 == expected_sha
    assert dec_res.verified is True
    assert dst.stat().st_size == 12 * 1024 * 1024
    # Peak Python heap must stay strictly bounded (< 6 MB for a 12 MB file!)
    assert enc_peak < 6 * 1024 * 1024
    assert dec_peak < 6 * 1024 * 1024
