"""End-to-end stateless zero-storage FastAPI integration tests for NEXCODE v0.2."""

from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_stateless_health_and_no_server_storage_endpoints() -> None:
    client = TestClient(app)
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["version"] == "0.2"
    assert body["format_version"] == 2
    assert body["storage_policy"] == "stateless_zero_storage"
    assert body["persists_original_files"] is False
    assert "zstd" in body["compression_algorithms"]

    # Confirm persistent server-side library endpoints were removed
    assert client.get("/api/codes").status_code == 404

    idx = client.get("/")
    assert idx.status_code == 200
    assert "NEXCODE v0.2" in idx.text
    assert idx.headers["x-content-type-options"] == "nosniff"
    assert idx.headers["cache-control"] == "no-store"


def test_stateless_encode_compress_visual_scan_and_zero_persistence(tmp_path: Path) -> None:
    client = TestClient(app)
    # Highly compressible text
    payload = b"NEXCODE v0.2 real Zstandard compression test line!\n" * 200
    enc_res = client.post(
        "/api/encode",
        files={"file": ("notes.txt", payload, "text/plain")},
        data={"compression_strategy": "zstd", "visual_profile": "standard"},
    )
    assert enc_res.status_code == 200, enc_res.text
    data = enc_res.json()
    assert data["format_version"] == 2
    assert data["compression_alg"] == "zstd"
    assert data["is_smaller_than_original"] is True
    assert data["compression_percentage"] > 80.0
    assert data["server_storage"] == "none_temp_deleted"
    assert data["original_sha256"] == hashlib.sha256(payload).hexdigest()

    nxc_bytes = base64.b64decode(data["nxc_b64"])
    assert nxc_bytes.startswith(b"NXC\x02\r\n\x1a\n")
    assert len(nxc_bytes) == data["container_size"]

    # Decode returned .nxc completely via stateless container endpoint
    cdec = client.post(
        "/api/scan/container",
        files={"file": ("notes.nxc", nxc_bytes, "application/octet-stream")},
    )
    assert cdec.status_code == 200, cdec.text
    rec = cdec.json()["recovered"]
    assert rec["verified"] is True
    assert rec["sha256"] == hashlib.sha256(payload).hexdigest()
    assert base64.b64decode(rec["file_b64"]) == payload
    assert cdec.json()["server_storage"] == "none_temp_deleted"

    # If single visual PNG was generated, scan it back with OpenCV
    if data.get("visual_png_b64"):
        png_bytes = base64.b64decode(data["visual_png_b64"])
        scan = client.post(
            "/api/scan/images",
            files=[("files", ("code.png", png_bytes, "image/png"))],
        )
        assert scan.status_code == 200, scan.text
        assert base64.b64decode(scan.json()["recovered"]["file_b64"]) == payload


def test_stateless_streaming_encode_and_decode() -> None:
    client = TestClient(app)
    payload = b"Streaming stateless roundtrip line.\n" * 500
    enc = client.post(
        "/api/encode/stream",
        files={"file": ("stream.txt", payload, "text/plain")},
        data={"compression_strategy": "auto"},
    )
    assert enc.status_code == 200
    stats = json.loads(enc.headers["x-nexcode-stats"])
    assert stats["server_storage"] == "none_temp_deleted"
    assert stats["original_sha256"] == hashlib.sha256(payload).hexdigest()
    nxc_bytes = enc.content

    dec = client.post(
        "/api/scan/container/stream",
        files={"file": ("stream.nxc", nxc_bytes, "application/octet-stream")},
    )
    assert dec.status_code == 200
    assert dec.headers["x-nexcode-verified"] == "true"
    assert dec.headers["x-nexcode-sha256"] == hashlib.sha256(payload).hexdigest()
    assert dec.content == payload


def test_api_render_visual_from_nxc_and_incomplete_mode_b() -> None:
    client = TestClient(app)
    payload = os.urandom(3000)
    enc = client.post(
        "/api/encode",
        files={"file": ("blob.bin", payload, "application/octet-stream")},
        data={"visual_profile": "standard", "compression_strategy": "auto"},
    )
    assert enc.status_code == 200
    data = enc.json()
    assert data["mode"] == "SEGMENTED"
    assert data["compression_alg"] == "none"
    assert data["is_smaller_than_original"] is False

    # Render visual directly from .nxc container (client-side workflow)
    nxc_bytes = base64.b64decode(data["nxc_b64"])
    vis = client.post(
        "/api/render-visual",
        files={"file": ("blob.nxc", nxc_bytes, "application/octet-stream")},
        data={"visual_profile": "standard"},
    )
    assert vis.status_code == 200
    tiles_b64 = vis.json()["tiles_preview_b64"]
    assert len(tiles_b64) >= 3

    # Upload only first tile -> 422 incomplete
    first_png = base64.b64decode(tiles_b64[0])
    inc = client.post("/api/scan/images", files=[("files", ("t1.png", first_png, "image/png"))])
    assert inc.status_code == 422
    assert inc.json()["status"] == "incomplete"

    # Upload all tiles in reverse order -> 200 verified
    all_files = [("files", (f"t{i}.png", base64.b64decode(b), "image/png")) for i, b in enumerate(reversed(tiles_b64))]
    ok = client.post("/api/scan/images", files=all_files)
    assert ok.status_code == 200, ok.text
    assert base64.b64decode(ok.json()["recovered"]["file_b64"]) == payload


def test_api_marks_html_not_previewable_and_estimates_100gb() -> None:
    client = TestClient(app)
    evil = b"<script>alert(1)</script>"
    enc = client.post("/api/encode", files={"file": ("page.html", evil, "text/html")}).json()
    nxc_bytes = base64.b64decode(enc["nxc_b64"])
    dec = client.post("/api/scan/container", files={"file": ("page.nxc", nxc_bytes, "application/octet-stream")}).json()
    assert dec["recovered"]["previewable"] is False

    est = client.get("/api/capacity-estimate", params={"size_bytes": 100 * 1024**3, "profile": "ultra"})
    assert est.status_code == 200
    assert est.json()["estimated_tiles"] > 1_000_000
    assert est.json()["within_request_tile_limit"] is False
