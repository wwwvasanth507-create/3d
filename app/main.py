"""NEXCODE v0.2 — Stateless Zero-Storage FastAPI Server.

Architectural guarantee:
  - Original uploaded files are NEVER persisted on Render disk or in any database.
  - Every request operates strictly inside a scoped `tempfile.TemporaryDirectory`.
  - Temporary files are deleted immediately after encoding/decoding finishes (or in a
    FastAPI BackgroundTask immediately after a StreamingResponse finishes sending).
  - The complete self-contained `.nxc` container (and optional visual artifacts) is
    returned directly to the user's browser and stored locally in IndexedDB.
  - Decoding works 100% offline with zero server, database, or external URL dependency.
"""

from __future__ import annotations

import base64
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from nexcode import __app_name__, __format_version__, __version__
from nexcode.constants import (
    DEFAULT_VISUAL_PROFILE,
    MAX_INLINE_API_BYTES,
    MAX_VISUAL_TILES_DEFAULT,
    VISUAL_PROFILES,
)
from nexcode.crypto import DecryptionError
from nexcode.decoder import IntegrityError, decode_file, inspect_file
from nexcode.encoder import EncodeOptions, EncodingCancelledError, encode_file
from nexcode.format import FormatError, UnsupportedVersionError
from nexcode.scanner import (
    DecodedTile,
    IncompleteCodeError,
    ScanError,
    reassemble_tiles,
    scan_image_bytes,
)
from nexcode.security import (
    SecurityError,
    can_preview_inline,
    sanitize_filename,
)
from nexcode.visual import estimate_visual_tiles, generate_visual_for_nxc, get_visual_capacity

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="NEXCODE",
    version=__version__,
    description="Stateless Universal File-to-Code Encoding, Compression, Scanning & Recovery API",
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


