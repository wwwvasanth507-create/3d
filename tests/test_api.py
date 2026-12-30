"""End-to-end FastAPI integration tests for NEXCODE v0.1 web API."""

from __future__ import annotations

import hashlib
import importlib
from pathlib import Path

from fastapi.testclient import TestClient


def _make_client(tmp_data_dir: Path) -> TestClient:
    import app.main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app)


def test_full_api_encode_scan_preview_download_delete(tmp_data_dir: Path) -> None:
    client = _make_client(tmp_data_dir)

    # 1. Health & static index
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["version"] == "0.1"
    idx = client.get("/")
    assert idx.status_code == 200
    assert "NEXCODE" in idx.text
    assert idx.headers["x-content-type-options"] == "nosniff"

    # 2. Encode Mode A file
    payload = b"Hello NEXCODE API end-to-end offline recovery!"
    enc_res = client.post(
        "/api/encode",
        files={"file": ("hello.txt", payload, "text/plain")},
        data={"visual_profile": "standard", "compress": "true", "save_to_library": "true"},
    )
    assert enc_res.status_code == 200, enc_res.text
    data = enc_res.json()
    cid = data["code_id"]
    assert data["mode"] == "SINGLE"
    assert data["original_sha256"] == hashlib.sha256(payload).hexdigest()
    assert data["urls"]["single_png"] is not None

    # 3. Export PNG & .nxc container
    png_bytes = client.get(data["urls"]["single_png"]).content
    nxc_bytes = client.get(data["urls"]["nxc_download"]).content
    assert png_bytes.startswith(b"\x89PNG")
    assert nxc_bytes.startswith(b"NXC\x01\r\n\x1a\n")

    # 4. Scan visual PNG back via /api/scan/images
    scan_res = client.post(
        "/api/scan/images",
        files=[("files", ("code.png", png_bytes, "image/png"))],
    )
    assert scan_res.status_code == 200, scan_res.text
    rec = scan_res.json()["recovered"]
    assert rec["verified"] is True
    assert rec["sha256"] == hashlib.sha256(payload).hexdigest()

    # 5. Preview and verified download
    prev = client.get(f"/api/recovered/{rec['token']}/preview")
    assert prev.status_code == 200
    assert prev.content == payload

    dl = client.get(f"/api/recovered/{rec['token']}/download")
    assert dl.status_code == 200
    assert dl.content == payload
    assert dl.headers["x-nexcode-verified"] == "true"

    # 6. Import .nxc inspect + decode
    insp = client.post("/api/scan/inspect-nxc", files={"file": ("hello.nxc", nxc_bytes, "application/octet-stream")})
    assert insp.status_code == 200
    assert insp.json()["code_id"] == cid

    cdec = client.post("/api/scan/container", files={"file": ("hello.nxc", nxc_bytes, "application/octet-stream")})
    assert cdec.status_code == 200
    assert cdec.json()["recovered"]["sha256"] == hashlib.sha256(payload).hexdigest()

    # 7. My Codes list & delete
    listed = client.get("/api/codes").json()
    assert listed["count"] == 1
    assert listed["codes"][0]["code_id"] == cid

    deleted = client.delete(f"/api/codes/{cid}")
    assert deleted.status_code == 200
    assert client.get("/api/codes").json()["count"] == 0


def test_api_blocks_html_inline_preview(tmp_data_dir: Path) -> None:
    client = _make_client(tmp_data_dir)
    evil = b"<script>alert(1)</script>"
    enc = client.post("/api/encode", files={"file": ("page.html", evil, "text/html")}).json()
    dec = client.post(f"/api/codes/{enc['code_id']}/decode").json()
    rec = dec["recovered"]
    assert rec["previewable"] is False
    prev = client.get(f"/api/recovered/{rec['token']}/preview")
    assert prev.status_code == 403
    # Verified download still works as attachment
    dl = client.get(f"/api/recovered/{rec['token']}/download")
    assert dl.status_code == 200
    assert dl.content == evil


def test_api_settings_and_capacity_estimate(tmp_data_dir: Path) -> None:
    client = _make_client(tmp_data_dir)
    upd = client.put("/api/settings", json={"default_visual_profile": "dense", "max_visual_tiles": 128})
    assert upd.status_code == 200
    assert upd.json()["settings"]["default_visual_profile"] == "dense"

    est = client.get("/api/capacity-estimate", params={"size_bytes": 100 * 1024**3, "profile": "ultra"})
    assert est.status_code == 200
    assert est.json()["estimated_tiles"] > 1_000_000
    assert est.json()["within_request_tile_limit"] is False


def test_api_incomplete_mode_b_reports_missing_segments(tmp_data_dir: Path) -> None:
    import os
    client = _make_client(tmp_data_dir)
    payload = os.urandom(3000)
    enc = client.post(
        "/api/encode",
        files={"file": ("blob.bin", payload, "application/octet-stream")},
        data={"visual_profile": "standard", "compress": "false"},
    )
    assert enc.status_code == 200
    data = enc.json()
    assert data["mode"] == "SEGMENTED"
    tiles = data["urls"]["tiles"]
    assert len(tiles) >= 3

    # Upload only the first tile -> expect 422 incomplete with missing segments
    first_png = client.get(tiles[0]).content
    scan = client.post(
        "/api/scan/images",
        files=[("files", ("tile1.png", first_png, "image/png"))],
    )
    assert scan.status_code == 422
    body = scan.json()
    assert body["status"] == "incomplete"
    assert body["received_segments"] == [1]
    assert len(body["missing_segments"]) == len(tiles) - 1

    # Upload all tiles in reverse order -> expect 200 verified recovery
    files = [("files", (f"t{i}.png", client.get(u).content, "image/png")) for i, u in enumerate(reversed(tiles))]
    ok = client.post("/api/scan/images", files=files)
    assert ok.status_code == 200, ok.text
    assert ok.json()["recovered"]["sha256"] == hashlib.sha256(payload).hexdigest()

