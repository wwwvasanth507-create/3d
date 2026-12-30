"""Tests for GF(2^8) Reed-Solomon ECC and NXC v1 binary header/footer rules."""

from __future__ import annotations

import io
import os

import pytest

from nexcode.ecc import (
    ReedSolomonError,
    rs_decode_block,
    rs_encode_block,
    rs_frame_decode,
    rs_frame_encode,
    rs_interleaved_decode,
    rs_interleaved_encode,
)
from nexcode.format import UnsupportedVersionError, read_header_and_metadata


def test_rs_single_block_roundtrip_and_repair() -> None:
    data = b"NEXCODE Universal File-to-Code Engineering Test Payload!"
    nsym = 16  # repairs up to 8 byte errors
    parity = rs_encode_block(data, nsym)
    cw = bytearray(data + parity)

    # Corrupt 8 bytes across data and parity
    for idx in (0, 5, 12, 20, 33, 55, len(cw) - 4, len(cw) - 1):
        cw[idx] ^= 0xA5

    res = rs_decode_block(bytes(cw), nsym)
    assert res.data == data
    assert res.corrected_symbols == 8


def test_rs_single_block_exceeding_capacity_fails() -> None:
    data = b"Test payload for error overflow detection"
    nsym = 8  # max 4 errors
    cw = bytearray(data + rs_encode_block(data, nsym))
    for idx in (0, 2, 4, 6, 8):  # 5 corrupted bytes
        cw[idx] ^= 0xFF
    with pytest.raises(ReedSolomonError):
        rs_decode_block(bytes(cw), nsym)


def test_rs_interleaved_frame_burst_recovery() -> None:
    # Multi-block payload (> 1 KB) with a contiguous burst error
    data = os.urandom(1100)
    nsym = 24  # 12 errors per codeword across 5 interleaved codewords
    encoded = bytearray(rs_frame_encode(data, nsym))

    # Wipe out a contiguous burst of 40 bytes (spreads to ~8 errors per codeword!)
    for i in range(100, 140):
        encoded[i] ^= 0x5A

    res = rs_frame_decode(bytes(encoded), len(data), nsym)
    assert res.data == data
    assert res.corrected_symbols > 0


def test_rs_separate_parity_stream() -> None:
    data = os.urandom(600)
    nsym = 16
    parity = rs_interleaved_encode(data, nsym)
    damaged = bytearray(data)
    damaged[3] ^= 0x33
    damaged[300] ^= 0x77
    res = rs_interleaved_decode(bytes(damaged), parity, nsym)
    assert res.data == data
    assert res.corrected_symbols == 2


def test_unsupported_version_rejected() -> None:
    # Magic prefix "NXC" with version 99
    bad = b"NXC\x63\r\n\x1a\n" + (99).to_bytes(2, "big") + b"\x00" * 54
    with pytest.raises(UnsupportedVersionError):
        read_header_and_metadata(io.BytesIO(bad))
