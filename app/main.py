"""NEXCODE v0.1 — FastAPI Backend Server.

Provides REST endpoints for:
  - Encoding any binary file into a self-contained `.nxc` container + visual Mode A / Mode B artifacts.
  - Streaming/importing `.nxc` containers, inspecting metadata, and SHA-256-verified recovery.
  - Scanning single or multi-tile visual NEXCODE images using OpenCV (file upload or camera frame).
  - Safe inline previews (never executing binaries or rendering HTML/SVG).
  - Local Mode library management (`My Codes`) and Settings (with optional Cloud Mode config).
"""

from __future__ import annotations

import io
import os
import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from nexcode import __app_name__, __format_version__, __version__
from nexcode.constants import DEFAULT_VISUAL_PROFILE, VISUAL_PROFILES
from nexcode.crypto import DecryptionError
from nexcode.decoder import IntegrityError, decode_file, inspect_file
from nexcode.encoder import EncodeOptions, EncodingCancelledError, encode_file
from nexcode.format import FormatError, UnsupportedVersionError
from nexcode.jobs import JobRegistry
from nexcode.scanner import (
    DecodedTile,
    IncompleteCodeError,
    ScanError,
    reassemble_tiles,
    scan_image_bytes,
)
from nexcode.security import (
    TEXT_PREVIEW_MIMES,
    SecurityError,
    can_preview_inline,
    safe_join,
    sanitize_filename,
    validate_code_id,
)
from nexcode.storage import LibraryEntry, LocalLibraryStore
from nexcode.visual import estimate_visual_tiles, generate_visual_for_nxc, get_visual_capacity

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("NEXCODE_DATA_DIR", str(BASE_DIR / "data")))
STATIC_DIR = Path(__file__).resolve().parent / "static"

store = LocalLibraryStore(DATA_DIR)
jobs = JobRegistry()

# In-memory registry of verified recovered files awaiting preview/download (token -> metadata)
_RECOVERED_TOKENS: dict[str, dict[str, Any]] = {}

app = FastAPI(
    title="NEXCODE",
    version=__version__,
    description="Universal File-to-Code Encoding, Scanning & Recovery API",
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    return response


def _save_upload_streaming(upload: UploadFile, dst: Path, chunk_size: int = 1024 * 1024) -> int:
    """Stream an incoming UploadFile to disk using bounded memory."""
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


def _register_recovered(file_path: Path, filename: str, mime_type: str, sha256_hex: str, size: int, code_id: str, corrected: int = 0) -> dict[str, Any]:
    token = uuid.uuid4().hex
    previewable = can_preview_inline(mime_type, filename)
    record = {
        "token": token,
        "code_id": code_id,
        "filename": sanitize_filename(filename),
        "mime_type": mime_type,
        "size": size,
        "sha256": sha256_hex,
        "verified": True,
        "corrected_symbols": corrected,
        "previewable": previewable,
        "path": str(file_path),
    }
    _RECOVERED_TOKENS[token] = record
    return {k: v for k, v in record.items() if k != "path"}


def _entry_with_urls(entry: dict[str, Any]) -> dict[str, Any]:
    cid = entry["code_id"]
    vdir = store.visual_dir(cid)
    has_single_png = (vdir / "nexcode.png").exists()
    has_sheet = (vdir / "contact_sheet.png").exists()
    has_zip = (vdir / "visual_tiles.zip").exists()
    tile_files = sorted(p.name for p in vdir.glob("tile_*.png")) if vdir.exists() else []
    enriched = dict(entry)
    enriched["urls"] = {
        "nxc_download": f"/api/codes/{cid}/export/nxc",
        "single_png": f"/api/codes/{cid}/visual/nexcode.png" if has_single_png else None,
        "contact_sheet": f"/api/codes/{cid}/visual/contact_sheet.png" if has_sheet else None,
        "tiles_zip": f"/api/codes/{cid}/export/tiles-zip" if has_zip else None,
        "tiles": [f"/api/codes/{cid}/visual/{name}" for name in tile_files],
    }
    return enriched


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "app": __app_name__,
        "version": __version__,
        "format_version": __format_version__,
        "status": "ok",
        "storage_mode": store.settings.get_all()["storage_mode"],
    }


@app.get("/api/stats")
def api_stats() -> dict[str, Any]:
    s = store.stats()
    s["profiles"] = [
        {
            "name": name,
            "grid_size": get_visual_capacity(name).grid_size,
            "module_px": get_visual_capacity(name).module_px,
            "payload_bytes_per_tile": get_visual_capacity(name).payload_capacity,
            "ecc_parity": get_visual_capacity(name).ecc_parity,
        }
        for name in ("compact", "standard", "dense", "ultra")
    ]
    return s


