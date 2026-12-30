"""Tests for corrupted containers, interrupted encoding, security checks, and offline decoding."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from nexcode.crypto import DecryptionError
from nexcode.decoder import IntegrityError, decode_file
from nexcode.encoder import EncodeOptions, EncodingCancelledError, encode_file
from nexcode.format import FormatError
from nexcode.security import SecurityError, can_preview_inline, safe_join, sanitize_filename


def test_corrupted_header_rejected(tmp_path: Path) -> None:
    src = tmp_path / "data.bin"
    nxc = tmp_path / "data.nxc"
    src.write_bytes(b"clean data" * 20)
    encode_file(src, nxc)

    raw = bytearray(nxc.read_bytes())
    raw[20] ^= 0xFF  # Corrupt inside header code_id
    nxc.write_bytes(bytes(raw))

    with pytest.raises(FormatError, match="CRC-32"):
        decode_file(nxc, tmp_path / "out.bin")


def test_corrupted_chunk_without_ecc_rejected(tmp_path: Path) -> None:
    src = tmp_path / "chunk.bin"
    nxc = tmp_path / "chunk.nxc"
    src.write_bytes(b"A" * 5000)
    encode_file(src, nxc, EncodeOptions(compress=False, enable_ecc=False))

    raw = bytearray(nxc.read_bytes())
    raw[len(raw) // 2] ^= 0x01  # Single bit flip in chunk payload
    nxc.write_bytes(bytes(raw))

    with pytest.raises(IntegrityError):
        decode_file(nxc, tmp_path / "out.bin")


def test_corrupted_chunk_with_ecc_repaired(tmp_path: Path) -> None:
    src = tmp_path / "ecc.bin"
    nxc = tmp_path / "ecc.nxc"
    content = b"Resilient payload! " * 120
    src.write_bytes(content)
    encode_file(src, nxc, EncodeOptions(compress=False, enable_ecc=True, ecc_parity_bytes=16))

    raw = bytearray(nxc.read_bytes())
    # Flip 2 bytes inside the middle of the chunk payload
    mid = len(raw) // 2
    raw[mid] ^= 0xAA
    raw[mid + 3] ^= 0x55
    nxc.write_bytes(bytes(raw))

    out = tmp_path / "ecc_out.bin"
    res = decode_file(nxc, out)
    assert res.verified is True
    assert res.corrected_symbols >= 2
    assert out.read_bytes() == content


def test_truncated_container_rejected(tmp_path: Path) -> None:
    src = tmp_path / "trunc.bin"
    nxc = tmp_path / "trunc.nxc"
    src.write_bytes(b"Truncate me" * 100)
    encode_file(src, nxc)

    raw = nxc.read_bytes()
    nxc.write_bytes(raw[:-20])  # Remove part of EOF footer

    with pytest.raises(FormatError):
        decode_file(nxc, tmp_path / "out.bin")


def test_wrong_password_rejected(tmp_path: Path) -> None:
    src = tmp_path / "pw.txt"
    nxc = tmp_path / "pw.nxc"
    src.write_text("secret message", encoding="utf-8")
    encode_file(src, nxc, EncodeOptions(password="correct-horse-battery"))

    with pytest.raises(DecryptionError):
        decode_file(nxc, tmp_path / "out.txt", password="wrong-password")


def test_interrupted_encoding_cleans_up_atomically(tmp_path: Path) -> None:
    src = tmp_path / "big.bin"
    nxc = tmp_path / "big.nxc"
    src.write_bytes(b"Z" * (512 * 1024))

    cancel = threading.Event()
    calls = 0

    def _cb(done: int, total: int, stage: str) -> None:
        nonlocal calls
        calls += 1
        if calls >= 2:
            cancel.set()

    with pytest.raises(EncodingCancelledError):
        encode_file(
            src,
            nxc,
            EncodeOptions(chunk_size=16 * 1024),
            progress_cb=_cb,
            cancel_event=cancel,
        )

    assert not nxc.exists()
    assert not nxc.with_suffix(".nxc.part").exists()


def test_security_filename_and_traversal_guards(tmp_path: Path) -> None:
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("..\\..\\windows\\system32\\cmd.exe") == "cmd.exe"
    assert sanitize_filename("CON.txt") == "file_CON.txt"
    assert sanitize_filename(".hidden") == "hidden"

    with pytest.raises(SecurityError):
        safe_join(tmp_path, "..", "escape.txt")

    # Never allow HTML, SVG, JS, or EXE inline previews
    assert can_preview_inline("text/html", "evil.html") is False
    assert can_preview_inline("image/svg+xml", "xss.svg") is False
    assert can_preview_inline("application/vnd.microsoft.portable-executable", "run.exe") is False
    assert can_preview_inline("text/plain", "notes.txt") is True
    assert can_preview_inline("image/png", "photo.png") is True


def test_offline_self_contained_decoding(tmp_path: Path) -> None:
    """Confirm a standalone `.nxc` decodes cleanly after moving to a fresh directory."""
    src = tmp_path / "doc.json"
    nxc_orig = tmp_path / "origin" / "doc.nxc"
    payload = b'{"offline": true, "self_contained": true}'
    src.write_bytes(payload)
    encode_file(src, nxc_orig)

    moved = tmp_path / "offline_usb" / "doc.nxc"
    moved.parent.mkdir(parents=True)
    moved.write_bytes(nxc_orig.read_bytes())

    out = tmp_path / "offline_out" / "doc.json"
    res = decode_file(moved, out)
    assert res.verified is True
    assert out.read_bytes() == payload
