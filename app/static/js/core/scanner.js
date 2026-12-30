/**
 * Browser-Side Visual NEXCODE Scanner & Mode B Reassembler
 * Dual engine:
 *  1. Self-hosted OpenCV.js (`./vendor/opencv.js`, zero CDN) when loaded in browser.
 *  2. Built-in Pure-JS finder + 8-DOF perspective homography engine (instant load, works in
 *     Browser & Node.js tests with zero WASM dependency).
 *
 * Exact mirror of nexcode/scanner.py.
 */

import {
  FINDER_SIZE,
  MARGIN_MODULES,
  VISUAL_PROFILES,
  VISUAL_RS_PARITY,
  VISUAL_TILE_HEADER_SIZE,
  VISUAL_TILE_MAGIC,
  VISUAL_TILE_VERSION,
} from "./constants.js";
import { rsFrameDecode, rsFrameExpectedLen } from "./ecc.js";
import { formatCodeId } from "./format.js";
import { bytesEqual, crc32 } from "./hash.js";
import { applyMatrixMask, getVisualCapacity } from "./visual.js";

export class ScanError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "ScanError";
  }
}

export class IncompleteCodeError extends ScanError {
  constructor(msg, codeId = null, totalTiles = 0, received = [], missing = []) {
    super(msg);
    this.name = "IncompleteCodeError";
    this.codeId = codeId;
    this.totalTiles = totalTiles;
    this.received = received;
    this.missing = missing;
  }
}

// -------- Shared Frame Decoding (RS + CRC + NXVT header) --------
function tryDecodeFrame(matrixBytes, profile, rotationDeg) {
  const cap = getVisualCapacity(profile, VISUAL_RS_PARITY);
  if (matrixBytes.length < cap.rawBytes) return null;
  const unmasked = applyMatrixMask(matrixBytes.subarray(0, cap.rawBytes));
  const rsLen = rsFrameExpectedLen(cap.frameCapacity, VISUAL_RS_PARITY);
  let res;
  try {
    res = rsFrameDecode(unmasked.subarray(0, rsLen), cap.frameCapacity, VISUAL_RS_PARITY);
  } catch (_) {
    return null;
  }
  const rawFrame = res.data;
  if (rawFrame.length < VISUAL_TILE_HEADER_SIZE) return null;
  if (!bytesEqual(rawFrame.subarray(0, 4), VISUAL_TILE_MAGIC)) return null;

  const version = rawFrame[4];
  if (version !== VISUAL_TILE_VERSION) {
    throw new ScanError(`Unsupported visual NEXCODE tile version ${version} (supports v${VISUAL_TILE_VERSION}).`);
  }
  const flags = rawFrame[5];
  const dv = new DataView(rawFrame.buffer, rawFrame.byteOffset, VISUAL_TILE_HEADER_SIZE);
  const codeIdBytes = rawFrame.slice(6, 22);
  const tileIndex = dv.getUint32(22, false);
  const totalTiles = dv.getUint32(26, false);
  const dataLen = dv.getUint16(30, false);
  const storedCrc = dv.getUint32(32, false);

  if (dataLen > cap.payloadCapacity || totalTiles === 0 || tileIndex >= totalTiles) return null;
  const payload = rawFrame.slice(VISUAL_TILE_HEADER_SIZE, VISUAL_TILE_HEADER_SIZE + dataLen);
  const hdrNoCrc = rawFrame.subarray(0, VISUAL_TILE_HEADER_SIZE - 4);
  const check = new Uint8Array(hdrNoCrc.length + payload.length);
  check.set(hdrNoCrc, 0);
  check.set(payload, hdrNoCrc.length);
  if (crc32(check) !== storedCrc) return null;

  return {
    code_id: formatCodeId(codeIdBytes),
    version,
    flags,
    tile_index: tileIndex,
    total_tiles: totalTiles,
    payload,
    profile,
    grid_size: cap.gridSize,
    corrected_symbols: res.correctedSymbols,
    rotation_deg: rotationDeg,
  };
}

// -------- Grayscale & Thresholding --------
export function rgbaToGray(rgba, width, height) {
  const gray = new Uint8Array(width * height);
  for (let i = 0, j = 0; i < gray.length; i++, j += 4) {
    // Standard luminance weighting (matches OpenCV COLOR_RGB2GRAY)
    gray[i] = (0.299 * rgba[j] + 0.587 * rgba[j + 1] + 0.114 * rgba[j + 2]) | 0;
  }
  return gray;
}

