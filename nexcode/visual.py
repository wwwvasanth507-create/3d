"""Visual NEXCODE generator using Pillow.

Generates camera- and upload-scannable 2D monochrome matrix codes:
  - Mode A (SINGLE): one self-contained visual PNG containing the entire `.nxc` payload.
  - Mode B (SEGMENTED): an indexed series of visual tiles sharing a single logical `code_id`.

Each tile features:
  - 4 outer 7x7 nested finder squares (with top-left orientation ring dot).
  - Outer quiet zone and clean separation margins around the inner GxG data matrix.
  - Deterministic pseudo-random mask XOR to maintain balanced ~50% module density.
  - Interleaved GF(2^8) Reed-Solomon parity over the entire `NXVT` header + payload.
  - Optional metadata footer caption placed safely outside the quiet zone.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .constants import (
    DEFAULT_VISUAL_PROFILE,
    MAX_VISUAL_TILES_DEFAULT,
    TILE_FLAG_FINAL,
    TILE_FLAG_SEGMENTED,
    TILE_FLAG_SINGLE,
    VISUAL_PROFILES,
    VISUAL_RS_PARITY,
    VISUAL_TILE_HEADER_SIZE,
    VISUAL_TILE_MAGIC,
    VISUAL_TILE_VERSION,
)
from .ecc import crc32, rs_frame_encode, rs_frame_expected_len
from .format import format_code_id, parse_code_id

TILE_HEADER_STRUCT = struct.Struct(">4sBB16sIIHI")
assert TILE_HEADER_STRUCT.size == VISUAL_TILE_HEADER_SIZE

FINDER_SIZE = 7
FINDER_GAP = 1
MARGIN_MODULES = FINDER_SIZE + FINDER_GAP  # 8 modules on each side around the GxG data grid
QUIET_ZONE_MODULES = 5

MODULE_DARK = (11, 18, 32)   # High-contrast deep ink (#0B1220), >18:1 against white
MODULE_LIGHT = (255, 255, 255)
CAPTION_MUTED = (90, 102, 120)
CAPTION_BORDER = (226, 232, 240)


@dataclass
class VisualCapacity:
    profile: str
    grid_size: int
    module_px: int
    raw_bytes: int
    ecc_parity: int
    frame_capacity: int
    payload_capacity: int


@dataclass
class GeneratedTile:
    tile_index: int
    total_tiles: int
    payload_len: int
    path: Path | None = None
    image_bytes: bytes | None = None


@dataclass
class VisualBundleResult:
    code_id: str
    mode: str
    profile: str
    grid_size: int
    total_tiles: int
    payload_capacity_per_tile: int
    nxc_size: int
    tiles_generated: bool
    tiles: list[GeneratedTile]
    contact_sheet_path: Path | None = None
    zip_path: Path | None = None
    note: str | None = None


def get_visual_capacity(profile: str = DEFAULT_VISUAL_PROFILE, ecc_parity: int = VISUAL_RS_PARITY) -> VisualCapacity:
    """Compute exact byte capacity per visual tile for a given profile and RS parity."""
    if profile not in VISUAL_PROFILES:
        raise ValueError(f"Unknown visual profile: {profile!r}")
    grid_size, module_px = VISUAL_PROFILES[profile]
    raw_bytes = (grid_size * grid_size) // 8
    # Find largest frame length k such that RS-encoded length <= raw_bytes
    lo, hi = VISUAL_TILE_HEADER_SIZE + 1, raw_bytes
    best = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        if rs_frame_expected_len(mid, ecc_parity) <= raw_bytes:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    payload_cap = max(0, best - VISUAL_TILE_HEADER_SIZE)
    return VisualCapacity(
        profile=profile,
        grid_size=grid_size,
        module_px=module_px,
        raw_bytes=raw_bytes,
        ecc_parity=ecc_parity,
        frame_capacity=best,
        payload_capacity=payload_cap,
    )


def estimate_visual_tiles(nxc_size: int, profile: str = DEFAULT_VISUAL_PROFILE) -> dict[str, Any]:
    """Return honest physical tile estimate and capacity details for any file size."""
    cap = get_visual_capacity(profile)
    tiles = max(1, math.ceil(nxc_size / cap.payload_capacity))
    return {
        "profile": cap.profile,
        "grid_size": cap.grid_size,
        "payload_bytes_per_tile": cap.payload_capacity,
        "estimated_tiles": tiles,
        "single_visual_possible": tiles == 1,
        "within_request_tile_limit": tiles <= MAX_VISUAL_TILES_DEFAULT,
        "max_visual_tiles_per_export": MAX_VISUAL_TILES_DEFAULT,
    }


def _mask_bytes(n: int) -> bytes:
    """Deterministic mask stream (counter-mode SHA-256) to balance 0/1 module density."""
    out = bytearray()
    counter = 0
    while len(out) < n:
        out.extend(hashlib.sha256(b"NXVT-MASK-V1" + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(out[:n])


def apply_matrix_mask(data: bytes) -> bytes:
    mask = _mask_bytes(len(data))
    return bytes(a ^ b for a, b in zip(data, mask))


def build_tile_frame(
    code_id_bytes: bytes,
    tile_index: int,
    total_tiles: int,
    chunk: bytes,
    profile: str = DEFAULT_VISUAL_PROFILE,
    ecc_parity: int = VISUAL_RS_PARITY,
) -> bytes:
    """Pack a single `NXVT` header + payload, RS-encode with interleaving, pad, and mask."""
    cap = get_visual_capacity(profile, ecc_parity)
    if len(chunk) > cap.payload_capacity:
        raise ValueError(
            f"Tile payload ({len(chunk)} B) exceeds capacity ({cap.payload_capacity} B) for {profile}."
        )
    flags = TILE_FLAG_SINGLE if total_tiles == 1 else TILE_FLAG_SEGMENTED
    if tile_index == total_tiles - 1:
        flags |= TILE_FLAG_FINAL

    header_no_crc = struct.pack(
        ">4sBB16sIIH",
        VISUAL_TILE_MAGIC,
        VISUAL_TILE_VERSION,
        flags,
        code_id_bytes,
        tile_index,
        total_tiles,
        len(chunk),
    )
    frame_crc = crc32(header_no_crc + chunk)
    header = header_no_crc + struct.pack(">I", frame_crc)
    # Pad unencoded frame to full fixed frame_capacity so decoder knows exact RS length
    padded = header + chunk + b"\x00" * (cap.frame_capacity - VISUAL_TILE_HEADER_SIZE - len(chunk))
    rs_encoded = rs_frame_encode(padded, ecc_parity)
    # Pad final unused byte(s) to raw grid byte capacity
    if len(rs_encoded) < cap.raw_bytes:
        rs_encoded = rs_encoded + b"\x00" * (cap.raw_bytes - len(rs_encoded))
    return apply_matrix_mask(rs_encoded)


def _draw_finder(draw: ImageDraw.ImageDraw, ox: int, oy: int, mpx: int, is_top_left: bool) -> None:
    """Draw a 7x7 nested square finder. Top-left gets a 1x1 light orientation dot."""
    # Outer 7x7 dark
    draw.rectangle([ox, oy, ox + 7 * mpx - 1, oy + 7 * mpx - 1], fill=MODULE_DARK)
    # Middle 5x5 light
    draw.rectangle([ox + mpx, oy + mpx, ox + 6 * mpx - 1, oy + 6 * mpx - 1], fill=MODULE_LIGHT)
    # Inner 3x3 dark
    draw.rectangle([ox + 2 * mpx, oy + 2 * mpx, ox + 5 * mpx - 1, oy + 5 * mpx - 1], fill=MODULE_DARK)
    if is_top_left:
        # Center 1x1 light dot uniquely marks the Top-Left corner (0° orientation)
        draw.rectangle([ox + 3 * mpx, oy + 3 * mpx, ox + 4 * mpx - 1, oy + 4 * mpx - 1], fill=MODULE_LIGHT)


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_tile_image(
    matrix_bytes: bytes,
    profile: str = DEFAULT_VISUAL_PROFILE,
    code_id: str | None = None,
    filename: str | None = None,
    tile_index: int = 0,
    total_tiles: int = 1,
    original_size: int | None = None,
    sha256_hex: str | None = None,
    include_caption: bool = True,
) -> Image.Image:
    """Render one scannable NEXCODE visual tile as a high-contrast Pillow RGB image."""
    grid_size, mpx = VISUAL_PROFILES[profile]
    total_modules = grid_size + 2 * MARGIN_MODULES
    canvas_modules = total_modules + 2 * QUIET_ZONE_MODULES
    code_px = canvas_modules * mpx

    caption_h = max(68, int(code_px * 0.095)) if include_caption else 0
    img = Image.new("RGB", (code_px, code_px + caption_h), MODULE_LIGHT)
    draw = ImageDraw.Draw(img)

    origin = QUIET_ZONE_MODULES * mpx

    # Draw 4 outer finder squares
    _draw_finder(draw, origin, origin, mpx, is_top_left=True)
    _draw_finder(draw, origin + (total_modules - FINDER_SIZE) * mpx, origin, mpx, is_top_left=False)
    _draw_finder(draw, origin, origin + (total_modules - FINDER_SIZE) * mpx, mpx, is_top_left=False)
    _draw_finder(
        draw,
        origin + (total_modules - FINDER_SIZE) * mpx,
        origin + (total_modules - FINDER_SIZE) * mpx,
        mpx,
        is_top_left=False,
    )

    # Subtle alignment timing bars in top & bottom margins between finders (isolated from finders)
    bar_start = MARGIN_MODULES + 1
    bar_end = MARGIN_MODULES + grid_size - 1
    for i in range(bar_start, bar_end):
        if i % 2 == 0:
            x = origin + i * mpx
            draw.rectangle([x, origin + 3 * mpx, x + mpx - 1, origin + 4 * mpx - 1], fill=MODULE_DARK)
            y_b = origin + (total_modules - 4) * mpx
            draw.rectangle([x, y_b, x + mpx - 1, y_b + mpx - 1], fill=MODULE_DARK)

    # Draw GxG data matrix modules
    data_ox = origin + MARGIN_MODULES * mpx
    data_oy = origin + MARGIN_MODULES * mpx
    bit_idx = 0
    total_bits = len(matrix_bytes) * 8
    for r in range(grid_size):
        y0 = data_oy + r * mpx
        y1 = y0 + mpx - 1
        for c in range(grid_size):
            if bit_idx < total_bits:
                byte_val = matrix_bytes[bit_idx >> 3]
                bit = (byte_val >> (7 - (bit_idx & 7))) & 1
                if bit:
                    x0 = data_ox + c * mpx
                    draw.rectangle([x0, y0, x0 + mpx - 1, y1], fill=MODULE_DARK)
            bit_idx += 1

    # Render clean caption footer outside the quiet zone
    if include_caption:
        y_line = code_px
        draw.line([(QUIET_ZONE_MODULES * mpx, y_line), (code_px - QUIET_ZONE_MODULES * mpx, y_line)], fill=CAPTION_BORDER, width=2)
        pad_x = QUIET_ZONE_MODULES * mpx
        font_bold = _load_font(max(13, int(caption_h * 0.24)), bold=True)
        font_sm = _load_font(max(11, int(caption_h * 0.19)), bold=False)

        mode_label = "MODE A · SINGLE" if total_tiles == 1 else f"MODE B · SEGMENT {tile_index + 1}/{total_tiles}"
        draw.text((pad_x, y_line + int(caption_h * 0.18)), f"NEXCODE v0.1  |  {mode_label}", fill=MODULE_DARK, font=font_bold)

        right_parts = []
        if code_id:
            right_parts.append(code_id[:22] + "…" if len(code_id) > 23 else code_id)
        if sha256_hex:
            right_parts.append(f"SHA256:{sha256_hex[:12]}")
        left_sub = filename[:36] + "…" if filename and len(filename) > 37 else (filename or "")
        if original_size is not None:
            left_sub = f"{left_sub} ({original_size:,} B)" if left_sub else f"{original_size:,} B"
        draw.text((pad_x, y_line + int(caption_h * 0.56)), left_sub, fill=CAPTION_MUTED, font=font_sm)

        right_text = "  ·  ".join(right_parts)
        if right_text:
            bbox = draw.textbbox((0, 0), right_text, font=font_sm)
            tw = bbox[2] - bbox[0]
            draw.text((code_px - pad_x - tw, y_line + int(caption_h * 0.56)), right_text, fill=CAPTION_MUTED, font=font_sm)

    return img


def build_contact_sheet(tile_paths: list[Path], output_path: Path, max_shown: int = 16) -> Path:
    """Arrange generated Mode B visual tiles onto a clean preview contact sheet."""
    shown = tile_paths[:max_shown]
    if not shown:
        raise ValueError("No tile paths provided for contact sheet.")
    cols = min(4, max(1, math.ceil(math.sqrt(len(shown)))))
    rows = math.ceil(len(shown) / cols)
    thumb_w = 340
    pad = 24

    first = Image.open(shown[0])
    aspect = first.height / first.width
    thumb_h = int(thumb_w * aspect)

    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * thumb_h + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (244, 246, 250))

    for i, path in enumerate(shown):
        r, c = divmod(i, cols)
        with Image.open(path) as im:
            thumb = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (pad + c * (thumb_w + pad), pad + r * (thumb_h + pad)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, format="PNG", optimize=True)
    return output_path


def generate_visual_for_nxc(
    nxc_path: Path,
    out_dir: Path,
    code_id: str,
    filename: str,
    original_size: int,
    sha256_hex: str,
    profile: str = DEFAULT_VISUAL_PROFILE,
    max_tiles: int = MAX_VISUAL_TILES_DEFAULT,
    include_caption: bool = True,
) -> VisualBundleResult:
    """Generate Mode A (single PNG) or Mode B (indexed tile PNGs + contact sheet + ZIP) from an `.nxc` file."""
    nxc_path = Path(nxc_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cap = get_visual_capacity(profile)
    nxc_size = nxc_path.stat().st_size
    total_tiles = max(1, math.ceil(nxc_size / cap.payload_capacity))
    mode = "SINGLE" if total_tiles == 1 else "SEGMENTED"

    if total_tiles > max_tiles:
        return VisualBundleResult(
            code_id=code_id,
            mode=mode,
            profile=profile,
            grid_size=cap.grid_size,
            total_tiles=total_tiles,
            payload_capacity_per_tile=cap.payload_capacity,
            nxc_size=nxc_size,
            tiles_generated=False,
            tiles=[],
            note=(
                f"This container ({nxc_size:,} bytes) would require {total_tiles:,} monochrome visual tiles "
                f"at {cap.payload_capacity:,} B/tile ({cap.grid_size}x{cap.grid_size}, RS parity {cap.ecc_parity}). "
                f"That exceeds the single-request visual cap ({max_tiles} tiles). "
                "The complete self-contained .nxc binary container IS stored losslessly and ready for download/offline decoding."
            ),
        )

    code_id_bytes = parse_code_id(code_id)
    tiles: list[GeneratedTile] = []
    tile_paths: list[Path] = []

    with nxc_path.open("rb") as f:
        for idx in range(total_tiles):
            chunk = f.read(cap.payload_capacity)
            matrix_bytes = build_tile_frame(
                code_id_bytes=code_id_bytes,
                tile_index=idx,
                total_tiles=total_tiles,
                chunk=chunk,
                profile=profile,
                ecc_parity=cap.ecc_parity,
            )
            img = render_tile_image(
                matrix_bytes=matrix_bytes,
                profile=profile,
                code_id=code_id,
                filename=filename,
                tile_index=idx,
                total_tiles=total_tiles,
                original_size=original_size,
                sha256_hex=sha256_hex,
                include_caption=include_caption,
            )
            if total_tiles == 1:
                tile_path = out_dir / "nexcode.png"
            else:
                tile_path = out_dir / f"tile_{idx + 1:04d}_of_{total_tiles:04d}.png"
            img.save(tile_path, format="PNG", optimize=True)
            tile_paths.append(tile_path)
            tiles.append(GeneratedTile(tile_index=idx, total_tiles=total_tiles, payload_len=len(chunk), path=tile_path))

    contact_sheet_path: Path | None = None
    zip_path: Path | None = None
    if total_tiles > 1:
        contact_sheet_path = build_contact_sheet(tile_paths, out_dir / "contact_sheet.png")
        zip_path = out_dir / "visual_tiles.zip"
        manifest = {
            "code_id": code_id,
            "mode": mode,
            "profile": profile,
            "grid_size": cap.grid_size,
            "total_tiles": total_tiles,
            "nxc_size": nxc_size,
            "original_filename": filename,
            "original_size": original_size,
            "original_sha256": sha256_hex,
            "tiles": [p.name for p in tile_paths],
        }
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))
            for p in tile_paths:
                zf.write(p, arcname=p.name)

    return VisualBundleResult(
        code_id=code_id,
        mode=mode,
        profile=profile,
        grid_size=cap.grid_size,
        total_tiles=total_tiles,
        payload_capacity_per_tile=cap.payload_capacity,
        nxc_size=nxc_size,
        tiles_generated=True,
        tiles=tiles,
        contact_sheet_path=contact_sheet_path,
        zip_path=zip_path,
    )


def render_tile_bytes(
    code_id: str,
    tile_index: int,
    total_tiles: int,
    chunk: bytes,
    profile: str = DEFAULT_VISUAL_PROFILE,
    include_caption: bool = False,
) -> bytes:
    """In-memory helper returning PNG bytes for a single tile (used by tests & API)."""
    matrix_bytes = build_tile_frame(
        code_id_bytes=parse_code_id(code_id),
        tile_index=tile_index,
        total_tiles=total_tiles,
        chunk=chunk,
        profile=profile,
    )
    img = render_tile_image(
        matrix_bytes=matrix_bytes,
        profile=profile,
        code_id=code_id,
        tile_index=tile_index,
        total_tiles=total_tiles,
        include_caption=include_caption,
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