@app.get("/api/capacity-estimate")
def api_capacity_estimate(
    size_bytes: int = Query(..., ge=0),
    profile: str = Query(DEFAULT_VISUAL_PROFILE),
) -> dict[str, Any]:
    if profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {profile}")
    # Include modest NXC header/metadata overhead estimate (~280 bytes)
    est_nxc = size_bytes + 280
    est = estimate_visual_tiles(est_nxc, profile)
    est["input_bytes"] = size_bytes
    est["estimated_nxc_bytes_uncompressed"] = est_nxc
    est["honest_note"] = (
        "Visual tile counts assume uncompressed monochrome 2D matrices with RS error correction. "
        "Multi-GB files (1 GB–100 GB) are supported via streaming .nxc binary containers — NOT physically practical as millions of printed visual tiles."
    )
    return est


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    return {
        "settings": store.settings.get_all(),
        "cloud_status": store.cloud_adapter.status(),
    }


@app.put("/api/settings")
def api_update_settings(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        updated = store.settings.update(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"settings": updated, "cloud_status": store.cloud_adapter.status()}


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> dict[str, Any]:
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job.to_dict()


@app.post("/api/encode")
def api_encode_file(
    file: UploadFile = File(...),
    visual_profile: str | None = Form(None),
    compress: bool | None = Form(None),
    enable_ecc: bool | None = Form(None),
    password: str | None = Form(None),
    chunk_size: int | None = Form(None),
    save_to_library: bool = Form(True),
) -> dict[str, Any]:
    settings = store.settings.get_all()
    profile = visual_profile or settings["default_visual_profile"]
    use_compress = settings["default_compress"] if compress is None else compress
    use_ecc = settings["default_enable_ecc"] if enable_ecc is None else enable_ecc
    use_chunk_size = int(chunk_size or settings["default_chunk_size"])
    max_tiles = int(settings["max_visual_tiles"])
    include_caption = bool(settings["include_caption"])
    clean_password = password if password and password.strip() else None

    if profile not in VISUAL_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown visual profile: {profile}")

    raw_filename = sanitize_filename(file.filename or "uploaded_file")
    tmp_in = safe_join(store.temp_dir, f"in_{uuid.uuid4().hex}.bin")
    tmp_nxc = safe_join(store.temp_dir, f"out_{uuid.uuid4().hex}.nxc")
    job = jobs.create("encode", total_bytes=0)

    try:
        size = _save_upload_streaming(file, tmp_in)
        job.total_bytes = size

        opts = EncodeOptions(
            chunk_size=use_chunk_size,
            compress=use_compress,
            password=clean_password,
            enable_ecc=use_ecc,
            visual_profile=profile,
        )

        def _prog(done: int, total: int, stage: str) -> None:
            jobs.update(job.job_id, done, total, stage)

        result = encode_file(
            input_path=tmp_in,
            output_path=tmp_nxc,
            options=opts,
            display_filename=raw_filename,
            declared_mime=file.content_type if file.content_type and file.content_type != "application/octet-stream" else None,
            progress_cb=_prog,
            cancel_event=job.cancel_event,
        )

        # Generate into final library directory (even for non-saved temp exports, clean up only on delete if desired)
        target_dir = store.code_dir(result.code_id)
        target_nxc = store.nxc_path(result.code_id)
        target_vdir = store.visual_dir(result.code_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp_nxc), str(target_nxc))

        visual = generate_visual_for_nxc(
            nxc_path=target_nxc,
            out_dir=target_vdir,
            code_id=result.code_id,
            filename=result.filename,
            original_size=result.original_size,
            sha256_hex=result.original_sha256,
            profile=profile,
            max_tiles=max_tiles,
            include_caption=include_caption,
        )

        # Align displayed mode with actual visual tile count
        actual_mode = visual.mode
        entry = LibraryEntry(
            code_id=result.code_id,
            filename=result.filename,
            mime_type=result.mime_type,
            original_size=result.original_size,
            container_size=result.container_size,
            original_sha256=result.original_sha256,
            container_sha256=result.container_sha256,
            chunk_count=result.chunk_count,
            compressed=result.compressed,
            encrypted=result.encrypted,
            ecc_enabled=result.ecc_enabled,
            mode=actual_mode,
            visual_profile=profile,
            total_tiles=visual.total_tiles,
            tiles_generated=visual.tiles_generated,
            created_at=result.created_at,
            visual_note=visual.note,
            cloud_synced=False,
        )

        if save_to_library:
            store.add_entry(entry)

        payload = _entry_with_urls(entry.__dict__)
        payload["compressed_chunks"] = result.compressed_chunks
        payload["payload_bytes_per_tile"] = visual.payload_capacity_per_tile
        payload["saved"] = save_to_library
        payload["job_id"] = job.job_id
        jobs.complete(job.job_id, payload)
        return payload

    except EncodingCancelledError as exc:
        jobs.fail(job.job_id, str(exc), cancelled=True)
        raise HTTPException(status_code=499, detail=str(exc)) from exc
    except (ValueError, SecurityError, FormatError) as exc:
        jobs.fail(job.job_id, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        jobs.fail(job.job_id, str(exc))
        raise HTTPException(status_code=500, detail=f"Encoding failed: {exc}") from exc
    finally:
        tmp_in.unlink(missing_ok=True)
        tmp_nxc.unlink(missing_ok=True)


@app.get("/api/codes")
def api_list_codes() -> dict[str, Any]:
    entries = [_entry_with_urls(e) for e in store.list_entries()]
    return {"codes": entries, "count": len(entries)}


@app.get("/api/codes/{code_id}")
def api_get_code(code_id: str) -> dict[str, Any]:
    try:
        entry = store.get_entry(code_id)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not entry:
        raise HTTPException(status_code=404, detail="NEXCODE not found.")
    return _entry_with_urls(entry)


@app.post("/api/codes/{code_id}/save")
def api_save_code(code_id: str) -> dict[str, Any]:
    try:
        cid = validate_code_id(code_id)
        nxc = store.nxc_path(cid)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not nxc.exists():
        raise HTTPException(status_code=404, detail="NEXCODE artifact not found.")
    existing = store.get_entry(cid)
    if existing:
        return {"saved": True, "code": _entry_with_urls(existing)}
    info = inspect_file(nxc)
    vdir = store.visual_dir(cid)
    tiles = list(vdir.glob("tile_*.png")) if vdir.exists() else []
    single_ok = (vdir / "nexcode.png").exists()
    entry = LibraryEntry(
        code_id=info.code_id,
        filename=info.filename,
        mime_type=info.mime_type,
        original_size=info.original_size,
        container_size=nxc.stat().st_size,
        original_sha256="verify_on_decode",
        container_sha256="",
        chunk_count=info.chunk_count,
        compressed=info.compressed,
        encrypted=info.encrypted,
        ecc_enabled=info.ecc_enabled,
        mode="SINGLE" if single_ok else "SEGMENTED",
        visual_profile=info.metadata.get("visual_profile", {}).get("name", DEFAULT_VISUAL_PROFILE),
        total_tiles=1 if single_ok else len(tiles),
        tiles_generated=bool(single_ok or tiles),
        created_at=info.created_at,
    )
    store.add_entry(entry)
    return {"saved": True, "code": _entry_with_urls(entry.__dict__)}


@app.delete("/api/codes/{code_id}")
def api_delete_code(code_id: str) -> dict[str, Any]:
    try:
        deleted = store.delete_entry(code_id)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="NEXCODE not found.")
    return {"deleted": True, "code_id": code_id}