function otsuThreshold(gray) {
  const hist = new Uint32Array(256);
  for (let i = 0; i < gray.length; i++) hist[gray[i]]++;
  const total = gray.length;
  let sum = 0;
  for (let t = 0; t < 256; t++) sum += t * hist[t];
  let sumB = 0;
  let wB = 0;
  let maxVar = -1;
  let thresh = 127;
  for (let t = 0; t < 256; t++) {
    wB += hist[t];
    if (wB === 0) continue;
    const wF = total - wB;
    if (wF === 0) break;
    sumB += t * hist[t];
    const mB = sumB / wB;
    const mF = (sum - sumB) / wF;
    const v = wB * wF * (mB - mF) * (mB - mF);
    if (v > maxVar) {
      maxVar = v;
      thresh = t;
    }
  }
  return thresh;
}

function binarizeGlobal(gray, thresh) {
  const bin = new Uint8Array(gray.length);
  for (let i = 0; i < gray.length; i++) bin[i] = gray[i] < thresh ? 1 : 0; // 1 = dark
  return bin;
}

function binarizeAdaptive(gray, w, h, radius = 25, cBias = 9) {
  // Fast summed-area table (integral image) adaptive thresholding
  const stride = w + 1;
  const sat = new Float64Array((w + 1) * (h + 1));
  for (let y = 0; y < h; y++) {
    let rowSum = 0;
    const rowOff = y * w;
    const satRow = (y + 1) * stride;
    const prevRow = y * stride;
    for (let x = 0; x < w; x++) {
      rowSum += gray[rowOff + x];
      sat[satRow + x + 1] = sat[prevRow + x + 1] + rowSum;
    }
  }
  const bin = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const y0 = Math.max(0, y - radius);
    const y1 = Math.min(h - 1, y + radius);
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - radius);
      const x1 = Math.min(w - 1, x + radius);
      const area = (x1 - x0 + 1) * (y1 - y0 + 1);
      const sum =
        sat[(y1 + 1) * stride + (x1 + 1)] -
        sat[y0 * stride + (x1 + 1)] -
        sat[(y1 + 1) * stride + x0] +
        sat[y0 * stride + x0];
      bin[y * w + x] = gray[y * w + x] < sum / area - cBias ? 1 : 0;
    }
  }
  return bin;
}

// -------- Pure-JS 7x7 Nested Finder Detector (1:1:3:1:1 + 1:1:1:1:1:1:1) --------
function matchRatio5(c) {
  const total = c[0] + c[1] + c[2] + c[3] + c[4];
  if (total < 14) return false;
  const u = total / 7.0;
  const tol = u * 0.55;
  return (
    Math.abs(c[0] - u) < tol &&
    Math.abs(c[1] - u) < tol &&
    Math.abs(c[2] - 3 * u) < 3 * tol * 0.55 &&
    Math.abs(c[3] - u) < tol &&
    Math.abs(c[4] - u) < tol
  );
}

function matchRatio7(c) {
  const total = c[0] + c[1] + c[2] + c[3] + c[4] + c[5] + c[6];
  if (total < 14) return false;
  const u = total / 7.0;
  const tol = u * 0.58;
  for (let i = 0; i < 7; i++) {
    if (Math.abs(c[i] - u) > tol) return false;
  }
  return true;
}

