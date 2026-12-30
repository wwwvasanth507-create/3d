/**
 * NEXCODE v0.2 — Pure-JS Browser Core Automated Test Suite (Node.js 22 native, zero npm deps)
 */

import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import {
  buildZip,
  bytesToHex,
  createByteSource,
  createMemorySink,
  decodeStream,
  encodeStream,
  EncodingCancelledError,
  IncompleteCodeError,
  reassembleTiles,
  renderTilePixels,
  rsDecodeBlock,
  rsEncodeBlock,
  rsFrameDecode,
  rsFrameEncode,
  sanitizeFilename,
  scanImageRgba,
  scrypt,
  Sha256,
  sha256Hex,
  buildTileFrame,
  parseCodeId,
  randomCodeIdBytes,
  formatCodeId,
  canPreviewInline,
  crc32,
} from "../../app/static/js/core/index.js";

if (!globalThis.crypto) globalThis.crypto = webcrypto;

let passed = 0;
async function test(name, fn) {
  await fn();
  console.log(`PASS: ${name}`);
  passed++;
}

function rotateRgba90CW(rgba, w, h) {
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const si = (y * w + x) * 4;
      const nx = h - 1 - y;
      const ny = x;
      const di = (ny * h + nx) * 4;
      out[di] = rgba[si];
      out[di + 1] = rgba[si + 1];
      out[di + 2] = rgba[si + 2];
      out[di + 3] = rgba[si + 3];
    }
  }
  return { rgba: out, width: h, height: w };
}

function warpPerspectiveRgba(rgba, w, h) {
  // Real camera-style inverse bilinear perspective warp (no forward-scatter pinholes)
  const out = new Uint8ClampedArray(w * h * 4);
  out.fill(255);
  const srcQuad = [{ x: 0, y: 0 }, { x: w, y: 0 }, { x: w, y: h }, { x: 0, y: h }];
  const dstQuad = [
    { x: w * 0.04, y: h * 0.05 },
    { x: w * 0.95, y: h * 0.03 },
    { x: w * 0.97, y: h * 0.96 },
    { x: w * 0.02, y: h * 0.93 },
  ];
  // Solve dstQuad -> srcQuad homography via Gaussian elimination
  const A = [];
  const b = [];
  for (let i = 0; i < 4; i++) {
    const sx = dstQuad[i].x, sy = dstQuad[i].y;
    const dx = srcQuad[i].x, dy = srcQuad[i].y;
    A.push([sx, sy, 1, 0, 0, 0, -dx * sx, -dx * sy]); b.push(dx);
    A.push([0, 0, 0, sx, sy, 1, -dy * sx, -dy * sy]); b.push(dy);
  }
  const M = A.map((row, i) => row.concat([b[i]]));
  for (let col = 0; col < 8; col++) {
    let piv = col;
    for (let r = col + 1; r < 8; r++) if (Math.abs(M[r][col]) > Math.abs(M[piv][col])) piv = r;
    [M[col], M[piv]] = [M[piv], M[col]];
    const d = M[col][col];
    for (let j = col; j <= 8; j++) M[col][j] /= d;
    for (let r = 0; r < 8; r++) if (r !== col) {
      const f = M[r][col];
      for (let j = col; j <= 8; j++) M[r][j] -= f * M[col][j];
    }
  }
  const H = M.map((r) => r[8]).concat([1]);

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const denom = H[6] * x + H[7] * y + H[8];
      const sx = (H[0] * x + H[1] * y + H[2]) / denom;
      const sy = (H[3] * x + H[4] * y + H[5]) / denom;
      if (sx < 0 || sy < 0 || sx >= w - 1 || sy >= h - 1) continue;
      const x0 = sx | 0, y0 = sy | 0;
      const fx = sx - x0, fy = sy - y0;
      const di = (y * w + x) * 4;
      for (let c = 0; c < 3; c++) {
        const v00 = rgba[(y0 * w + x0) * 4 + c];
        const v10 = rgba[(y0 * w + x0 + 1) * 4 + c];
        const v01 = rgba[((y0 + 1) * w + x0) * 4 + c];
        const v11 = rgba[((y0 + 1) * w + x0 + 1) * 4 + c];
        const top = v00 + (v10 - v00) * fx;
        const bot = v01 + (v11 - v01) * fx;
        out[di + c] = (top + (bot - top) * fy) | 0;
      }
      out[di + 3] = 255;
    }
  }
  return out;
}

