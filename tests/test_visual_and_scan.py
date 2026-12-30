"""Tests for Mode A single visual codes, Mode B multi-tile scanning, rotation, noise, and missing segments."""

from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path

import cv2
import numpy as np
import pytest

from nexcode.decoder import decode_stream
from nexcode.encoder import EncodeOptions, encode_file
from nexcode.scanner import IncompleteCodeError, ScanError, reassemble_tiles, scan_image_file
from nexcode.visual import generate_visual_for_nxc


@pytest.mark.parametrize("profile", ["compact", "standard", "dense", "ultra"])
def test_mode_a_single_visual_all_profiles(tmp_path: Path, profile: str) -> None:
    src = tmp_path / "note.txt"
    nxc = tmp_path / "note.nxc"
    content = b"NEXCODE visual profile test: " + profile.encode() + b"!"
    src.write_bytes(content)

    enc = encode_file(src, nxc, EncodeOptions(compress=True, visual_profile=profile))
    vis = generate_visual_for_nxc(
        nxc_path=nxc,
        out_dir=tmp_path / f"vis_{profile}",
        code_id=enc.code_id,
        filename=enc.filename,
        original_size=enc.original_size,
        sha256_hex=enc.original_sha256,
        profile=profile,
        include_caption=True,
    )
    assert vis.mode == "SINGLE"
    assert vis.total_tiles == 1
    assert vis.tiles_generated is True

    tile = scan_image_file(vis.tiles[0].path)
    assert tile.code_id == enc.code_id
    out = io.BytesIO()
    dec = decode_stream(io.BytesIO(tile.payload), out)
    assert dec.verified is True
    assert out.getvalue() == content


def test_mode_b_segmented_visual_out_of_order_and_missing(tmp_path: Path) -> None:
    # ~3.2 KiB random bytes forces multiple Mode B tiles even in standard profile
    content = os.urandom(3200)
    src = tmp_path / "random.bin"
    nxc = tmp_path / "random.nxc"
    src.write_bytes(content)

    enc = encode_file(src, nxc, EncodeOptions(compress=False, visual_profile="standard"))
    vis = generate_visual_for_nxc(
        nxc_path=nxc,
        out_dir=tmp_path / "vis_seg",
        code_id=enc.code_id,
        filename=enc.filename,
        original_size=enc.original_size,
        sha256_hex=enc.original_sha256,
        profile="standard",
        include_caption=True,
    )
    assert vis.mode == "SEGMENTED"
    assert vis.total_tiles >= 3
    assert vis.zip_path is not None and vis.zip_path.exists()
    assert vis.contact_sheet_path is not None and vis.contact_sheet_path.exists()

    # Scan tiles in reverse order to prove order-independent reassembly
    scanned = [scan_image_file(t.path) for t in reversed(vis.tiles)]
    code_id, container_bytes, _ = reassemble_tiles(scanned)
    assert code_id == enc.code_id

    out = io.BytesIO()
    dec = decode_stream(io.BytesIO(container_bytes), out)
    assert dec.verified is True
    assert dec.original_sha256 == hashlib.sha256(content).hexdigest()
    assert out.getvalue() == content

    # Drop one segment -> must raise clear IncompleteCodeError
    with pytest.raises(IncompleteCodeError):
        reassemble_tiles(scanned[1:])


def test_visual_scan_survives_rotations_and_jpeg_compression(tmp_path: Path) -> None:
    content = b"Rotation & JPEG resilience verification payload."
    src = tmp_path / "rot.txt"
    nxc = tmp_path / "rot.nxc"
    src.write_bytes(content)

    enc = encode_file(src, nxc, EncodeOptions(compress=True, visual_profile="standard"))
    vis = generate_visual_for_nxc(
        nxc_path=nxc,
        out_dir=tmp_path / "vis_rot",
        code_id=enc.code_id,
        filename=enc.filename,
        original_size=enc.original_size,
        sha256_hex=enc.original_sha256,
        profile="standard",
        include_caption=False,
    )
    img = cv2.imread(str(vis.tiles[0].path))

    for rot_flag in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180, cv2.ROTATE_90_COUNTERCLOCKWISE):
        rotated = cv2.rotate(img, rot_flag)
        rot_path = tmp_path / f"rot_{rot_flag}.jpg"
        # Save with JPEG compression (quality 82)
        cv2.imwrite(str(rot_path), rotated, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        tile = scan_image_file(rot_path)
        assert tile.code_id == enc.code_id
        out = io.BytesIO()
        dec = decode_stream(io.BytesIO(tile.payload), out)
        assert out.getvalue() == content


def test_visual_scan_rejects_mixed_code_ids(tmp_path: Path) -> None:
    tiles = []
    for name in ("a.txt", "b.txt"):
        p = tmp_path / name
        n = tmp_path / f"{name}.nxc"
        p.write_bytes(b"hello " + name.encode())
        enc = encode_file(p, n)
        vis = generate_visual_for_nxc(
            n, tmp_path / f"v_{name}", enc.code_id, name, enc.original_size, enc.original_sha256
        )
        tiles.append(scan_image_file(vis.tiles[0].path))
    with pytest.raises(ScanError, match="Mixed NEXCODE"):
        reassemble_tiles(tiles)


def test_visual_scan_survives_slight_perspective_warp(tmp_path: Path) -> None:
    content = b"Perspective homography warp test payload!"
    src = tmp_path / "persp.txt"
    nxc = tmp_path / "persp.nxc"
    src.write_bytes(content)

    enc = encode_file(src, nxc, EncodeOptions(compress=True, visual_profile="standard"))
    vis = generate_visual_for_nxc(
        nxc, tmp_path / "v_persp", enc.code_id, enc.filename, enc.original_size, enc.original_sha256,
        profile="standard", include_caption=False
    )
    assert vis.total_tiles == 1
    img = cv2.imread(str(vis.tiles[0].path))
    h, w = img.shape[:2]
    src_pts = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst_pts = np.float32([[w * 0.05, h * 0.06], [w * 0.94, h * 0.03], [w * 0.96, h * 0.95], [w * 0.03, h * 0.92]])
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(img, M, (w, h), borderValue=(255, 255, 255))
    wp = tmp_path / "warped.png"
    cv2.imwrite(str(wp), warped)

    tile = scan_image_file(wp)
    out = io.BytesIO()
    decode_stream(io.BytesIO(tile.payload), out)
    assert out.getvalue() == content
