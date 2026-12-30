/**
 * NEXCODE v0.2 — 100% Client-Side WebRTC Camera Scanner
 * Captures frames on-device and decodes directly using core/scanner.js (OpenCV.js / Pure-JS).
 * ZERO frames are ever uploaded to any server.
 */

import { scanImageRgba } from "./core/scanner.js";

let stream = null;
let capturedTiles = new Map(); // tile_index -> DecodedTile
let activeCodeId = null;
let expectedTotal = 0;

export function resetQueue() {
  capturedTiles = new Map();
  activeCodeId = null;
  expectedTotal = 0;
}

export async function start(videoEl) {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    throw new Error(
      "Camera API unavailable in this browser context. Use HTTPS or localhost, or upload saved NEXCODE image(s)."
    );
  }
  stop(videoEl);
  stream = await navigator.mediaDevices.getUserMedia({
    video: {
      facingMode: { ideal: "environment" },
      width: { ideal: 1280 },
      height: { ideal: 960 },
    },
    audio: false,
  });
  videoEl.srcObject = stream;
  await videoEl.play();
}

export function stop(videoEl) {
  if (stream) {
    stream.getTracks().forEach((t) => t.stop());
    stream = null;
  }
  if (videoEl) videoEl.srcObject = null;
}

export function captureAndDecode(videoEl, canvasEl) {
  const vw = videoEl.videoWidth;
  const vh = videoEl.videoHeight;
  if (!vw || !vh) throw new Error("Camera video stream not ready yet.");

  canvasEl.width = vw;
  canvasEl.height = vh;
  const ctx = canvasEl.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(videoEl, 0, 0, vw, vh);
  const imgData = ctx.getImageData(0, 0, vw, vh);

  const tile = scanImageRgba(imgData.data, vw, vh);
  if (activeCodeId && activeCodeId !== tile.code_id) {
    throw new Error(
      `Captured segment belongs to ${tile.code_id}, different from active code ${activeCodeId}. Restart camera to switch.`
    );
  }
  activeCodeId = tile.code_id;
  expectedTotal = tile.total_tiles;
  capturedTiles.set(tile.tile_index, tile);

  return {
    tile,
    codeId: activeCodeId,
    received: Array.from(capturedTiles.keys()).sort((a, b) => a - b),
    total: expectedTotal,
    complete: capturedTiles.size === expectedTotal,
  };
}

export function getQueuedTiles() {
  return Array.from(capturedTiles.values()).sort((a, b) => a.tile_index - b.tile_index);
}

export function isRunning() {
  return Boolean(stream);
}
