"""Cross-language golden vector tests: Python ↔ JavaScript Browser Engine.

Verifies exact byte-level interoperability for:
  1. Pure-JS scrypt vs. Python `cryptography` Scrypt
  2. Python NXC v1 → JS decoder (preserving code_id!)
  3. Python NXC v2 (zlib + AES-256-GCM + scrypt + RS ECC) → JS decoder
  4. JS NXC v2 (zlib + AES-256-GCM + scrypt + RS ECC) → Python decoder
  5. Python Pillow visual PNG → JS Pure-JS scanner
  6. JS rendered visual pixels → Python OpenCV scanner
  7. JS ZIP bundle → Python zipfile
  8. Full JS unit test suite (`tests/js/test_core.mjs`)
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import uuid
import zipfile
import zlib
from pathlib import Path

from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from PIL import Image

from nexcode.constants import COMP_NONE, FLAG_COMPRESSED, NXC_FORMAT_VERSION_V1
from nexcode.decoder import decode_file
from nexcode.ecc import crc32
from nexcode.encoder import EncodeOptions, encode_file
from nexcode.format import CHUNK_CRC_STRUCT, NXCChunkHeader, NXCFooter, NXCHeader, serialize_metadata
from nexcode.scanner import scan_image_file
from nexcode.visual import generate_visual_for_nxc


def _run_node(script: str, env_data: dict[str, str]) -> str:
    res = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        env={**__import__("os").environ, **env_data},
    )
    assert res.returncode == 0, f"Node failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"
    return res.stdout.strip()


def test_js_core_unit_suite() -> None:
    res = subprocess.run(["node", "tests/js/test_core.mjs"], capture_output=True, text=True)
    assert res.returncode == 0, f"JS suite failed:\n{res.stdout}\n{res.stderr}"
    assert "ALL 7 PURE-JS NEXCODE TESTS PASSED" in res.stdout


def test_scrypt_parity_python_vs_js() -> None:
    pw = "CrossLang#Password2026!"
    salt = b"0123456789abcdef"
    py_key = Scrypt(salt=salt, length=32, n=16384, r=8, p=1).derive(pw.encode("utf-8")).hex()
    js_key = _run_node(
        """
        import { scrypt, bytesToHex } from "./app/static/js/core/index.js";
        const dk = scrypt(process.env.PW, new TextEncoder().encode(process.env.SALT), 16384, 8, 1, 32);
        console.log(bytesToHex(dk));
        """,
        {"PW": pw, "SALT": salt.decode("ascii")},
    )
    assert js_key == py_key


def test_python_v1_and_v2_encrypted_ecc_decode_in_js(tmp_path: Path) -> None:
    # 1. Legacy NXC v1 container -> JS
    payload = b"Legacy v1 cross-language test!" * 15
    comp = zlib.compress(payload)
    cid = uuid.uuid4().bytes
    meta = {
        "app_version": "0.1", "compression": "zlib", "created_at": "2026-12-29T00:00:00+00:00",
        "encryption": None, "filename": "v1.txt", "mime_type": "text/plain", "mode": "SINGLE",
    }
    mb = serialize_metadata(meta)
    hdr = NXCHeader(NXC_FORMAT_VERSION_V1, FLAG_COMPRESSED, cid, 65536, 0, len(payload), 1, len(mb), crc32(mb), COMP_NONE)
    ch = NXCChunkHeader(0, len(payload), len(comp), 1).pack()
    v1_path = tmp_path / "py_v1.nxc"
    v1_path.write_bytes(
        hdr.pack() + mb + ch + comp + CHUNK_CRC_STRUCT.pack(crc32(ch + comp))
        + NXCFooter(hashlib.sha256(payload).digest(), len(payload), 1).pack()
    )

    out_v1 = _run_node(
        """
        import fs from "node:fs";
        import { createByteSource, createMemorySink, decodeStream } from "./app/static/js/core/index.js";
        const raw = fs.readFileSync(process.env.IN);
        const sink = createMemorySink();
        const res = await decodeStream({ source: createByteSource(raw), sink });
        console.log(JSON.stringify({ v: res.info.format_version, id: res.info.code_id, sha: res.original_sha256 }));
        """,
        {"IN": str(v1_path)},
    )
    j1 = json.loads(out_v1)
    assert j1["v"] == 1
    assert j1["id"] == hdr.code_id
    assert j1["sha"] == hashlib.sha256(payload).hexdigest()

    # 2. Encrypted + ECC NXC v2 (Python -> JS)
    secret = b"Encrypted + ECC cross-language vector!\n" * 120
    src = tmp_path / "secret.txt"
    nxc2 = tmp_path / "py_v2_enc.nxc"
    src.write_bytes(secret)
    enc = encode_file(
        src, nxc2,
        EncodeOptions(compress=True, compression_strategy="zlib", password="GoldenVectorPassword!", enable_ecc=True),
    )

    out_v2 = _run_node(
        """
        import fs from "node:fs";
        import { createByteSource, createMemorySink, decodeStream } from "./app/static/js/core/index.js";
        const raw = fs.readFileSync(process.env.IN);
        const sink = createMemorySink();
        const res = await decodeStream({ source: createByteSource(raw), sink, password: process.env.PW });
        console.log(JSON.stringify({ id: res.info.code_id, sha: res.original_sha256, verified: res.verified }));
        """,
        {"IN": str(nxc2), "PW": "GoldenVectorPassword!"},
    )
    j2 = json.loads(out_v2)
    assert j2["verified"] is True
    assert j2["id"] == enc.code_id
    assert j2["sha"] == enc.original_sha256


def test_js_encrypted_ecc_v2_decodes_in_python(tmp_path: Path) -> None:
    out_nxc = tmp_path / "js_v2_enc.nxc"
    out_dec = tmp_path / "js_decoded.txt"
    meta_json = _run_node(
        """
        import fs from "node:fs";
        import { webcrypto } from "node:crypto";
        import { createByteSource, createMemorySink, encodeStream } from "./app/static/js/core/index.js";
        if (!globalThis.crypto) globalThis.crypto = webcrypto;
        const data = new TextEncoder().encode("JS-to-Python AES-256-GCM + scrypt + RS ECC!\\n".repeat(100));
        const sink = createMemorySink();
        const res = await encodeStream({
          source: createByteSource(data),
          sink,
          filename: "from_js.txt",
          compress: true,
          compressionStrategy: "zlib",
          password: "JsToPythonPassword#9",
          enableEcc: true,
        });
        fs.writeFileSync(process.env.OUT, sink.toUint8Array());
        console.log(JSON.stringify({ id: res.code_id, sha: res.original_sha256 }));
        """,
        {"OUT": str(out_nxc)},
    )
    meta = json.loads(meta_json)
    dec = decode_file(out_nxc, out_dec, password="JsToPythonPassword#9")
    assert dec.verified is True
    assert dec.info.code_id == meta["id"]
    assert dec.original_sha256 == meta["sha"]
    assert out_dec.read_bytes() == b"JS-to-Python AES-256-GCM + scrypt + RS ECC!\n" * 100


def test_visual_interop_python_pillow_to_js_and_js_to_python_opencv(tmp_path: Path) -> None:
    # A. Python Pillow PNG -> JS Pure-JS scanner
    src = tmp_path / "vis.txt"
    nxc = tmp_path / "vis.nxc"
    content = b"Visual cross-language Python Pillow -> JS scanner!"
    src.write_bytes(content)
    enc = encode_file(src, nxc, EncodeOptions(compression_strategy="zlib", visual_profile="standard"))
    vis = generate_visual_for_nxc(nxc, tmp_path / "py_vis", enc.code_id, src.name, enc.original_size, enc.original_sha256, profile="standard")
    with Image.open(vis.tiles[0].path).convert("RGBA") as im:
        raw_rgba = tmp_path / "py_vis.rgba"
        raw_rgba.write_bytes(im.tobytes())
        w, h = im.size

    js_scan = _run_node(
        """
        import fs from "node:fs";
        import { scanImageRgba, createByteSource, createMemorySink, decodeStream } from "./app/static/js/core/index.js";
        const rgba = new Uint8ClampedArray(fs.readFileSync(process.env.RGBA));
        const tile = scanImageRgba(rgba, Number(process.env.W), Number(process.env.H));
        const out = createMemorySink();
        const dec = await decodeStream({ source: createByteSource(tile.payload), sink: out });
        console.log(JSON.stringify({ id: tile.code_id, sha: dec.original_sha256 }));
        """,
        {"RGBA": str(raw_rgba), "W": str(w), "H": str(h)},
    )
    js_res = json.loads(js_scan)
    assert js_res["id"] == enc.code_id
    assert js_res["sha"] == enc.original_sha256

    # B. JS visual pixels -> PNG -> Python OpenCV scanner
    js_out_rgba = tmp_path / "js_vis.rgba"
    js_zip = tmp_path / "js_bundle.zip"
    js_meta = _run_node(
        """
        import fs from "node:fs";
        import { webcrypto } from "node:crypto";
        import { buildTileFrame, renderTilePixels, randomCodeIdBytes, formatCodeId, buildZip } from "./app/static/js/core/index.js";
        if (!globalThis.crypto) globalThis.crypto = webcrypto;
        const idB = randomCodeIdBytes();
        const payload = new TextEncoder().encode("JS pixels -> Python OpenCV!");
        const m = buildTileFrame({ codeIdBytes: idB, tileIndex: 0, totalTiles: 1, chunk: payload, profile: "standard" });
        const px = renderTilePixels(m, "standard", 0);
        fs.writeFileSync(process.env.RGBA, Buffer.from(px.rgba.buffer));
        fs.writeFileSync(process.env.ZIP, buildZip([{ name: "hello.txt", data: payload }]));
        console.log(JSON.stringify({ id: formatCodeId(idB), w: px.width, h: px.height }));
        """,
        {"RGBA": str(js_out_rgba), "ZIP": str(js_zip)},
    )
    jm = json.loads(js_meta)
    im = Image.frombytes("RGBA", (jm["w"], jm["h"]), js_out_rgba.read_bytes()).convert("RGB")
    png_path = tmp_path / "js_rendered.png"
    im.save(png_path, "PNG")

    tile = scan_image_file(png_path)
    assert tile.code_id == jm["id"]
    assert tile.payload == b"JS pixels -> Python OpenCV!"

    # Verify JS pure-JS ZIP archive opens cleanly in Python zipfile
    with zipfile.ZipFile(js_zip, "r") as zf:
        assert zf.read("hello.txt") == b"JS pixels -> Python OpenCV!"
