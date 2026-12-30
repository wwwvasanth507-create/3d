/**
 * NXVT v1 Visual NEXCODE Frame Encoder & Pixel/Canvas Renderer
 * Exact mirror of nexcode/visual.py for 100% Python ↔ Browser cross-compatibility.
 */

import {
  DEFAULT_VISUAL_PROFILE,
  FINDER_SIZE,
  MARGIN_MODULES,
  MAX_VISUAL_TILES_DEFAULT,
  MODULE_DARK_RGB,
  MODULE_LIGHT_RGB,
  QUIET_ZONE_MODULES,
  TILE_FLAG_FINAL,
  TILE_FLAG_SEGMENTED,
  TILE_FLAG_SINGLE,
  VISUAL_PROFILES,
  VISUAL_RS_PARITY,
  VISUAL_TILE_HEADER_SIZE,
  VISUAL_TILE_MAGIC,
  VISUAL_TILE_VERSION,
} from "./constants.js";
import { rsFrameEncode, rsFrameExpectedLen } from "./ecc.js";
import { parseCodeId } from "./format.js";
import { concatBytes, crc32, sha256 } from "./hash.js";

export function getVisualCapacity(profile = DEFAULT_VISUAL_PROFILE, eccParity = VISUAL_RS_PARITY) {
  if (!(profile in VISUAL_PROFILES)) throw new Error(`Unknown visual profile: ${profile}`);
  const [gridSize, modulePx] = VISUAL_PROFILES[profile];
  const rawBytes = Math.floor((gridSize * gridSize) / 8);

  let lo = VISUAL_TILE_HEADER_SIZE + 1;
  let hi = rawBytes;
  let best = 0;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (rsFrameExpectedLen(mid, eccParity) <= rawBytes) {
      best = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return {
    profile,
    gridSize,
    modulePx,
    rawBytes,
    eccParity,
    frameCapacity: best,
    payloadCapacity: Math.max(0, best - VISUAL_TILE_HEADER_SIZE),
  };
}

export function estimateVisualTiles(nxcSize, profile = DEFAULT_VISUAL_PROFILE) {
  const cap = getVisualCapacity(profile);
  const tiles = Math.max(1, Math.ceil(nxcSize / cap.payloadCapacity));
  return {
    profile: cap.profile,
    grid_size: cap.gridSize,
    payload_bytes_per_tile: cap.payloadCapacity,
    estimated_tiles: tiles,
    single_visual_possible: tiles === 1,
    within_request_tile_limit: tiles <= MAX_VISUAL_TILES_DEFAULT,
    max_visual_tiles_per_export: MAX_VISUAL_TILES_DEFAULT,
  };
}

const MASK_PREFIX = new TextEncoder().encode("NXVT-MASK-V1");

export function applyMatrixMask(data) {
  const mask = new Uint8Array(data.length);
  const seed = new Uint8Array(MASK_PREFIX.length + 4);
  seed.set(MASK_PREFIX, 0);
  const dv = new DataView(seed.buffer);
  let pos = 0;
  let counter = 0;
  while (pos < data.length) {
    dv.setUint32(MASK_PREFIX.length, counter++, false);
    const block = sha256(seed);
    const take = Math.min(32, data.length - pos);
    mask.set(block.subarray(0, take), pos);
    pos += take;
  }
  const out = new Uint8Array(data.length);
  for (let i = 0; i < data.length; i++) out[i] = data[i] ^ mask[i];
  return out;
}

export function buildTileFrame({
  codeIdBytes,
  tileIndex,
  totalTiles,
  chunk,
  profile = DEFAULT_VISUAL_PROFILE,
  eccParity = VISUAL_RS_PARITY,
}) {
  const cap = getVisualCapacity(profile, eccParity);
  if (chunk.length > cap.payloadCapacity) {
    throw new Error(`Tile payload (${chunk.length} B) exceeds capacity (${cap.payloadCapacity} B) for ${profile}.`);
  }
  let flags = totalTiles === 1 ? TILE_FLAG_SINGLE : TILE_FLAG_SEGMENTED;
  if (tileIndex === totalTiles - 1) flags |= TILE_FLAG_FINAL;

  const hdrNoCrc = new Uint8Array(VISUAL_TILE_HEADER_SIZE - 4); // 32 bytes
  const hv = new DataView(hdrNoCrc.buffer);
  hdrNoCrc.set(VISUAL_TILE_MAGIC, 0);
  hdrNoCrc[4] = VISUAL_TILE_VERSION;
  hdrNoCrc[5] = flags;
  hdrNoCrc.set(codeIdBytes, 6);
  hv.setUint32(22, tileIndex, false);
  hv.setUint32(26, totalTiles, false);
  hv.setUint16(30, chunk.length, false);

  const frameCrc = crc32(concatBytes([hdrNoCrc, chunk]));
  const padded = new Uint8Array(cap.frameCapacity);
  padded.set(hdrNoCrc, 0);
  new DataView(padded.buffer).setUint32(32, frameCrc, false);
  padded.set(chunk, VISUAL_TILE_HEADER_SIZE);

  const rsEncoded = rsFrameEncode(padded, eccParity);
  const full = new Uint8Array(cap.rawBytes);
  full.set(rsEncoded.subarray(0, Math.min(rsEncoded.length, cap.rawBytes)), 0);
  return applyMatrixMask(full);
}

function fillRectRgba(rgba, imgW, x0, y0, w, h, rgb) {
  const [r, g, b] = rgb;
  for (let y = y0; y < y0 + h; y++) {
    let rowOff = (y * imgW + x0) * 4;
    for (let x = 0; x < w; x++) {
      rgba[rowOff] = r;
      rgba[rowOff + 1] = g;
      rgba[rowOff + 2] = b;
      rgba[rowOff + 3] = 255;
      rowOff += 4;
    }
  }
}

function drawFinderRgba(rgba, imgW, ox, oy, mpx, isTopLeft) {
  fillRectRgba(rgba, imgW, ox, oy, 7 * mpx, 7 * mpx, MODULE_DARK_RGB);
  fillRectRgba(rgba, imgW, ox + mpx, oy + mpx, 5 * mpx, 5 * mpx, MODULE_LIGHT_RGB);
  fillRectRgba(rgba, imgW, ox + 2 * mpx, oy + 2 * mpx, 3 * mpx, 3 * mpx, MODULE_DARK_RGB);
  if (isTopLeft) {
    fillRectRgba(rgba, imgW, ox + 3 * mpx, oy + 3 * mpx, mpx, mpx, MODULE_LIGHT_RGB);
  }
}

/**
 * Pure-JS pixel renderer returning { width, height, rgba } (works in Browser, Worker & Node.js!).
 */
export function renderTilePixels(matrixBytes, profile = DEFAULT_VISUAL_PROFILE, captionHeight = 0) {
  const [gridSize, mpx] = VISUAL_PROFILES[profile];
  const totalModules = gridSize + 2 * MARGIN_MODULES;
  const canvasModules = totalModules + 2 * QUIET_ZONE_MODULES;
  const codePx = canvasModules * mpx;
  const totalH = codePx + captionHeight;

  const rgba = new Uint8ClampedArray(codePx * totalH * 4);
  rgba.fill(255); // Pure white background

  const origin = QUIET_ZONE_MODULES * mpx;
  drawFinderRgba(rgba, codePx, origin, origin, mpx, true);
  drawFinderRgba(rgba, codePx, origin + (totalModules - FINDER_SIZE) * mpx, origin, mpx, false);
  drawFinderRgba(rgba, codePx, origin, origin + (totalModules - FINDER_SIZE) * mpx, mpx, false);
  drawFinderRgba(
    rgba,
    codePx,
    origin + (totalModules - FINDER_SIZE) * mpx,
    origin + (totalModules - FINDER_SIZE) * mpx,
    mpx,
    false
  );

  // Isolated timing bars in top & bottom margins between finders
  const barStart = MARGIN_MODULES + 1;
  const barEnd = MARGIN_MODULES + gridSize - 1;
  for (let i = barStart; i < barEnd; i++) {
    if (i % 2 === 0) {
      const x = origin + i * mpx;
      fillRectRgba(rgba, codePx, x, origin + 3 * mpx, mpx, mpx, MODULE_DARK_RGB);
      fillRectRgba(rgba, codePx, x, origin + (totalModules - 4) * mpx, mpx, mpx, MODULE_DARK_RGB);
    }
  }

  // Data modules
  const dataOx = origin + MARGIN_MODULES * mpx;
  const dataOy = origin + MARGIN_MODULES * mpx;
  let bitIdx = 0;
  const totalBits = matrixBytes.length * 8;
  for (let r = 0; r < gridSize; r++) {
    const y0 = dataOy + r * mpx;
    for (let c = 0; c < gridSize; c++) {
      if (bitIdx < totalBits) {
        const byteVal = matrixBytes[bitIdx >> 3];
        const bit = (byteVal >> (7 - (bitIdx & 7))) & 1;
        if (bit) {
          fillRectRgba(rgba, codePx, dataOx + c * mpx, y0, mpx, mpx, MODULE_DARK_RGB);
        }
      }
      bitIdx++;
    }
  }

  return { width: codePx, height: totalH, codePx, rgba };
}

/**
 * Render one visual NEXCODE tile to a PNG Blob in browser (uses OffscreenCanvas or HTMLCanvasElement).
 */
export async function renderTileToPngBlob({
  matrixBytes,
  profile = DEFAULT_VISUAL_PROFILE,
  codeId = "",
  filename = "",
  tileIndex = 0,
  totalTiles = 1,
  originalSize = null,
  sha256Hex = "",
  includeCaption = true,
}) {
  const [gridSize, mpx] = VISUAL_PROFILES[profile];
  const codePx = (gridSize + 2 * MARGIN_MODULES + 2 * QUIET_ZONE_MODULES) * mpx;
  const captionH = includeCaption ? Math.max(68, Math.floor(codePx * 0.095)) : 0;
  const { width, height, rgba } = renderTilePixels(matrixBytes, profile, captionH);

  let canvas;
  if (typeof OffscreenCanvas !== "undefined") {
    canvas = new OffscreenCanvas(width, height);
  } else {
    canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
  }
  const ctx = canvas.getContext("2d");
  const imgData = new ImageData(rgba, width, height);
  ctx.putImageData(imgData, 0, 0);

  if (includeCaption && captionH > 0) {
    const padX = QUIET_ZONE_MODULES * mpx;
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(padX, codePx);
    ctx.lineTo(width - padX, codePx);
    ctx.stroke();

    const modeLabel = totalTiles === 1 ? "MODE A · SINGLE" : `MODE B · SEGMENT ${tileIndex + 1}/${totalTiles}`;
    ctx.fillStyle = "#0b1220";
    ctx.font = `bold ${Math.max(13, Math.floor(captionH * 0.24))}px ui-monospace, Menlo, Consolas, monospace`;
    ctx.fillText(`NEXCODE v0.2  |  ${modeLabel}`, padX, codePx + Math.floor(captionH * 0.42));

    ctx.fillStyle = "#5a6678";
    ctx.font = `${Math.max(11, Math.floor(captionH * 0.19))}px ui-monospace, Menlo, Consolas, monospace`;
    const shortName = filename && filename.length > 36 ? filename.slice(0, 35) + "…" : filename;
    const leftSub = originalSize !== null ? `${shortName} (${originalSize.toLocaleString()} B)` : shortName;
    ctx.fillText(leftSub, padX, codePx + Math.floor(captionH * 0.76));

    const parts = [];
    if (codeId) parts.push(codeId.length > 23 ? codeId.slice(0, 22) + "…" : codeId);
    if (sha256Hex) parts.push(`SHA256:${sha256Hex.slice(0, 12)}`);
    const rightText = parts.join("  ·  ");
    if (rightText) {
      const tw = ctx.measureText(rightText).width;
      ctx.fillText(rightText, width - padX - tw, codePx + Math.floor(captionH * 0.76));
    }
  }

  if (typeof canvas.convertToBlob === "function") {
    return canvas.convertToBlob({ type: "image/png" });
  }
  return new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
}

/**
 * Generate Mode A single PNG or Mode B tile array + contact sheet directly inside browser.
 */
export async function generateVisualsForNxc({
  nxcBytes,
  codeId,
  filename,
  originalSize,
  sha256Hex,
  profile = DEFAULT_VISUAL_PROFILE,
  maxTiles = MAX_VISUAL_TILES_DEFAULT,
  includeCaption = true,
  onProgress = null,
}) {
  const cap = getVisualCapacity(profile);
  const totalTiles = Math.max(1, Math.ceil(nxcBytes.length / cap.payloadCapacity));
  const mode = totalTiles === 1 ? "SINGLE" : "SEGMENTED";

  if (totalTiles > maxTiles) {
    return {
      code_id: codeId,
      mode,
      profile,
      grid_size: cap.gridSize,
      total_tiles: totalTiles,
      payload_bytes_per_tile: cap.payloadCapacity,
      tiles_generated: false,
      tiles: [],
      contactSheetBlob: null,
      note:
        `This container (${nxcBytes.length.toLocaleString()} bytes) requires ${totalTiles.toLocaleString()} visual tiles ` +
        `at ${cap.payloadCapacity.toLocaleString()} B/tile (${cap.gridSize}×${cap.gridSize}), exceeding the cap (${maxTiles} tiles). ` +
        `The complete self-contained .nxc container is ready for offline export and recovery.`,
    };
  }

  const idBytes = parseCodeId(codeId);
  const tiles = [];
  for (let idx = 0; idx < totalTiles; idx++) {
    const start = idx * cap.payloadCapacity;
    const chunk = nxcBytes.subarray(start, Math.min(nxcBytes.length, start + cap.payloadCapacity));
    const matrixBytes = buildTileFrame({
      codeIdBytes: idBytes,
      tileIndex: idx,
      totalTiles,
      chunk,
      profile,
      eccParity: cap.eccParity,
    });
    const blob = await renderTileToPngBlob({
      matrixBytes,
      profile,
      codeId,
      filename,
      tileIndex: idx,
      totalTiles,
      originalSize,
      sha256Hex,
      includeCaption,
    });
    const name = totalTiles === 1
      ? "nexcode.png"
      : `tile_${String(idx + 1).padStart(4, "0")}_of_${String(totalTiles).padStart(4, "0")}.png`;
    tiles.push({ tileIndex: idx, totalTiles, name, payloadLen: chunk.length, blob });
    if (onProgress) onProgress(idx + 1, totalTiles, "rendering visual tiles");
  }

  let contactSheetBlob = null;
  if (totalTiles > 1 && typeof createImageBitmap === "function") {
    const shown = tiles.slice(0, 16);
    const cols = Math.min(4, Math.max(1, Math.ceil(Math.sqrt(shown.length))));
    const rows = Math.ceil(shown.length / cols);
    const thumbW = 320;
    const pad = 20;
    const firstBmp = await createImageBitmap(shown[0].blob);
    const thumbH = Math.round(thumbW * (firstBmp.height / firstBmp.width));
    const sheetW = cols * thumbW + (cols + 1) * pad;
    const sheetH = rows * thumbH + (rows + 1) * pad;

    const canvas = typeof OffscreenCanvas !== "undefined"
      ? new OffscreenCanvas(sheetW, sheetH)
      : Object.assign(document.createElement("canvas"), { width: sheetW, height: sheetH });
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#f4f6fa";
    ctx.fillRect(0, 0, sheetW, sheetH);

    for (let i = 0; i < shown.length; i++) {
      const r = Math.floor(i / cols);
      const c = i % cols;
      const bmp = i === 0 ? firstBmp : await createImageBitmap(shown[i].blob);
      ctx.drawImage(bmp, pad + c * (thumbW + pad), pad + r * (thumbH + pad), thumbW, thumbH);
      bmp.close();
    }
    contactSheetBlob = typeof canvas.convertToBlob === "function"
      ? await canvas.convertToBlob({ type: "image/png" })
      : await new Promise((res) => canvas.toBlob(res, "image/png"));
  }

  return {
    code_id: codeId,
    mode,
    profile,
    grid_size: cap.gridSize,
    total_tiles: totalTiles,
    payload_bytes_per_tile: cap.payloadCapacity,
    tiles_generated: true,
    tiles,
    contactSheetBlob,
    note: null,
  };
}