await test("Streaming SHA-256 matches FIPS vector across chunk boundaries", () => {
  assert.equal(
    sha256Hex(new Uint8Array(0)),
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
  );
  const full = new TextEncoder().encode("abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmno");
  const h = new Sha256();
  for (let i = 0; i < full.length; i += 7) h.update(full.subarray(i, i + 7));
  assert.equal(h.hex(), sha256Hex(full));
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
});

await test("Pure-JS scrypt matches RFC 7914 test vector", () => {
  // RFC 7914 Section 12 vector: scrypt("password", "NaCl", 1024, 8, 16, 64)
  const dk = scrypt("password", new TextEncoder().encode("NaCl"), 1024, 8, 16, 64);
  assert.equal(
    bytesToHex(dk),
    "fdbabe1c9d3472007856e7190d01e9fe7c6ad7cbc8237830e77376634b373162" +
      "2eaf30d92e22a3886ff109279d9830dac727afb94a83ee6d8360cbdfa2cc0640"
  );
});

await test("Reed-Solomon single block and interleaved burst recovery", () => {
  const data = new TextEncoder().encode("NEXCODE Pure-JS GF(2^8) Reed-Solomon Test!");
  const cw = new Uint8Array(data.length + 16);
  cw.set(data, 0);
  cw.set(rsEncodeBlock(data, 16), data.length);
  for (const idx of [0, 3, 9, 17, 24, 33, cw.length - 5, cw.length - 1]) cw[idx] ^= 0xa5;
  const res = rsDecodeBlock(cw, 16);
  assert.deepEqual(res.data, data);
  assert.equal(res.correctedSymbols, 8);

  const big = new Uint8Array(1000);
  globalThis.crypto.getRandomValues(big);
  const enc = rsFrameEncode(big, 24);
  for (let i = 80; i < 115; i++) enc[i] ^= 0x5a;
  const dec = rsFrameDecode(enc, big.length, 24);
  assert.deepEqual(dec.data, big);
});

await test("Full NXC v2 encode/decode round-trip (text, empty, encrypted+ECC, wrong password)", async () => {
  const text = new TextEncoder().encode("Client-side NEXCODE v0.2 line!\n".repeat(400));
  const sink = createMemorySink();
  const enc = await encodeStream({
    source: createByteSource(text),
    sink,
    filename: "notes.txt",
    compress: true,
    password: "MyStrongPassword!2026",
    enableEcc: true,
    eccParityBytes: 16,
  });
  assert.equal(enc.format_version, 2);
  assert.equal(enc.encrypted, true);
  assert.equal(enc.ecc_enabled, true);
  assert.equal(enc.is_smaller_than_original, true);

  const nxcBytes = sink.toUint8Array();

  // Wrong password must fail cleanly
  await assert.rejects(
    decodeStream({ source: createByteSource(nxcBytes), sink: createMemorySink(), password: "wrong" }),
    /Authentication failed|password/i
  );

  // Flip 2 bytes inside the RS-protected chunk payload (before EOF footer + parity + CRC)
  const damaged = nxcBytes.slice();
  const payloadPos = damaged.length - 64 - 16 - 4 - 12;
  damaged[payloadPos] ^= 0x33;
  damaged[payloadPos + 2] ^= 0x77;

  const outSink = createMemorySink();
  const dec = await decodeStream({
    source: createByteSource(damaged),
    sink: outSink,
    password: "MyStrongPassword!2026",
  });
  assert.equal(dec.verified, true);
  assert.ok(dec.corrected_symbols >= 2);
  assert.deepEqual(outSink.toUint8Array(), text);

  // Empty file
  const eSink = createMemorySink();
  const eEnc = await encodeStream({ source: createByteSource(new Uint8Array(0)), sink: eSink, filename: "empty.bin" });
  assert.equal(eEnc.chunk_count, 0);
  const eOut = createMemorySink();
  const eDec = await decodeStream({ source: createByteSource(eSink.toUint8Array()), sink: eOut });
  assert.equal(eDec.verified, true);
  assert.equal(eOut.toUint8Array().length, 0);
});