function checkVerticalFinder(bin, w, h, cx, cy, estModSize) {
  const maxSpan = Math.ceil(estModSize * 5.5);
  const startY = Math.max(0, Math.round(cy - maxSpan));
  const endY = Math.min(h - 1, Math.round(cy + maxSpan));
  const ix = Math.round(cx);
  if (ix < 0 || ix >= w) return null;

  // Build runs intersecting cy
  const runs = [];
  let y = startY;
  while (y <= endY) {
    const val = bin[y * w + ix];
    const rStart = y;
    while (y <= endY && bin[y * w + ix] === val) y++;
    runs.push({ val, start: rStart, end: y - 1, len: y - rStart });
  }
  for (let i = 0; i <= runs.length - 5; i++) {
    if (runs[i].val !== 1) continue;
    // Try 5-run solid core (1:1:3:1:1)
    const c5 = [runs[i].len, runs[i + 1].len, runs[i + 2].len, runs[i + 3].len, runs[i + 4].len];
    if (matchRatio5(c5)) {
      const rCy = (runs[i].start + runs[i + 4].end) / 2.0;
      const span = runs[i + 4].end - runs[i].start + 1;
      if (Math.abs(rCy - cy) <= span * 0.35 && Math.abs(span / 7 - estModSize) <= estModSize * 0.55) {
        return { cy: rCy, modSize: span / 7.0 };
      }
    }
    // Try 7-run hollow TL core (1:1:1:1:1:1:1)
    if (i <= runs.length - 7) {
      const c7 = [
        runs[i].len, runs[i + 1].len, runs[i + 2].len, runs[i + 3].len,
        runs[i + 4].len, runs[i + 5].len, runs[i + 6].len,
      ];
      if (matchRatio7(c7)) {
        const rCy = (runs[i].start + runs[i + 6].end) / 2.0;
        const span = runs[i + 6].end - runs[i].start + 1;
        if (Math.abs(rCy - cy) <= span * 0.35 && Math.abs(span / 7 - estModSize) <= estModSize * 0.55) {
          return { cy: rCy, modSize: span / 7.0 };
        }
      }
    }
  }
  return null;
}

function verifyFinderRing(bin, w, h, cx, cy, modSize) {
  // Verify the 3 nested rings of our 7x7 finder square at cardinal points:
  // radius 3*mod (outer dark ring), radius 2*mod (middle white ring), radius 1*mod (inner dark ring)
  const sample = (dx, dy) => {
    const px = Math.round(cx + dx * modSize);
    const py = Math.round(cy + dy * modSize);
    if (px < 0 || py < 0 || px >= w || py >= h) return -1;
    return bin[py * w + px];
  };
  let darkOk = 0, whiteOk = 0, coreOk = 0;
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]];
  for (const [ux, uy] of dirs) {
    if (sample(ux * 3.0, uy * 3.0) === 1) darkOk++;
    if (sample(ux * 2.0, uy * 2.0) === 0) whiteOk++;
    if (sample(ux * 1.0, uy * 1.0) === 1) coreOk++;
  }
  return darkOk >= 7 && whiteOk >= 7 && coreOk >= 7;
}

function findFinderCandidatesJS(bin, w, h) {
  const rawCands = [];
  const step = Math.max(1, Math.min(3, Math.floor(Math.min(w, h) / 280)));

  for (let y = 0; y < h; y += step) {
    const rowOff = y * w;
    const runs = [];
    let x = 0;
    while (x < w) {
      const val = bin[rowOff + x];
      const x0 = x;
      while (x < w && bin[rowOff + x] === val) x++;
      runs.push({ val, start: x0, end: x - 1, len: x - x0 });
    }
    for (let i = 0; i <= runs.length - 5; i++) {
      if (runs[i].val !== 1) continue;
      let cx = -1, modSize = -1;
      const c5 = [runs[i].len, runs[i + 1].len, runs[i + 2].len, runs[i + 3].len, runs[i + 4].len];
      if (matchRatio5(c5)) {
        cx = (runs[i].start + runs[i + 4].end) / 2.0;
        modSize = (runs[i + 4].end - runs[i].start + 1) / 7.0;
      } else if (i <= runs.length - 7) {
        const c7 = [
          runs[i].len, runs[i + 1].len, runs[i + 2].len, runs[i + 3].len,
          runs[i + 4].len, runs[i + 5].len, runs[i + 6].len,
        ];
        if (matchRatio7(c7)) {
          cx = (runs[i].start + runs[i + 6].end) / 2.0;
          modSize = (runs[i + 6].end - runs[i].start + 1) / 7.0;
        }
      }
      if (cx < 0) continue;

      const vCheck = checkVerticalFinder(bin, w, h, cx, y, modSize);
      if (!vCheck) continue;

      const avgMod = (modSize + vCheck.modSize) / 2.0;
      if (!verifyFinderRing(bin, w, h, cx, vCheck.cy, avgMod)) continue;
      rawCands.push({ x: cx, y: vCheck.cy, mod: avgMod, count: 1 });
    }
  }

  // Cluster overlapping hits into unique centroids
  const clusters = [];
  for (const c of rawCands) {
    let merged = false;
    for (const cl of clusters) {
      const dist = Math.hypot(c.x - cl.x, c.y - cl.y);
      if (dist < Math.max(c.mod, cl.mod) * 3.5) {
        const n = cl.count + 1;
        cl.x = (cl.x * cl.count + c.x) / n;
        cl.y = (cl.y * cl.count + c.y) / n;
        cl.mod = (cl.mod * cl.count + c.mod) / n;
        cl.count = n;
        merged = true;
        break;
      }
    }
    if (!merged) clusters.push({ ...c });
  }

  // Keep strong multi-scanline confirmed finders
  return clusters.filter((cl) => cl.count >= 2).sort((a, b) => b.count - a.count);
}

