"""OpenCV-based visual NEXCODE scanner and multi-segment reassembler.

Pipeline:
  1. Load image bytes via OpenCV and convert to grayscale.
  2. Threshold robustly (Otsu + adaptive fallback) to isolate the 4 nested 7x7 finder squares.
  3. Locate finder centroids via contour hierarchy (`RETR_TREE`, depth >= 2, square-like aspect).
  4. Order the 4 corner centroids, compute perspective homography, and warp into canonical space.
  5. Detect exact 0°/90°/180°/270° rotation via the Top-Left hollow center dot (plus header check).
  6. Sample each GxG module cleanly at cell centers (with 3x3 inner median sampling to reject edge blur).
  7. Unmask, run interleaved GF(2^8) Reed-Solomon decoding & error repair, and validate `NXVT` CRC-32.
  8. Reassemble Mode B segmented tiles strictly verifying `code_id`, continuity, and completeness.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np

from .constants import (
    VISUAL_PROFILES,
    VISUAL_RS_PARITY,
    VISUAL_TILE_HEADER_SIZE,
    VISUAL_TILE_MAGIC,
    VISUAL_TILE_VERSION,
)
from .ecc import ReedSolomonError, crc32, rs_frame_decode, rs_frame_expected_len
from .format import format_code_id
from .visual import FINDER_SIZE, MARGIN_MODULES, apply_matrix_mask, get_visual_capacity


class ScanError(ValueError):
    """Raised when a visual NEXCODE cannot be detected, decoded, or reassembled."""


class IncompleteCodeError(ScanError):
    """Raised when one or more Mode B visual segments are missing."""


@dataclass
class DecodedTile:
    code_id: str
    version: int
    flags: int
    tile_index: int
    total_tiles: int
    payload: bytes
    profile: str
    grid_size: int
    corrected_symbols: int
    rotation_deg: int


def _order_quad_points(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as [top-left, top-right, bottom-right, bottom-left]."""
    pts = pts.astype(np.float32)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).ravel()
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def _find_finder_candidates(binary_inv: np.ndarray) -> list[tuple[float, float, float]]:
    """Find centroids `(cx, cy, area)` of nested 7x7 square finder patterns.

    `binary_inv` must have dark modules as 255 (white) and light background as 0.
    """
    contours, hierarchy = cv2.findContours(binary_inv, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None or len(contours) == 0:
        return []
    hier = hierarchy[0]
    candidates: list[tuple[float, float, float]] = []

    for i, cnt in enumerate(contours):
        area = cv2.contourArea(cnt)
        if area < 120:
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        if w < 10 or h < 10:
            continue
        aspect = w / float(h)
        if aspect < 0.72 or aspect > 1.38:
            continue
        # Outer finder contour must be mostly solid (approx square)
        extent = area / float(w * h)
        if extent < 0.70:
            continue

        # Must contain a child contour (the white 5x5 ring), which contains a grandchild (3x3 black core)
        child = hier[i][2]
        if child == -1:
            continue
        # Check child is reasonably centered and proportional
        cx_box, cy_box = x + w / 2.0, y + h / 2.0
        matched_nested = False
        c_idx = child
        while c_idx != -1:
            c_area = cv2.contourArea(contours[c_idx])
            if 0.25 * area <= c_area <= 0.75 * area:
                grand = hier[c_idx][2]
                while grand != -1:
                    g_area = cv2.contourArea(contours[grand])
                    if 0.08 * area <= g_area <= 0.45 * area:
                        matched_nested = True
                        break
                    grand = hier[grand][0]
            if matched_nested:
                break
            c_idx = hier[c_idx][0]

        if not matched_nested:
            continue

        # Refine centroid via image moments
        M = cv2.moments(cnt)
        if M["m00"] <= 0:
            continue
        cx = M["m10"] / M["m00"]
        cy = M["m01"] / M["m00"]

        # Deduplicate near-identical centers (keep outermost/largest)
        duplicate = False
        for idx, (ex, ey, ea) in enumerate(candidates):
            dist = ((cx - ex) ** 2 + (cy - ey) ** 2) ** 0.5
            if dist < max(w, h) * 0.45:
                if area > ea:
                    candidates[idx] = (cx, cy, area)
                duplicate = True
                break
        if not duplicate:
            candidates.append((cx, cy, area))

    return candidates


def _select_best_quad(candidates: list[tuple[float, float, float]]) -> np.ndarray | None:
    """Select the 4 outermost finder centroids forming the largest valid quadrilateral."""
    if len(candidates) < 4:
        return None
    # Sort by area descending; keep top 12 candidates for combinatorial check
    top = sorted(candidates, key=lambda t: t[2], reverse=True)[:12]
    # Pick 4 points with most similar area & largest quad area
    best_score = -1.0
    best_quad: np.ndarray | None = None
    n = len(top)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                for l in range(k + 1, n):
                    group = [top[i], top[j], top[k], top[l]]
                    areas = [g[2] for g in group]
                    if min(areas) < max(areas) * 0.45:
                        continue
                    pts = np.array([[g[0], g[1]] for g in group], dtype=np.float32)
                    ordered = _order_quad_points(pts)
                    quad_area = cv2.contourArea(ordered)
                    if quad_area < 2000:
                        continue
                    if not cv2.isContourConvex(ordered):
                        continue
                    # Score favors large square-ish quads
                    dists = [
                        np.linalg.norm(ordered[(m + 1) % 4] - ordered[m]) for m in range(4)
                    ]
                    if max(dists) > min(dists) * 1.45:
                        continue
                    score = quad_area
                    if score > best_score:
                        best_score = score
                        best_quad = ordered
    return best_quad


def _sample_matrix_bits(warped_gray: np.ndarray, grid_size: int, sample_px: int) -> bytes:
    """Sample canonical warped image into packed row-major matrix bytes."""
    total_modules = grid_size + 2 * MARGIN_MODULES
    # Determine local threshold inside the data region to resist uneven lighting
    data_start = MARGIN_MODULES * sample_px
    data_end = (MARGIN_MODULES + grid_size) * sample_px
    roi = warped_gray[data_start:data_end, data_start:data_end]
    thresh_val, _ = cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    out = bytearray((grid_size * grid_size + 7) // 8)
    bit_idx = 0
    margin = max(1, sample_px // 4)

    for r in range(grid_size):
        y0 = (MARGIN_MODULES + r) * sample_px + margin
        y1 = (MARGIN_MODULES + r + 1) * sample_px - margin
        if y1 <= y0:
            y0 = (MARGIN_MODULES + r) * sample_px + sample_px // 2
            y1 = y0 + 1
        for c in range(grid_size):
            x0 = (MARGIN_MODULES + c) * sample_px + margin
            x1 = (MARGIN_MODULES + c + 1) * sample_px - margin
            if x1 <= x0:
                x0 = (MARGIN_MODULES + c) * sample_px + sample_px // 2
                x1 = x0 + 1
            patch = warped_gray[y0:y1, x0:x1]
            # Dark module (< threshold) represents bit 1
            val = float(np.median(patch))
            if val < thresh_val:
                out[bit_idx >> 3] |= 1 << (7 - (bit_idx & 7))
            bit_idx += 1
    return bytes(out)


def _try_decode_frame(matrix_bytes: bytes, profile: str, rotation_deg: int) -> DecodedTile | None:
    """Unmask, RS-decode, and strictly validate a candidate visual frame."""
    cap = get_visual_capacity(profile, VISUAL_RS_PARITY)
    if len(matrix_bytes) < cap.raw_bytes:
        return None
    unmasked = apply_matrix_mask(matrix_bytes[:cap.raw_bytes])
    rs_len = rs_frame_expected_len(cap.frame_capacity, VISUAL_RS_PARITY)
    try:
        res = rs_frame_decode(unmasked[:rs_len], cap.frame_capacity, VISUAL_RS_PARITY)
    except ReedSolomonError:
        return None

    raw_frame = res.data
    if len(raw_frame) < VISUAL_TILE_HEADER_SIZE:
        return None
    magic, version, flags, code_id_bytes, tile_index, total_tiles, data_len, stored_crc = struct.unpack(
        ">4sBB16sIIHI", raw_frame[:VISUAL_TILE_HEADER_SIZE]
    )
    if magic != VISUAL_TILE_MAGIC:
        return None
    if version != VISUAL_TILE_VERSION:
        raise ScanError(
            f"Unsupported visual NEXCODE tile version {version} (supports v{VISUAL_TILE_VERSION})."
        )
    if data_len > cap.payload_capacity or total_tiles == 0 or tile_index >= total_tiles:
        return None

    payload = raw_frame[VISUAL_TILE_HEADER_SIZE:VISUAL_TILE_HEADER_SIZE + data_len]
    header_no_crc = raw_frame[:VISUAL_TILE_HEADER_SIZE - 4]
    if crc32(header_no_crc + payload) != stored_crc:
        return None

    return DecodedTile(
        code_id=format_code_id(code_id_bytes),
        version=version,
        flags=flags,
        tile_index=tile_index,
        total_tiles=total_tiles,
        payload=payload,
        profile=profile,
        grid_size=cap.grid_size,
        corrected_symbols=res.corrected_symbols,
        rotation_deg=rotation_deg,
    )


def _orientation_hint(warped_gray: np.ndarray, total_modules: int, sample_px: int) -> list[int]:
    """Order 4 rotations putting the brightest finder center dot (Top-Left) first."""
    half = FINDER_SIZE / 2.0
    centers = [
        (half, half),                               # TL (0°)
        (total_modules - half, half),               # TR (90° CCW needed -> 270°)
        (total_modules - half, total_modules - half),  # BR (180°)
        (half, total_modules - half),               # BL (90° CW)
    ]
    intensities = []
    for cx, cy in centers:
        px = int(cx * sample_px)
        py = int(cy * sample_px)
        r = max(1, sample_px // 3)
        patch = warped_gray[max(0, py - r):py + r + 1, max(0, px - r):px + r + 1]
        intensities.append(float(np.mean(patch)) if patch.size else 0.0)
    # Index with brightest center dot is the true Top-Left corner
    order = np.argsort(intensities)[::-1]
    return [int(idx * 90) for idx in order]


def scan_image_array(image_bgr: np.ndarray, profile_hint: str | None = None) -> DecodedTile:
    """Decode a single NEXCODE visual tile from a BGR OpenCV image array."""
    if image_bgr is None or image_bgr.size == 0:
        raise ScanError("Empty or unreadable image.")

    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY) if image_bgr.ndim == 3 else image_bgr

    # Try multiple thresholding strategies (clean digital image, uneven lighting, blur)
    threshold_variants = []
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    threshold_variants.append(otsu)
    adaptive = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 51, 9
    )
    threshold_variants.append(adaptive)

    quad: np.ndarray | None = None
    for variant in threshold_variants:
        cands = _find_finder_candidates(variant)
        quad = _select_best_quad(cands)
        if quad is not None:
            break

    if quad is None:
        raise ScanError(
            "Could not locate the 4 NEXCODE finder squares. Ensure the full code and white quiet border are clearly visible."
        )

    profiles_to_try = (
        [profile_hint] + [p for p in VISUAL_PROFILES if p != profile_hint]
        if profile_hint in VISUAL_PROFILES
        else ["standard", "dense", "compact", "ultra"]
    )

    sample_px = 4
    last_version_err: ScanError | None = None

    for profile in profiles_to_try:
        grid_size = VISUAL_PROFILES[profile][0]
        total_modules = grid_size + 2 * MARGIN_MODULES
        canonical_px = total_modules * sample_px

        # Map the 4 detected finder centers to exact canonical finder centers
        c_offset = (FINDER_SIZE / 2.0) * sample_px
        dst = np.array(
            [
                [c_offset, c_offset],
                [canonical_px - c_offset, c_offset],
                [canonical_px - c_offset, canonical_px - c_offset],
                [c_offset, canonical_px - c_offset],
            ],
            dtype=np.float32,
        )
        H = cv2.getPerspectiveTransform(quad, dst)
        warped = cv2.warpPerspective(
            gray, H, (canonical_px, canonical_px), flags=cv2.INTER_CUBIC
        )

        rotations = _orientation_hint(warped, total_modules, sample_px)
        for rot_idx in rotations:
            # Rotate counter-clockwise so detected TL moves to actual TL
            k = (rot_idx // 90) % 4
            rotated = np.rot90(warped, k=k) if k else warped
            matrix_bytes = _sample_matrix_bits(rotated, grid_size, sample_px)
            try:
                tile = _try_decode_frame(matrix_bytes, profile, rotation_deg=rot_idx)
            except ScanError as exc:
                last_version_err = exc
                continue
            if tile is not None:
                return tile

    if last_version_err is not None:
        raise last_version_err

    raise ScanError(
        "NEXCODE frame detected, but payload could not be decoded (severe damage, glare, blur, or unsupported density)."
    )


def scan_image_bytes(image_bytes: bytes, profile_hint: str | None = None) -> DecodedTile:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ScanError("Uploaded file is not a valid image supported by OpenCV.")
    return scan_image_array(img, profile_hint=profile_hint)


def scan_image_file(image_path: Path, profile_hint: str | None = None) -> DecodedTile:
    img = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if img is None:
        raise ScanError(f"Could not read image file: {image_path}")
    return scan_image_array(img, profile_hint=profile_hint)


def reassemble_tiles(tiles: Iterable[DecodedTile]) -> tuple[str, bytes, int]:
    """Reassemble decoded visual tiles (in any order) into the original `.nxc` container bytes.

    Returns `(code_id, container_bytes, total_corrected_symbols)`.
    """
    tile_list = list(tiles)
    if not tile_list:
        raise ScanError("No visual NEXCODE tiles supplied.")

    code_ids = {t.code_id for t in tile_list}
    if len(code_ids) > 1:
        raise ScanError(
            f"Mixed NEXCODE segments detected ({', '.join(sorted(code_ids))}). "
            "All scanned tiles must belong to the same logical NEXCODE ID."
        )
    code_id = tile_list[0].code_id

    totals = {t.total_tiles for t in tile_list}
    if len(totals) > 1:
        raise ScanError("Inconsistent total_tiles count across scanned segments.")
    expected_total = tile_list[0].total_tiles

    by_index: dict[int, DecodedTile] = {}
    for t in tile_list:
        if t.tile_index in by_index:
            # Verify duplicate tiles agree
            if by_index[t.tile_index].payload != t.payload:
                raise ScanError(f"Conflicting duplicate data for segment {t.tile_index + 1}.")
            continue
        by_index[t.tile_index] = t

    missing = [i + 1 for i in range(expected_total) if i not in by_index]
    if missing:
        preview = ", ".join(str(m) for m in missing[:10])
        suffix = f" (+{len(missing) - 10} more)" if len(missing) > 10 else ""
        raise IncompleteCodeError(
            f"Incomplete segmented NEXCODE ({code_id}): received {len(by_index)} of {expected_total} segments. "
            f"Missing segment(s): {preview}{suffix}."
        )

    ordered = [by_index[i].payload for i in range(expected_total)]
    corrected = sum(t.corrected_symbols for t in by_index.values())
    return code_id, b"".join(ordered), corrected