await test("Streaming 4 MiB round-trip & cooperative cancellation", async () => {
  const big = new Uint8Array(4 * 1024 * 1024);
  for (let i = 0; i < big.length; i += 4096) big[i] = (i >> 12) & 0xff;
  const sink = createMemorySink();
  const enc = await encodeStream({
    source: createByteSource(big),
    sink,
    filename: "large4mb.bin",
    chunkSize: 64 * 1024,
    compress: true,
  });
  const out = createMemorySink();
  const dec = await decodeStream({ source: createByteSource(sink.toUint8Array()), sink: out });
  assert.equal(dec.original_sha256, enc.original_sha256);
  assert.equal(out.toUint8Array().length, big.length);

  // Cancellation
  const ac = new AbortController();
  let calls = 0;
  await assert.rejects(
    encodeStream({
      source: createByteSource(big),
      sink: createMemorySink(),
      filename: "cancel.bin",
      chunkSize: 64 * 1024,
      signal: ac.signal,
      onProgress: () => { if (++calls >= 2) ac.abort(); },
    }),
    EncodingCancelledError
  );
});

await test("Visual Mode A (all profiles), 90/180/270 rotation, perspective warp & Mode B missing tile", async () => {
  const idBytes = randomCodeIdBytes();
  const codeId = formatCodeId(idBytes);
  const payload = new TextEncoder().encode("Pure-JS visual NEXCODE roundtrip!");

  for (const profile of ["compact", "standard", "dense", "ultra"]) {
    const matrix = buildTileFrame({ codeIdBytes: idBytes, tileIndex: 0, totalTiles: 1, chunk: payload, profile });
    const img = renderTilePixels(matrix, profile, 0);
    const tile = scanImageRgba(img.rgba, img.width, img.height);
    assert.equal(tile.code_id, codeId);
    assert.deepEqual(tile.payload, payload);
  }

  // Rotations (90°, 180°, 270°)
  const matrix = buildTileFrame({ codeIdBytes: idBytes, tileIndex: 0, totalTiles: 1, chunk: payload, profile: "standard" });
  let cur = renderTilePixels(matrix, "standard", 0);
  for (let r = 1; r <= 3; r++) {
    cur = rotateRgba90CW(cur.rgba, cur.width, cur.height);
    const tile = scanImageRgba(cur.rgba, cur.width, cur.height);
    assert.equal(tile.code_id, codeId);
    assert.deepEqual(tile.payload, payload);
  }

  // Perspective skew
  const orig = renderTilePixels(matrix, "standard", 0);
  const skewed = warpPerspectiveRgba(orig.rgba, orig.width, orig.height);
  const pTile = scanImageRgba(skewed, orig.width, orig.height);
  assert.deepEqual(pTile.payload, payload);

  // Mode B out-of-order & missing segment
  const big = new Uint8Array(2500);
  globalThis.crypto.getRandomValues(big);
  const tiles = [];
  const cap = 996;
  const total = Math.ceil(big.length / cap);
  for (let i = 0; i < total; i++) {
    const chunk = big.subarray(i * cap, Math.min(big.length, (i + 1) * cap));
    const m = buildTileFrame({ codeIdBytes: idBytes, tileIndex: i, totalTiles: total, chunk, profile: "standard" });
    const im = renderTilePixels(m, "standard", 0);
    tiles.push(scanImageRgba(im.rgba, im.width, im.height));
  }
  const reasm = reassembleTiles(tiles.slice().reverse());
  assert.deepEqual(reasm.containerBytes, big);
  assert.throws(() => reassembleTiles(tiles.slice(1)), IncompleteCodeError);
});

await test("Security guards & minimal ZIP builder", () => {
  assert.equal(sanitizeFilename("../../etc/passwd"), "passwd");
  assert.equal(sanitizeFilename("CON.txt"), "file_CON.txt");
  assert.equal(canPreviewInline("text/html", "x.html"), false);
  assert.equal(canPreviewInline("image/svg+xml", "x.svg"), false);
  assert.equal(canPreviewInline("text/plain", "ok.txt"), true);

  const z = buildZip([{ name: "a.txt", data: new TextEncoder().encode("hello") }]);
  assert.equal(z[0], 0x50);
  assert.equal(z[1], 0x4b);
});

console.log(`\nALL ${passed} PURE-JS NEXCODE TESTS PASSED.`);