// -------- Quad Ordering & 8-DOF Perspective Homography --------
function orderQuad(pts) {
  let tl = pts[0], br = pts[0], tr = pts[0], bl = pts[0];
  let minSum = Infinity, maxSum = -Infinity, minDiff = Infinity, maxDiff = -Infinity;
  for (const p of pts) {
    const s = p.x + p.y;
    const d = p.y - p.x;
    if (s < minSum) { minSum = s; tl = p; }
    if (s > maxSum) { maxSum = s; br = p; }
    if (d < minDiff) { minDiff = d; tr = p; }
    if (d > maxDiff) { maxDiff = d; bl = p; }
  }
  return [tl, tr, br, bl];
}

function quadArea(q) {
  let s = 0;
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4];
    s += a.x * b.y - b.x * a.y;
  }
  return Math.abs(s) * 0.5;
}

function isConvexQuad(q) {
  let sign = 0;
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4], c = q[(i + 2) % 4];
    const cross = (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x);
    if (cross === 0) return false;
    const s = cross > 0 ? 1 : -1;
    if (sign === 0) sign = s;
    else if (sign !== s) return false;
  }
  return true;
}

function selectBestQuad(cands) {
  if (cands.length < 4) return null;
  const top = cands.slice(0, 20);
  let bestScore = -1;
  let bestQuad = null;
  const n = top.length;
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      for (let k = j + 1; k < n; k++) {
        for (let l = k + 1; l < n; l++) {
          const grp = [top[i], top[j], top[k], top[l]];
          const mods = grp.map((g) => g.mod);
          if (Math.min(...mods) < Math.max(...mods) * 0.72) continue;
          const ordered = orderQuad(grp);
          if (!isConvexQuad(ordered)) continue;
          const area = quadArea(ordered);
          if (area < 2000) continue;
          const dists = [0, 1, 2, 3].map((m) =>
            Math.hypot(ordered[(m + 1) % 4].x - ordered[m].x, ordered[(m + 1) % 4].y - ordered[m].y)
          );
          if (Math.max(...dists) > Math.min(...dists) * 1.48) continue;
          if (area > bestScore) {
            bestScore = area;
            bestQuad = ordered;
          }
        }
      }
    }
  }
  return bestQuad;
}

function solveLinear8(A, b) {
  const n = 8;
  const M = A.map((row, i) => row.concat([b[i]]));
  for (let col = 0; col < n; col++) {
    let pivot = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(M[r][col]) > Math.abs(M[pivot][col])) pivot = r;
    }
    if (Math.abs(M[pivot][col]) < 1e-12) return null;
    [M[col], M[pivot]] = [M[pivot], M[col]];
    const div = M[col][col];
    for (let j = col; j <= n; j++) M[col][j] /= div;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const factor = M[r][col];
      for (let j = col; j <= n; j++) M[r][j] -= factor * M[col][j];
    }
  }
  return M.map((row) => row[n]);
}

function computeHomography(srcPts, dstPts) {
  const A = [];
  const b = [];
  for (let i = 0; i < 4; i++) {
    const sx = srcPts[i].x, sy = srcPts[i].y;
    const dx = dstPts[i].x, dy = dstPts[i].y;
    A.push([sx, sy, 1, 0, 0, 0, -dx * sx, -dx * sy]);
    b.push(dx);
    A.push([0, 0, 0, sx, sy, 1, -dy * sx, -dy * sy]);
    b.push(dy);
  }
  const h = solveLinear8(A, b);
  return h ? [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1] : null;
}