@app.get("/api/codes/{code_id}/export/nxc")
def api_export_nxc(code_id: str) -> FileResponse:
    try:
        cid = validate_code_id(code_id)
        path = store.nxc_path(cid)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not path.exists():
        raise HTTPException(status_code=404, detail="Container file not found.")
    entry = store.get_entry(cid)
    dl_name = f"{Path(entry['filename']).stem if entry else cid}.nxc"
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=sanitize_filename(dl_name),
        headers={"X-Content-Type-Options": "nosniff"},
    )


@app.get("/api/codes/{code_id}/export/tiles-zip")
def api_export_tiles_zip(code_id: str) -> FileResponse:
    try:
        cid = validate_code_id(code_id)
        zpath = safe_join(store.visual_dir(cid), "visual_tiles.zip")
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not zpath.exists():
        raise HTTPException(status_code=404, detail="Segmented visual ZIP not found.")
    return FileResponse(
        zpath,
        media_type="application/zip",
        filename=f"{cid}_tiles.zip",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@app.get("/api/codes/{code_id}/visual/{filename}")
def api_get_visual(code_id: str, filename: str) -> FileResponse:
    try:
        cid = validate_code_id(code_id)
        safe_file = sanitize_filename(filename)
        if not safe_file.endswith(".png"):
            raise HTTPException(status_code=400, detail="Only PNG visual artifacts are served.")
        path = safe_join(store.visual_dir(cid), safe_file)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not path.exists():
        raise HTTPException(status_code=404, detail="Visual artifact not found.")
    return FileResponse(path, media_type="image/png", headers={"X-Content-Type-Options": "nosniff"})


@app.post("/api/codes/{code_id}/decode")
def api_decode_saved_code(code_id: str, password: str | None = Form(None)) -> dict[str, Any]:
    """Decode and SHA-256 verify a saved code from My Codes."""
    try:
        cid = validate_code_id(code_id)
        nxc_path = store.nxc_path(cid)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not nxc_path.exists():
        raise HTTPException(status_code=404, detail="Saved .nxc container not found.")
    return _decode_nxc_to_token(nxc_path, password=password)


@app.post("/api/scan/inspect-nxc")
def api_inspect_nxc(file: UploadFile = File(...)) -> dict[str, Any]:
    tmp_path = safe_join(store.temp_dir, f"inspect_{uuid.uuid4().hex}.nxc")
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
            "encrypted": info.encrypted,
            "ecc_enabled": info.ecc_enabled,
            "mode": info.mode,
            "created_at": info.created_at,
        }
    except UnsupportedVersionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (FormatError, SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)


