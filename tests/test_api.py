"""Verify production static deployment serves assets only with strict CSP and zero upload APIs."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_static_site_serves_assets_with_restrictive_csp() -> None:
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert "NEXCODE" in r.text
    assert "100% Client-Side" in r.text
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert "'wasm-unsafe-eval'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["x-frame-options"] == "DENY"

    # Self-hosted OpenCV.js and core ES modules exist locally
    assert client.get("/js/app.js").status_code == 200
    assert client.get("/js/worker.js").status_code == 200
    assert client.get("/js/core/index.js").status_code == 200
    assert client.get("/js/core/scrypt.js").status_code == 200
    assert client.get("/js/core/scanner.js").status_code == 200
    assert client.get("/vendor/opencv.js").status_code == 200


def test_all_server_side_upload_and_storage_apis_removed() -> None:
    client = TestClient(app)
    removed_routes = [
        ("POST", "/api/encode"),
        ("POST", "/api/encode/stream"),
        ("POST", "/api/scan/container"),
        ("POST", "/api/scan/container/stream"),
        ("POST", "/api/scan/images"),
        ("POST", "/api/scan/image-tile"),
        ("POST", "/api/render-visual"),
        ("GET", "/api/codes"),
        ("GET", "/api/settings"),
    ]
    for method, path in removed_routes:
        resp = client.request(method, path)
        assert resp.status_code in (404, 405), f"{method} {path} still reachable ({resp.status_code})!"


def test_static_js_privacy_audit_zero_upload_calls() -> None:
    """Confirm no JS source file makes fetch/XHR/sendBeacon/WebSocket upload calls."""
    from pathlib import Path
    import re

    js_root = Path("app/static/js")
    forbidden = re.compile(r"\b(XMLHttpRequest|sendBeacon|WebSocket|EventSource|/api/)\b")
    for p in js_root.rglob("*.js"):
        txt = p.read_text(encoding="utf-8")
        m = forbidden.search(txt)
        assert m is None, f"Forbidden network reference {m.group(0)!r} found in {p}"
        # Allow fetch() only nowhere in our JS (we use Response(readable) for CompressionStream)
        assert not re.search(r"\bfetch\s*\(", txt), f"Unexpected fetch() found in {p}"

    # Confirm zero third-party CDN URLs in index.html or CSS (allow W3C SVG XML namespace string)
    for p in (Path("app/static/index.html"), Path("app/static/css/styles.css")):
        txt = p.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
        assert "https://" not in txt and "http://" not in txt, f"External URL found in {p}"