function warpGrayBilinear(gray, srcW, srcH, H_dstToSrc, dstSize) {
  const out = new Uint8Array(dstSize * dstSize);
  for (let y = 0; y < dstSize; y++) {
    for (let x = 0; x < dstSize; x++) {
      const denom = H_dstToSrc[6] * x + H_dstToSrc[7] * y + H_dstToSrc[8];
      const sx = (H_dstToSrc[0] * x + H_dstToSrc[1] * y + H_dstToSrc[2]) / denom;
      const sy = (H_dstToSrc[3] * x + H_dstToSrc[4] * y + H_dstToSrc[5]) / denom;
      if (sx < 0 || sy < 0 || sx >= srcW - 1 || sy >= srcH - 1) {
        out[y * dstSize + x] = 255;
        continue;
      }
      const x0 = sx | 0, y0 = sy | 0;
      const fx = sx - x0, fy = sy - y0;
      const v00 = gray[y0 * srcW + x0];
      const v10 = gray[y0 * srcW + x0 + 1];
      const v01 = gray[(y0 + 1) * srcW + x0];
      const v11 = gray[(y0 + 1) * srcW + x0 + 1];
      const top = v00 + (v10 - v00) * fx;
      const bot = v01 + (v11 - v01) * fx;
      out[y * dstSize + x] = (top + (bot - top) * fy) | 0;
    }
  }
  return out;
}

function rot90CCW(gray, size, k) {
  if (k === 0) return gray;
  const out = new Uint8Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let nx, ny;
      if (k === 1) { nx = y; ny = size - 1 - x; }
      else if (k === 2) { nx = size - 1 - x; ny = size - 1 - y; }
      else { nx = size - 1 - y; ny = x; }
      out[ny * size + nx] = gray[y * size + x];
    }
  }
  return out;
}

function orientationHint(warped, totalModules, samplePx) {
  const size = totalModules * samplePx;
  const half = FINDER_SIZE / 2.0;
  const centers = [
    [half, half],
    [totalModules - half, half],
    [totalModules - half, totalModules - half],
    [half, totalModules - half],
  ];
  const r = Math.max(1, Math.floor(samplePx / 3));
  const scores = centers.map(([cx, cy], idx) => {
    const px = Math.floor(cx * samplePx);
    const py = Math.floor(cy * samplePx);
    let sum = 0, cnt = 0;
    for (let dy = -r; dy <= r; dy++) {
      for (let dx = -r; dx <= r; dx++) {
        const x = px + dx, y = py + dy;
        if (x >= 0 && y >= 0 && x < size && y < size) {
          sum += warped[y * size + x];
          cnt++;
        }
      }
    }
    return { idx, mean: cnt ? sum / cnt : 0 };
  });
  scores.sort((a, b) => b.mean - a.mean);
  return scores.map((s) => s.idx * 90);
}

function sampleMatrixBits(warped, gridSize, samplePx) {
  const size = (gridSize + 2 * MARGIN_MODULES) * samplePx;
  const dStart = MARGIN_MODULES * samplePx;
  const dEnd = (MARGIN_MODULES + gridSize) * samplePx;
  // Compute Otsu threshold specifically inside the data region
  const roi = new Uint8Array((dEnd - dStart) * (dEnd - dStart));
  let ri = 0;
  for (let y = dStart; y < dEnd; y++) {
    for (let x = dStart; x < dEnd; x++) roi[ri++] = warped[y * size + x];
  }
  const thresh = otsuThreshold(roi);

  const out = new Uint8Array(Math.ceil((gridSize * gridSize) / 8));
  const margin = Math.max(1, Math.floor(samplePx / 4));
  let bitIdx = 0;
  const patchVals = [];

  for (let r = 0; r < gridSize; r++) {
    let y0 = (MARGIN_MODULES + r) * samplePx + margin;
    let y1 = (MARGIN_MODULES + r + 1) * samplePx - margin;
    if (y1 <= y0) { y0 = (MARGIN_MODULES + r) * samplePx + (samplePx >> 1); y1 = y0 + 1; }
    for (let c = 0; c < gridSize; c++) {
      let x0 = (MARGIN_MODULES + c) * samplePx + margin;
      let x1 = (MARGIN_MODULES + c + 1) * samplePx - margin;
      if (x1 <= x0) { x0 = (MARGIN_MODULES + c) * samplePx + (samplePx >> 1); x1 = x0 + 1; }
      patchVals.length = 0;
      for (let y = y0; y < y1; y++) {
        for (let x = x0; x < x1; x++) patchVals.push(warped[y * size + x]);
      }
      patchVals.sort((a, b) => a - b);
      const med = patchVals[patchVals.length >> 1];
      if (med < thresh) out[bitIdx >> 3] |= 1 << (7 - (bitIdx & 7));
      bitIdx++;
    }
  }
  return out;
}