def _save_upload_streaming(upload: UploadFile, dst: Path, chunk_size: int = 1024 * 1024) -> int:
    """Stream an incoming UploadFile into a temporary file using bounded memory."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with dst.open("wb") as out:
        while True:
            buf = upload.file.read(chunk_size)
            if not buf:
                break
            out.write(buf)
            total += len(buf)
    return total


def _iter_file_chunks(path: Path, chunk_size: int = 256 * 1024) -> Iterator[bytes]:
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            yield chunk


def _cleanup_dir(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)


def _encode_b64_if_fits(path: Path | None, limit: int = MAX_INLINE_API_BYTES) -> str | None:
    if path is None or not path.exists():
        return None
    if path.stat().st_size > limit:
        return None
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _encode_result_dict(res, visual, include_artifacts: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "code_id": res.code_id,
        "format_version": res.format_version,
        "filename": res.filename,
        "mime_type": res.mime_type,
        "content_category": res.content_category,
        "original_size": res.original_size,
        "compressed_payload_size": res.compressed_payload_size,
        "container_size": res.container_size,
        "compression_percentage": res.compression_percentage,
        "payload_compression_percentage": res.payload_compression_percentage,
        "encoding_overhead_bytes": res.encoding_overhead_bytes,
        "is_smaller_than_original": res.is_smaller_than_original,
        "processing_time_ms": res.processing_time_ms,
        "compression_alg": res.compression_alg,
        "compression_reason": res.compression_reason,
        "candidates_tested": res.candidates_tested,
        "compressed": res.compressed,
        "compressed_chunks": res.compressed_chunks,
        "chunk_count": res.chunk_count,
        "original_sha256": res.original_sha256,
        "container_sha256": res.container_sha256,
        "encrypted": res.encrypted,
        "ecc_enabled": res.ecc_enabled,
        "mode": visual.mode if visual else res.mode,
        "visual_profile": visual.profile if visual else None,
        "total_tiles": visual.total_tiles if visual else 0,
        "tiles_generated": visual.tiles_generated if visual else False,
        "payload_bytes_per_tile": visual.payload_capacity_per_tile if visual else 0,
        "visual_note": visual.note if visual else None,
        "created_at": res.created_at,
        "processing_location": "stateless_api",
        "server_storage": "none_temp_deleted",
    }
    if include_artifacts and visual is not None and visual.tiles_generated:
        if visual.total_tiles == 1 and visual.tiles:
            out["visual_png_b64"] = _encode_b64_if_fits(visual.tiles[0].path)
        else:
            out["contact_sheet_b64"] = _encode_b64_if_fits(visual.contact_sheet_path)
            out["tiles_zip_b64"] = _encode_b64_if_fits(visual.zip_path)
            # Limit inline thumbnail previews to first 16 tiles to keep JSON payload crisp
            out["tiles_preview_b64"] = [
                _encode_b64_if_fits(t.path, limit=2 * 1024 * 1024)
                for t in visual.tiles[:16]
            ]
    return out


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "app": __app_name__,
        "version": __version__,
        "format_version": __format_version__,
        "status": "ok",
        "storage_policy": "stateless_zero_storage",
        "persists_original_files": False,
        "compression_algorithms": ["none", "zlib", "zstd", "lzma"],
    }


@app.get("/api/stats")
def api_stats() -> dict[str, Any]:
    return {
        "app": __app_name__,
        "version": __version__,
        "format_version": __format_version__,
        "storage_policy": "stateless_zero_storage",
        "persists_original_files": False,
        "compression_algorithms": ["none", "zlib", "zstd", "lzma"],
        "profiles": [
            {
                "name": name,
                "grid_size": get_visual_capacity(name).grid_size,
                "module_px": get_visual_capacity(name).module_px,
                "payload_bytes_per_tile": get_visual_capacity(name).payload_capacity,
                "ecc_parity": get_visual_capacity(name).ecc_parity,
            }
            for name in ("compact", "standard", "dense", "ultra")
        ],
    }


@app.get("/api/capacity-estimate")
def api_capacity_estimate(
    size_bytes: int = Query(..., ge=0),
    profile: str = Query(DEFAULT_VISUAL_PROFILE),
) -> dict[str, Any]:
    if profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {profile}")
    est_nxc = size_bytes + 280
    est = estimate_visual_tiles(est_nxc, profile)
    est["input_bytes"] = size_bytes
    est["estimated_nxc_bytes_uncompressed"] = est_nxc
    est["honest_note"] = (
        "Visual tile counts assume uncompressed monochrome 2D matrices with RS error correction. "
        "Multi-GB files (1 GB–100 GB) are supported via streaming .nxc binary containers (local CLI recommended) — "
        "NOT physically practical as millions of printed visual tiles."
    )
    return est


@app.post("/api/encode")
def api_encode_file(
    file: UploadFile = File(...),
    visual_profile: str = Form(DEFAULT_VISUAL_PROFILE),
    compression_strategy: str = Form("auto"),
    compress: bool = Form(True),
    enable_ecc: bool = Form(False),
    password: str | None = Form(None),
    chunk_size: int = Form(256 * 1024),
    max_visual_tiles: int = Form(MAX_VISUAL_TILES_DEFAULT),
    include_caption: bool = Form(True),
) -> dict[str, Any]:
    """Statelessly encode a file inside a scoped temp dir, return self-contained artifacts, and delete temp files."""
    if visual_profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {visual_profile}")
    max_tiles = max(1, min(1024, int(max_visual_tiles)))
    clean_password = password if password and password.strip() else None
    raw_filename = sanitize_filename(file.filename or "uploaded_file")

    with tempfile.TemporaryDirectory(prefix="nexcode_enc_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        tmp_in = tmp_dir / "input.bin"
        tmp_nxc = tmp_dir / "output.nxc"
        tmp_vis = tmp_dir / "visual"

        try:
            _save_upload_streaming(file, tmp_in)
            opts = EncodeOptions(
                chunk_size=chunk_size,
                compress=compress,
                compression_strategy=compression_strategy if compress else "none",
                password=clean_password,
                enable_ecc=enable_ecc,
                visual_profile=visual_profile,
            )
            result = encode_file(
                input_path=tmp_in,
                output_path=tmp_nxc,
                options=opts,
                display_filename=raw_filename,
                declared_mime=(
                    file.content_type
                    if file.content_type and file.content_type != "application/octet-stream"
                    else None
                ),
            )
            # Immediately remove uploaded original file from temp dir once encoded!
            tmp_in.unlink(missing_ok=True)

            if result.container_size > MAX_INLINE_API_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": (
                            f"Encoded container ({result.container_size:,} B) exceeds inline JSON limit "
                            f"({MAX_INLINE_API_BYTES:,} B). Use /api/encode/stream for direct streaming download."
                        ),
                        "use_stream_endpoint": True,
                    },
                )

            visual = generate_visual_for_nxc(
                nxc_path=tmp_nxc,
                out_dir=tmp_vis,
                code_id=result.code_id,
                filename=result.filename,
                original_size=result.original_size,
                sha256_hex=result.original_sha256,
                profile=visual_profile,
                max_tiles=max_tiles,
                include_caption=include_caption,
            )

            payload = _encode_result_dict(result, visual, include_artifacts=True)
            payload["nxc_b64"] = base64.b64encode(tmp_nxc.read_bytes()).decode("ascii")
            return payload

        except EncodingCancelledError as exc:
            raise HTTPException(status_code=499, detail=str(exc)) from exc
        except (ValueError, SecurityError, FormatError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Encoding failed: {exc}") from exc
    # TemporaryDirectory automatically deleted here — zero residual files on disk!


@app.post("/api/encode/stream")
def api_encode_stream(
    file: UploadFile = File(...),
    visual_profile: str = Form(DEFAULT_VISUAL_PROFILE),
    compression_strategy: str = Form("auto"),
    compress: bool = Form(True),
    enable_ecc: bool = Form(False),
    password: str | None = Form(None),
    chunk_size: int = Form(256 * 1024),
) -> StreamingResponse:
    """Stream any large file directly to a downloadable `.nxc` and wipe temp dir immediately afterward."""
    if visual_profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {visual_profile}")
    clean_password = password if password and password.strip() else None
    raw_filename = sanitize_filename(file.filename or "uploaded_file")

    tmp_dir_str = tempfile.mkdtemp(prefix="nexcode_stream_enc_")
    tmp_dir = Path(tmp_dir_str)
    tmp_in = tmp_dir / "input.bin"
    tmp_nxc = tmp_dir / "output.nxc"

    try:
        _save_upload_streaming(file, tmp_in)
        opts = EncodeOptions(
            chunk_size=chunk_size,
            compress=compress,
            compression_strategy=compression_strategy if compress else "none",
            password=clean_password,
            enable_ecc=enable_ecc,
            visual_profile=visual_profile,
        )
        result = encode_file(
            input_path=tmp_in,
            output_path=tmp_nxc,
            options=opts,
            display_filename=raw_filename,
        )
        # Immediately delete original file before streaming .nxc back
        tmp_in.unlink(missing_ok=True)

        dl_name = sanitize_filename(f"{Path(result.filename).stem}.nxc")
        stats_header = json.dumps(
            {
                "code_id": result.code_id,
                "format_version": result.format_version,
                "filename": result.filename,
                "mime_type": result.mime_type,
                "content_category": result.content_category,
                "original_size": result.original_size,
                "compressed_payload_size": result.compressed_payload_size,
                "container_size": result.container_size,
                "compression_percentage": result.compression_percentage,
                "payload_compression_percentage": result.payload_compression_percentage,
                "encoding_overhead_bytes": result.encoding_overhead_bytes,
                "is_smaller_than_original": result.is_smaller_than_original,
                "processing_time_ms": result.processing_time_ms,
                "compression_alg": result.compression_alg,
                "compression_reason": result.compression_reason,
                "original_sha256": result.original_sha256,
                "chunk_count": result.chunk_count,
                "encrypted": result.encrypted,
                "ecc_enabled": result.ecc_enabled,
                "server_storage": "none_temp_deleted",
            },
            separators=(",", ":"),
        )
        return StreamingResponse(
            _iter_file_chunks(tmp_nxc),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{dl_name}"',
                "X-Content-Type-Options": "nosniff",
                "X-NEXCODE-Stats": stats_header,
                "Access-Control-Expose-Headers": "X-NEXCODE-Stats",
            },
            background=BackgroundTask(_cleanup_dir, tmp_dir_str),
        )
    except Exception:
        _cleanup_dir(tmp_dir_str)
        raise


@app.post("/api/render-visual")
def api_render_visual_from_nxc(
    file: UploadFile = File(...),
    visual_profile: str = Form(DEFAULT_VISUAL_PROFILE),
    max_visual_tiles: int = Form(MAX_VISUAL_TILES_DEFAULT),
    include_caption: bool = Form(True),
) -> dict[str, Any]:
    """Generate visual PNG/ZIP artifacts from an already-encoded `.nxc` container (statelessly)."""
    if visual_profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {visual_profile}")
    max_tiles = max(1, min(1024, int(max_visual_tiles)))

    with tempfile.TemporaryDirectory(prefix="nexcode_vis_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        tmp_nxc = tmp_dir / "input.nxc"
        tmp_vis = tmp_dir / "visual"
        try:
            _save_upload_streaming(file, tmp_nxc)
            info = inspect_file(tmp_nxc)
            visual = generate_visual_for_nxc(
                nxc_path=tmp_nxc,
                out_dir=tmp_vis,
                code_id=info.code_id,
                filename=info.filename,
                original_size=info.original_size,
                sha256_hex="",
                profile=visual_profile,
                max_tiles=max_tiles,
                include_caption=include_caption,
            )
            out: dict[str, Any] = {
                "code_id": info.code_id,
                "mode": visual.mode,
                "visual_profile": visual.profile,
                "total_tiles": visual.total_tiles,
                "tiles_generated": visual.tiles_generated,
                "payload_bytes_per_tile": visual.payload_capacity_per_tile,
                "visual_note": visual.note,
            }
            if visual.tiles_generated:
                if visual.total_tiles == 1 and visual.tiles:
                    out["visual_png_b64"] = _encode_b64_if_fits(visual.tiles[0].path)
                else:
                    out["contact_sheet_b64"] = _encode_b64_if_fits(visual.contact_sheet_path)
                    out["tiles_zip_b64"] = _encode_b64_if_fits(visual.zip_path)
                    out["tiles_preview_b64"] = [
                        _encode_b64_if_fits(t.path, limit=2 * 1024 * 1024)
                        for t in visual.tiles[:16]
                    ]
            return out
        except (FormatError, UnsupportedVersionError, SecurityError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/scan/inspect-nxc")
def api_inspect_nxc(file: UploadFile = File(...)) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="nexcode_insp_") as tmp_dir_str:
        tmp_path = Path(tmp_dir_str) / "inspect.nxc"
        try:
            _save_upload_streaming(file, tmp_path)
            info = inspect_file(tmp_path)
            return {
                "code_id": info.code_id,
                "format_version": info.format_version,
                "filename": info.filename,
                "mime_type": info.mime_type,
                "original_size": info.original_size,
                "chunk_count": info.chunk_count,
                "compressed": info.compressed,
                "compression_alg": info.compression_alg,
                "encrypted": info.encrypted,
                "ecc_enabled": info.ecc_enabled,
                "mode": info.mode,
                "created_at": info.created_at,
                "server_storage": "none_temp_deleted",
            }
        except UnsupportedVersionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (FormatError, SecurityError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


def _decode_nxc_inline(nxc_path: Path, out_path: Path, password: str | None = None) -> dict[str, Any]:
    try:
        res = decode_file(nxc_path, out_path, password=password or None)
        if res.bytes_written > MAX_INLINE_API_BYTES:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Recovered file ({res.bytes_written:,} B) exceeds inline JSON limit "
                    f"({MAX_INLINE_API_BYTES:,} B). Use /api/scan/container/stream for direct download."
                ),
            )
        file_b64 = base64.b64encode(out_path.read_bytes()).decode("ascii")
        previewable = can_preview_inline(res.info.mime_type, res.info.filename)
        return {
            "status": "verified",
            "format_version": res.info.format_version,
            "mode": res.info.mode,
            "created_at": res.info.created_at,
            "compression_alg": res.info.compression_alg,
            "compressed": res.info.compressed,
            "encrypted": res.info.encrypted,
            "ecc_enabled": res.info.ecc_enabled,
            "processing_time_ms": res.processing_time_ms,
            "processing_location": "stateless_api",
            "server_storage": "none_temp_deleted",
            "recovered": {
                "code_id": res.info.code_id,
                "filename": res.info.filename,
                "mime_type": res.info.mime_type,
                "size": res.bytes_written,
                "sha256": res.original_sha256,
                "verified": True,
                "corrected_symbols": res.corrected_symbols,
                "previewable": previewable,
                "file_b64": file_b64,
            },
        }
    except DecryptionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except UnsupportedVersionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (FormatError, IntegrityError, SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/scan/container")
def api_scan_container(
    file: UploadFile = File(...),
    password: str | None = Form(None),
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="nexcode_dec_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        tmp_nxc = tmp_dir / "input.nxc"
        tmp_out = tmp_dir / "recovered.bin"
        _save_upload_streaming(file, tmp_nxc)
        return _decode_nxc_inline(tmp_nxc, tmp_out, password=password)


@app.post("/api/scan/container/stream")
def api_scan_container_stream(
    file: UploadFile = File(...),
    password: str | None = Form(None),
) -> StreamingResponse:
    """Verify SHA-256 and stream recovered original file straight back, wiping temp dir immediately."""
    tmp_dir_str = tempfile.mkdtemp(prefix="nexcode_stream_dec_")
    tmp_dir = Path(tmp_dir_str)
    tmp_nxc = tmp_dir / "input.nxc"
    tmp_out = tmp_dir / "recovered.bin"
    try:
        _save_upload_streaming(file, tmp_nxc)
        res = decode_file(tmp_nxc, tmp_out, password=password or None)
        tmp_nxc.unlink(missing_ok=True)
        return StreamingResponse(
            _iter_file_chunks(tmp_out),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{sanitize_filename(res.info.filename)}"',
                "X-Content-Type-Options": "nosniff",
                "X-NEXCODE-SHA256": res.original_sha256,
                "X-NEXCODE-Verified": "true",
                "X-NEXCODE-Code-ID": res.info.code_id,
                "Access-Control-Expose-Headers": "X-NEXCODE-SHA256, X-NEXCODE-Verified, X-NEXCODE-Code-ID",
            },
            background=BackgroundTask(_cleanup_dir, tmp_dir_str),
        )
    except DecryptionError as exc:
        _cleanup_dir(tmp_dir_str)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except UnsupportedVersionError as exc:
        _cleanup_dir(tmp_dir_str)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (FormatError, IntegrityError, SecurityError) as exc:
        _cleanup_dir(tmp_dir_str)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception:
        _cleanup_dir(tmp_dir_str)
        raise


@app.post("/api/scan/image-tile")
def api_scan_single_tile(file: UploadFile = File(...)) -> dict[str, Any]:
    """Scan one visual tile in memory (used by live camera loop to collect segments)."""
    img_bytes = file.file.read()
    try:
        tile = scan_image_bytes(img_bytes)
    except ScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "code_id": tile.code_id,
        "version": tile.version,
        "tile_index": tile.tile_index,
        "total_tiles": tile.total_tiles,
        "payload_len": len(tile.payload),
        "profile": tile.profile,
        "grid_size": tile.grid_size,
        "corrected_symbols": tile.corrected_symbols,
        "rotation_deg": tile.rotation_deg,
    }


@app.post("/api/scan/images")
def api_scan_images(
    files: list[UploadFile] = File(...),
    password: str | None = Form(None),
) -> dict[str, Any]:
    """Scan visual NEXCODE image(s) with OpenCV, reassemble Mode B, verify SHA-256, wipe temp dir."""
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one NEXCODE image.")

    decoded_tiles: list[DecodedTile] = []
    scan_errors: list[dict[str, str]] = []

    for f in files:
        raw = f.file.read()
        try:
            decoded_tiles.append(scan_image_bytes(raw))
        except ScanError as exc:
            scan_errors.append({"file": sanitize_filename(f.filename or "image"), "error": str(exc)})

    if not decoded_tiles:
        return JSONResponse(
            status_code=400,
            content={
                "status": "scan_failed",
                "detail": scan_errors[0]["error"] if scan_errors else "No NEXCODE detected in uploaded image(s).",
                "errors": scan_errors,
            },
        )

    try:
        code_id, container_bytes, tile_corrected = reassemble_tiles(decoded_tiles)
    except IncompleteCodeError as exc:
        tile0 = decoded_tiles[0]
        received = sorted({t.tile_index + 1 for t in decoded_tiles})
        missing = [i + 1 for i in range(tile0.total_tiles) if (i + 1) not in received]
        return JSONResponse(
            status_code=422,
            content={
                "status": "incomplete",
                "detail": str(exc),
                "code_id": tile0.code_id,
                "total_tiles": tile0.total_tiles,
                "received_segments": received,
                "missing_segments": missing,
                "scan_errors": scan_errors,
            },
        )
    except ScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with tempfile.TemporaryDirectory(prefix="nexcode_vis_dec_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        tmp_nxc = tmp_dir / "reassembled.nxc"
        tmp_out = tmp_dir / "recovered.bin"
        tmp_nxc.write_bytes(container_bytes)
        result = _decode_nxc_inline(tmp_nxc, tmp_out, password=password)
        result["tiles_scanned"] = len(decoded_tiles)
        result["visual_ecc_corrected"] = tile_corrected
        result["code_id"] = code_id
        if scan_errors:
            result["scan_warnings"] = scan_errors
        return result


# Mount static frontend last so API routes take precedence
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