def _decode_nxc_to_token(nxc_path: Path, password: str | None = None) -> dict[str, Any]:
    out_id = uuid.uuid4().hex
    out_path = safe_join(store.recovered_dir, f"{out_id}.bin")
    try:
        res = decode_file(nxc_path, out_path, password=password or None)
        recovered = _register_recovered(
            file_path=out_path,
            filename=res.info.filename,
            mime_type=res.info.mime_type,
            sha256_hex=res.original_sha256,
            size=res.bytes_written,
            code_id=res.info.code_id,
            corrected=res.corrected_symbols,
        )
        return {
            "status": "verified",
            "format_version": res.info.format_version,
            "mode": res.info.mode,
            "created_at": res.info.created_at,
            "encrypted": res.info.encrypted,
            "compressed": res.info.compressed,
            "ecc_enabled": res.info.ecc_enabled,
            "recovered": recovered,
        }
    except DecryptionError as exc:
        out_path.unlink(missing_ok=True)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except UnsupportedVersionError as exc:
        out_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (FormatError, IntegrityError, SecurityError) as exc:
        out_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/scan/container")
def api_scan_container(
    file: UploadFile = File(...),
    password: str | None = Form(None),
) -> dict[str, Any]:
    tmp_path = safe_join(store.temp_dir, f"scan_{uuid.uuid4().hex}.nxc")
    try:
        _save_upload_streaming(file, tmp_path)
        return _decode_nxc_to_token(tmp_path, password=password)
    finally:
        tmp_path.unlink(missing_ok=True)


@app.post("/api/scan/image-tile")
def api_scan_single_tile(file: UploadFile = File(...)) -> dict[str, Any]:
    """Scan one visual tile (used by live camera loop to collect segments incrementally)."""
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
    """Scan one or more visual NEXCODE images, reassemble Mode B segments, and decode."""
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one NEXCODE image.")

    decoded_tiles: list[DecodedTile] = []
    scan_errors: list[dict[str, str]] = []

    for f in files:
        raw = f.file.read()
        try:
            tile = scan_image_bytes(raw)
            decoded_tiles.append(tile)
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

    tmp_nxc = safe_join(store.temp_dir, f"reassembled_{uuid.uuid4().hex}.nxc")
    try:
        tmp_nxc.write_bytes(container_bytes)
        result = _decode_nxc_to_token(tmp_nxc, password=password)
        result["tiles_scanned"] = len(decoded_tiles)
        result["visual_ecc_corrected"] = tile_corrected
        result["code_id"] = code_id
        if scan_errors:
            result["scan_warnings"] = scan_errors
        return result
    finally:
        tmp_nxc.unlink(missing_ok=True)


@app.get("/api/recovered/{token}/preview")
def api_preview_recovered(token: str) -> Response:
    rec = _RECOVERED_TOKENS.get(token)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovered file session expired or not found.")
    path = Path(rec["path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Recovered file missing from disk.")
    if not rec["previewable"]:
        raise HTTPException(
            status_code=403,
            detail="Inline preview disabled for this file type for security. Use verified Download instead.",
        )

    mime = rec["mime_type"]
    if mime in TEXT_PREVIEW_MIMES:
        # Cap inline text preview at 128 KiB to keep UI responsive
        with path.open("rb") as f:
            sample = f.read(128 * 1024)
        text = sample.decode("utf-8", errors="replace")
        return Response(
            content=text,
            media_type="text/plain; charset=utf-8",
            headers={"X-Content-Type-Options": "nosniff"},
        )

    return FileResponse(
        path,
        media_type=mime,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'inline; filename="{rec["filename"]}"',
            "Content-Security-Policy": "sandbox allow-downloads",
        },
    )


@app.get("/api/recovered/{token}/download")
def api_download_recovered(token: str) -> FileResponse:
    rec = _RECOVERED_TOKENS.get(token)
    if not rec or not rec.get("verified"):
        raise HTTPException(status_code=404, detail="Verified recovered file not found.")
    path = Path(rec["path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Recovered file missing from disk.")
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=rec["filename"],
        headers={
            "X-Content-Type-Options": "nosniff",
            "X-NEXCODE-SHA256": rec["sha256"],
            "X-NEXCODE-Verified": "true",
        },
    )


# Mount static frontend last so API routes take precedence
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