function decodeFromQuad(gray, width, height, quad, profileHint = null) {
  const profiles = profileHint && profileHint in VISUAL_PROFILES
    ? [profileHint, ...Object.keys(VISUAL_PROFILES).filter((p) => p !== profileHint)]
    : ["standard", "dense", "compact", "ultra"];

  const samplePx = 4;
  let lastVersionErr = null;

  for (const profile of profiles) {
    const gridSize = VISUAL_PROFILES[profile][0];
    const totalModules = gridSize + 2 * MARGIN_MODULES;
    const canonicalPx = totalModules * samplePx;
    const cOff = (FINDER_SIZE / 2.0) * samplePx;
    const dstQuad = [
      { x: cOff, y: cOff },
      { x: canonicalPx - cOff, y: cOff },
      { x: canonicalPx - cOff, y: canonicalPx - cOff },
      { x: cOff, y: canonicalPx - cOff },
    ];
    // Inverse homography maps canonical destination pixel -> source pixel
    const H_inv = computeHomography(dstQuad, quad);
    if (!H_inv) continue;
    const warped = warpGrayBilinear(gray, width, height, H_inv, canonicalPx);
    const rotations = orientationHint(warped, totalModules, samplePx);

    for (const rotDeg of rotations) {
      const k = (rotDeg / 90) % 4;
      const rotated = rot90CCW(warped, canonicalPx, k);
      const matrixBytes = sampleMatrixBits(rotated, gridSize, samplePx);
      try {
        const tile = tryDecodeFrame(matrixBytes, profile, rotDeg);
        if (tile) return tile;
      } catch (err) {
        lastVersionErr = err;
      }
    }
  }

  if (lastVersionErr) throw lastVersionErr;
  return null;
}

/**
 * Scan using OpenCV.js (`cv` global from self-hosted `./vendor/opencv.js`) when available.
 */
function findQuadWithOpenCV(cv, gray, width, height) {
  const srcMat = cv.matFromArray(height, width, cv.CV_8UC1, gray);
  const otsu = new cv.Mat();
  const adapt = new cv.Mat();
  try {
    cv.threshold(srcMat, otsu, 0, 255, cv.THRESH_BINARY_INV + cv.THRESH_OTSU);
    cv.adaptiveThreshold(srcMat, adapt, 255, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY_INV, 51, 9);

    for (const variant of [otsu, adapt]) {
      const contours = new cv.MatVector();
      const hierarchy = new cv.Mat();
      try {
        cv.findContours(variant, contours, hierarchy, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE);
        const hData = hierarchy.data32S;
        const cands = [];
        for (let i = 0; i < contours.size(); i++) {
          const cnt = contours.get(i);
          const area = cv.contourArea(cnt);
          if (area < 120) { cnt.delete(); continue; }
          const rect = cv.boundingRect(cnt);
          const aspect = rect.width / rect.height;
          if (rect.width < 10 || rect.height < 10 || aspect < 0.72 || aspect > 1.38 || area / (rect.width * rect.height) < 0.7) {
            cnt.delete();
            continue;
          }
          let child = hData[i * 4 + 2];
          let matched = false;
          while (child !== -1 && !matched) {
            const cCnt = contours.get(child);
            const cArea = cv.contourArea(cCnt);
            cCnt.delete();
            if (cArea >= 0.25 * area && cArea <= 0.75 * area) {
              let grand = hData[child * 4 + 2];
              while (grand !== -1) {
                const gCnt = contours.get(grand);
                const gArea = cv.contourArea(gCnt);
                gCnt.delete();
                if (gArea >= 0.08 * area && gArea <= 0.45 * area) {
                  matched = true;
                  break;
                }
                grand = hData[grand * 4];
              }
            }
            child = hData[child * 4];
          }
          if (matched) {
            const m = cv.moments(cnt);
            if (m.m00 > 0) {
              const cx = m.m10 / m.m00;
              const cy = m.m01 / m.m00;
              const dup = cands.find((e) => Math.hypot(cx - e.x, cy - e.y) < Math.max(rect.width, rect.height) * 0.45);
              if (!dup) cands.push({ x: cx, y: cy, mod: Math.sqrt(area) / 7.0, area });
              else if (area > dup.area) { dup.x = cx; dup.y = cy; dup.mod = Math.sqrt(area) / 7.0; dup.area = area; }
            }
          }
          cnt.delete();
        }
        const quad = selectBestQuad(cands);
        if (quad) return quad;
      } finally {
        contours.delete();
        hierarchy.delete();
      }
    }
    return null;
  } finally {
    srcMat.delete();
    otsu.delete();
    adapt.delete();
  }
}

/**
 * Scan a single visual NEXCODE tile from raw RGBA image pixels.
 * Automatically prefers self-hosted OpenCV.js when loaded, with built-in Pure-JS fallback.
 */
export function scanImageRgba(rgba, width, height, { profileHint = null, cv = null } = {}) {
  if (!rgba || width < 32 || height < 32) {
    throw new ScanError("Empty or unreadable image dimensions.");
  }
  const gray = rgbaToGray(rgba, width, height);
  let quad = null;
  let engine = "pure_js";

  const cvInst = cv || (typeof globalThis !== "undefined" && globalThis.cv && globalThis.cv.Mat ? globalThis.cv : null);
  if (cvInst) {
    try {
      quad = findQuadWithOpenCV(cvInst, gray, width, height);
      if (quad) engine = "opencv_js";
    } catch (_) {
      quad = null;
    }
  }

  if (!quad) {
    const otsu = otsuThreshold(gray);
    quad = selectBestQuad(findFinderCandidatesJS(binarizeGlobal(gray, otsu), width, height));
    if (!quad) {
      quad = selectBestQuad(findFinderCandidatesJS(binarizeAdaptive(gray, width, height), width, height));
    }
    engine = "pure_js";
  }

  if (!quad) {
    throw new ScanError(
      "Could not locate the 4 NEXCODE finder squares. Ensure the full code and white quiet border are clearly visible."
    );
  }

  const tile = decodeFromQuad(gray, width, height, quad, profileHint);
  if (!tile) {
    throw new ScanError(
      "NEXCODE frame detected, but payload could not be decoded (severe damage, glare, blur, or unsupported density)."
    );
  }
  return { ...tile, scanner_engine: engine };
}

/**
 * Reassemble decoded Mode B visual tiles (in any order) into complete `.nxc` bytes.
 */
export function reassembleTiles(tiles) {
  const list = Array.from(tiles);
  if (!list.length) throw new ScanError("No visual NEXCODE tiles supplied.");

  const codeIds = [...new Set(list.map((t) => t.code_id))];
  if (codeIds.length > 1) {
    throw new ScanError(
      `Mixed NEXCODE segments detected (${codeIds.join(", ")}). All tiles must belong to the same logical Code ID.`
    );
  }
  const codeId = codeIds[0];
  const totals = [...new Set(list.map((t) => t.total_tiles))];
  if (totals.length > 1) throw new ScanError("Inconsistent total_tiles count across scanned segments.");
  const expectedTotal = totals[0];

  const byIndex = new Map();
  for (const t of list) {
    if (byIndex.has(t.tile_index)) {
      if (!bytesEqual(byIndex.get(t.tile_index).payload, t.payload)) {
        throw new ScanError(`Conflicting duplicate data for segment ${t.tile_index + 1}.`);
      }
      continue;
    }
    byIndex.set(t.tile_index, t);
  }

  const missing = [];
  const received = [];
  for (let i = 0; i < expectedTotal; i++) {
    if (byIndex.has(i)) received.push(i + 1);
    else missing.push(i + 1);
  }
  if (missing.length > 0) {
    const preview = missing.slice(0, 10).join(", ") + (missing.length > 10 ? ` (+${missing.length - 10} more)` : "");
    throw new IncompleteCodeError(
      `Incomplete segmented NEXCODE (${codeId}): received ${received.length} of ${expectedTotal} segments. Missing segment(s): ${preview}.`,
      codeId,
      expectedTotal,
      received,
      missing
    );
  }

  let totalBytes = 0;
  let corrected = 0;
  for (let i = 0; i < expectedTotal; i++) {
    const t = byIndex.get(i);
    totalBytes += t.payload.length;
    corrected += t.corrected_symbols || 0;
  }
  const combined = new Uint8Array(totalBytes);
  let off = 0;
  for (let i = 0; i < expectedTotal; i++) {
    const p = byIndex.get(i).payload;
    combined.set(p, off);
    off += p.length;
  }
  return { codeId, containerBytes: combined, correctedSymbols: corrected };
}
