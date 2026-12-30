/**
 * NEXCODE v0.2 — 100% Client-Side Application Controller
 * ZERO backend API calls, ZERO file uploads, ZERO third-party CDNs.
 *
 * Uses:
 *   - Dedicated ES-module Web Worker (`./js/worker.js`) with Blob.slice() streaming, OPFS & cancellation
 *   - Local browser IndexedDB (`./js/library.js`) for "My Codes"
 *   - Local visual generator (`./js/core/visual.js`) + pure-JS ZIP bundler (`./js/core/zip.js`)
 *   - Dual-engine visual scanner (`./js/core/scanner.js`: Pure-JS instant + optional self-hosted OpenCV.js)
 *   - File System Access API (`showSaveFilePicker`) when supported, Blob download fallback otherwise
 */

import {
  buildZip,
  estimateVisualTiles,
  generateVisualsForNxc,
  getVisualCapacity,
  isZlibSupported,
  reassembleTiles,
  scanImageRgba,
} from "./core/index.js";
import * as camera from "./camera.js";
import { deleteCode, getCode, libraryStats, listCodes, putCode } from "./library.js";

const MAX_BROWSER_WARN_BYTES = 100 * 1024 * 1024;
const PREFS_KEY = "nexcode_v2_prefs";
const DEFAULT_PREFS = {
  default_visual_profile: "standard",
  max_visual_tiles: 256,
  include_caption: true,
  dark_mode: false,
};

function loadPrefs() {
  try {
    return { ...DEFAULT_PREFS, ...JSON.parse(localStorage.getItem(PREFS_KEY) || "{}") };
  } catch (_) {
    return { ...DEFAULT_PREFS };
  }
}

function savePrefs(p) {
  localStorage.setItem(PREFS_KEY, JSON.stringify(p));
}

const state = {
  prefs: loadPrefs(),
  selectedEncodeFile: null,
  lastEncoded: null,
  activeObjectUrls: [],
  scanImages: [],
  scanNxcFile: null,
  codesCache: [],
  currentRecovered: null,
  previewVisible: false,
  activeWorker: null,
  opencvLoading: false,
  opencvLoaded: false,
};

const $ = (id) => document.getElementById(id);

function fmtBytes(n) {
  if (n === 0) return "0 B";
  if (!Number.isFinite(n)) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(units.length - 1, Math.floor(Math.log(Math.abs(n)) / Math.log(1024)));
  const val = n / Math.pow(1024, i);
  return `${val < 10 && i > 0 ? val.toFixed(2) : val.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toast(msg) {
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  $("toast-container").appendChild(el);
  setTimeout(() => el.remove(), 3600);
}

function revokeTempUrls() {
  state.activeObjectUrls.forEach((u) => URL.revokeObjectURL(u));
  state.activeObjectUrls = [];
}

function trackBlobUrl(blob) {
  const url = URL.createObjectURL(blob);
  state.activeObjectUrls.push(url);
  return url;
}

function showProgress(prefix, pct, label) {
  $(`${prefix}-progress-wrap`).classList.remove("hidden");
  $(`${prefix}-progress-fill`).style.width = `${Math.max(0, Math.min(100, pct))}%`;
  $(`${prefix}-progress-pct`).textContent = `${Math.round(pct)}%`;
  if (label) $(`${prefix}-progress-label`).textContent = label;
}

function hideProgress(prefix) {
  $(`${prefix}-progress-wrap`).classList.add("hidden");
  $(`${prefix}-progress-fill`).style.width = "0%";
}

function applyTheme(dark) {
  document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  const chk = $("set-dark-mode");
  if (chk) chk.checked = Boolean(dark);
  state.prefs.dark_mode = Boolean(dark);
  savePrefs(state.prefs);
}

// -------- Dedicated ES-Module Web Worker Runner --------
function runWorkerTask(payload, onProgress) {
  return new Promise((resolve, reject) => {
    const worker = new Worker("./js/worker.js", { type: "module" });
    state.activeWorker = worker;

    const finish = (cb) => {
      if (state.activeWorker === worker) state.activeWorker = null;
      worker.terminate();
      cb();
    };

    worker.onmessage = (ev) => {
      const m = ev.data;
      if (m.type === "progress") {
        if (onProgress) onProgress(m.percent, m.stage || "working");
      } else if (m.type === "result") {
        finish(() => resolve(m.data));
      } else if (m.type === "cancelled") {
        finish(() => reject(new Error(m.message || "Operation cancelled.")));
      } else if (m.type === "error") {
        finish(() => reject(new Error(m.message || "Worker error")));
      }
    };
    worker.onerror = (err) => {
      finish(() => reject(new Error(err.message || "Failed to execute Web Worker.")));
    };
    worker.postMessage(payload);
  });
}

function cancelActiveWorker() {
  if (state.activeWorker) {
    state.activeWorker.postMessage({ cmd: "cancel" });
  }
}

// -------- Navigation --------
function navigate(page) {
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
  document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === `page-${page}`));
  if (page !== "scan" && camera.isRunning()) stopCameraUI();
  if (page === "home") refreshHomeStats();
  if (page === "codes") refreshCodes();
  if (page === "settings") loadSettingsUI();
}

document.querySelectorAll(".nav-btn").forEach((btn) => btn.addEventListener("click", () => navigate(btn.dataset.page)));
document.querySelectorAll("[data-goto]").forEach((btn) => btn.addEventListener("click", () => navigate(btn.dataset.goto)));

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `pane-${target}`));
    $("scan-error").classList.add("hidden");
    $("scan-incomplete-slots").innerHTML = "";
  });
});

function wireDropzone(dropEl, inputEl, onFiles) {
  dropEl.addEventListener("click", () => inputEl.click());
  dropEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      inputEl.click();
    }
  });
  ["dragenter", "dragover"].forEach((ev) =>
    dropEl.addEventListener(ev, (e) => {
      e.preventDefault();
      dropEl.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((ev) =>
    dropEl.addEventListener(ev, (e) => {
      e.preventDefault();
      dropEl.classList.remove("dragover");
    })
  );
  dropEl.addEventListener("drop", (e) => {
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
      onFiles(Array.from(e.dataTransfer.files));
    }
  });
  inputEl.addEventListener("change", () => {
    if (inputEl.files && inputEl.files.length) onFiles(Array.from(inputEl.files));
  });
}

// -------- 1. Home Stats (100% Local) --------
async function refreshHomeStats() {
  try {
    const local = await libraryStats();
    $("stat-total-codes").textContent = String(local.total_codes);
    $("stat-orig-bytes").textContent = fmtBytes(local.total_original_bytes);
    $("stat-cont-bytes").textContent = fmtBytes(local.total_container_bytes);
  } catch (_) {}

  const useNotes = {
    compact: "Low-light camera scanning & small notes",
    standard: "Default balanced camera/screen profile",
    dense: "Higher payload for crisp screens/prints",
    ultra: "Max monochrome capacity per tile",
  };
  $("home-profile-table").innerHTML = ["compact", "standard", "dense", "ultra"]
    .map((name) => {
      const p = getVisualCapacity(name);
      return `
      <tr>
        <td><strong>${name}</strong></td>
        <td class="mono">${p.gridSize}×${p.gridSize}</td>
        <td class="mono">${p.payloadCapacity.toLocaleString()} B</td>
        <td class="mono">${p.eccParity} B / blk</td>
        <td style="color:var(--ink-secondary);">${useNotes[name]}</td>
      </tr>`;
    })
    .join("");
}

// -------- 2. Create NEXCODE (100% Client-Side) --------
function updateEncodeEstimate() {
  const f = state.selectedEncodeFile;
  if (!f) return;
  const profile = $("opt-profile").value;
  const est = estimateVisualTiles(f.size + 280, profile);
  $("encode-est-mode").innerHTML = est.single_visual_possible
    ? `<span class="badge badge-ok">Mode A · Single</span>`
    : `<span class="badge badge-accent">Mode B · Segmented</span>`;
  $("encode-est-tiles").textContent = est.within_request_tile_limit
    ? `${est.estimated_tiles.toLocaleString()} tile(s)`
    : `${est.estimated_tiles.toLocaleString()} tiles (exceeds cap; .nxc lossless)`;
}

function setEncodeFile(files) {
  const f = files[0];
  if (!f) return;
  state.selectedEncodeFile = f;
  $("encode-file-name").textContent = f.name;
  $("encode-file-size").textContent = `${fmtBytes(f.size)} (${f.size.toLocaleString()} B)`;
  $("encode-file-type").textContent = f.type || "application/octet-stream (content inspected)";
  $("encode-file-info").classList.remove("hidden");
  $("encode-error").classList.add("hidden");
  $("btn-start-encode").disabled = false;

  const warn = $("encode-ram-warning");
  if (f.size > MAX_BROWSER_WARN_BYTES) {
    warn.innerHTML = `<strong>Large file (${fmtBytes(f.size)}):</strong> The Web Worker uses <span class="mono">Blob.slice()</span> streaming and OPFS temp storage where supported, though browser/device storage limits still apply. For multi-GB / 100 GB archives, use the offline CLI: <span class="mono">python3 -m nexcode.cli encode "${escapeHtml(f.name)}" out.nxc</span>.`;
    warn.classList.remove("hidden");
  } else {
    warn.classList.add("hidden");
  }
  updateEncodeEstimate();
}

wireDropzone($("encode-dropzone"), $("encode-file-input"), setEncodeFile);
$("opt-profile").addEventListener("change", updateEncodeEstimate);
$("encode-clear-file").addEventListener("click", () => {
  state.selectedEncodeFile = null;
  $("encode-file-input").value = "";
  $("encode-file-info").classList.add("hidden");
  $("btn-start-encode").disabled = true;
});
$("btn-cancel-encode").addEventListener("click", cancelActiveWorker);

$("btn-start-encode").addEventListener("click", async () => {
  const f = state.selectedEncodeFile;
  if (!f) return;
  $("encode-error").classList.add("hidden");
  $("encode-result-panel").classList.add("hidden");
  $("btn-start-encode").disabled = true;
  $("btn-cancel-encode").classList.remove("hidden");
  revokeTempUrls();

  const strategy = $("opt-comp-strategy").value;
  const profile = $("opt-profile").value;
  const chunkSize = Number($("opt-chunk-size").value);
  const pw = $("opt-password").value;
  const enableEcc = $("opt-ecc").checked;
  const genVisual = $("opt-gen-visual").checked;
  const saveLocal = $("opt-save-lib").checked;

  try {
    showProgress("encode", 2, "Starting local Web Worker…");
    const res = await runWorkerTask(
      {
        cmd: "encode",
        file: f,
        filename: f.name,
        declaredMime: f.type || "application/octet-stream",
        compress: strategy !== "none",
        compressionStrategy: strategy,
        password: pw || null,
        enableEcc,
        chunkSize,
        visualProfile: profile,
      },
      (pct, stage) => showProgress("encode", Math.min(85, pct), stage === "encoding" ? "Encoding chunks on-device…" : stage)
    );

    const nxcBlob = res.nxc_blob || new Blob([res.nxc_buffer], { type: "application/octet-stream" });
    let pngBlob = null;
    let sheetBlob = null;
    let zipBlob = null;
    let tilePreviewUrls = [];
    let visualMode = res.mode;
    let totalTiles = 0;
    let visualNote = null;

    if (genVisual && nxcBlob.size <= 4 * 1024 * 1024) {
      showProgress("encode", 88, "Rendering visual NEXCODE PNG(s) locally…");
      const nxcBytes = new Uint8Array(await nxcBlob.arrayBuffer());
      const vis = await generateVisualsForNxc({
        nxcBytes,
        codeId: res.code_id,
        filename: res.filename,
        originalSize: res.original_size,
        sha256Hex: res.original_sha256,
        profile,
        maxTiles: state.prefs.max_visual_tiles,
        includeCaption: state.prefs.include_caption,
      });
      visualMode = vis.mode;
      totalTiles = vis.total_tiles;
      visualNote = vis.note;

      if (vis.tiles_generated) {
        if (vis.total_tiles === 1 && vis.tiles.length) {
          pngBlob = vis.tiles[0].blob;
        } else if (vis.tiles.length > 1) {
          sheetBlob = vis.contactSheetBlob;
          tilePreviewUrls = vis.tiles.slice(0, 16).map((t) => trackBlobUrl(t.blob));
          const zipEntries = [
            {
              name: "manifest.json",
              data: new TextEncoder().encode(
                JSON.stringify(
                  {
                    code_id: res.code_id,
                    mode: vis.mode,
                    profile: vis.profile,
                    grid_size: vis.grid_size,
                    total_tiles: vis.total_tiles,
                    nxc_size: nxcBytes.length,
                    original_filename: res.filename,
                    original_size: res.original_size,
                    original_sha256: res.original_sha256,
                    tiles: vis.tiles.map((t) => t.name),
                  },
                  null,
                  2
                )
              ),
            },
          ];
          for (const t of vis.tiles) {
            zipEntries.push({ name: t.name, data: new Uint8Array(await t.blob.arrayBuffer()) });
          }
          zipBlob = new Blob([buildZip(zipEntries)], { type: "application/zip" });
        }
      }
    } else if (genVisual && nxcBlob.size > 4 * 1024 * 1024) {
      visualNote = `Container (${fmtBytes(nxcBlob.size)}) is too large for practical monochrome visual tiles. The complete self-contained .nxc binary container is ready for offline download.`;
    }

    showProgress("encode", 100, "Complete (zero data uploaded)");
    const entry = {
      ...res,
      mode: visualMode,
      total_tiles: totalTiles,
      visual_note: visualNote,
      nxcBlob,
      pngBlob,
      sheetBlob,
      zipBlob,
      tilePreviewUrls,
      saved: false,
    };
    delete entry.nxc_buffer;
    delete entry.nxc_blob;

    if (saveLocal) {
      await putCode({
        code_id: entry.code_id,
        format_version: entry.format_version,
        filename: entry.filename,
        mime_type: entry.mime_type,
        original_size: entry.original_size,
        compressed_payload_size: entry.compressed_payload_size,
        container_size: entry.container_size,
        compression_percentage: entry.compression_percentage,
        encoding_overhead_bytes: entry.encoding_overhead_bytes,
        is_smaller_than_original: entry.is_smaller_than_original,
        compression_alg: entry.compression_alg,
        original_sha256: entry.original_sha256,
        encrypted: entry.encrypted,
        ecc_enabled: entry.ecc_enabled,
        mode: entry.mode,
        visual_profile: entry.visual_profile,
        created_at: entry.created_at,
        nxcBlob: entry.nxcBlob,
        pngBlob: entry.pngBlob || null,
        zipBlob: entry.zipBlob || null,
      });
      entry.saved = true;
    }

    state.lastEncoded = entry;
    renderEncodeResult(entry);
    toast(`NEXCODE created 100% locally (${entry.code_id})`);
    refreshHomeStats();
  } catch (err) {
    hideProgress("encode");
    $("encode-error").textContent = err.message;
    $("encode-error").classList.remove("hidden");
  } finally {
    $("btn-start-encode").disabled = false;
    $("btn-cancel-encode").classList.add("hidden");
  }
});

function renderEncodeResult(res) {
  $("encode-result-panel").classList.remove("hidden");
  $("res-orig-size").textContent = fmtBytes(res.original_size);
  $("res-comp-payload").textContent = fmtBytes(res.compressed_payload_size);
  $("res-cont-size").textContent = fmtBytes(res.container_size);

  const pct = Number(res.compression_percentage || 0);
  if (res.is_smaller_than_original) {
    $("res-comp-pct").innerHTML = `<span class="badge badge-ok">${pct.toFixed(2)}% smaller</span>`;
  } else if (res.original_size === 0) {
    $("res-comp-pct").textContent = "0.00% (empty file)";
  } else {
    $("res-comp-pct").innerHTML = `<span class="badge badge-warn">${pct.toFixed(2)}% (larger: container overhead)</span>`;
  }

  $("res-overhead").textContent = `${fmtBytes(res.encoding_overhead_bytes)} (${Number(res.encoding_overhead_bytes).toLocaleString()} B)`;
  $("res-comp-alg").textContent = `${res.compression_alg || "none"} (${res.content_category || "binary"})`;
  $("res-time-ms").textContent = `${Number(res.processing_time_ms || 0).toFixed(1)} ms`;
  $("res-code-id").textContent = res.code_id;
  $("res-proc-loc").textContent = `Web Worker (${res.temp_sink === "opfs_cleaned" ? "OPFS cleaned" : "in-memory"}) · 0 B uploaded`;
  $("res-sha256").textContent = res.original_sha256;

  const cands = res.candidates_tested
    ? Object.entries(res.candidates_tested).map(([k, v]) => `${k}: ${fmtBytes(v)}`).join(" · ")
    : "";
  $("res-comp-reason").innerHTML =
    `<strong>Compression Decision:</strong> ${escapeHtml(res.compression_reason || "")}` +
    (cands ? `<div class="mono" style="margin-top:4px; font-size:12px;">Tested on sample → ${escapeHtml(cands)}</div>` : "");

  const badges = [
    `<span class="badge">NXC v${res.format_version || 2}</span>`,
    `<span class="badge badge-ok">100% LOCAL</span>`,
  ];
  if (res.encrypted) badges.push(`<span class="badge badge-warn">AES-256-GCM</span>`);
  if (res.ecc_enabled) badges.push(`<span class="badge">RS ECC</span>`);
  $("encode-result-badges").innerHTML = badges.join("");

  if (res.visual_note) {
    $("res-visual-note").textContent = res.visual_note;
    $("res-visual-note").classList.remove("hidden");
  } else {
    $("res-visual-note").classList.add("hidden");
  }

  const stem = (res.filename || "nexcode").replace(/\.[^.]+$/, "");
  $("btn-export-nxc").href = trackBlobUrl(res.nxcBlob);
  $("btn-export-nxc").download = `${stem}.nxc`;
  $("btn-fs-save-nxc").classList.toggle("hidden", typeof window.showSaveFilePicker !== "function");

  $("btn-save-code").textContent = res.saved ? "Saved in My Codes" : "Save to My Codes";
  $("btn-save-code").disabled = Boolean(res.saved);

  if (res.pngBlob) {
    $("btn-export-png").href = trackBlobUrl(res.pngBlob);
    $("btn-export-png").download = `${stem}_nexcode.png`;
    $("btn-export-png").classList.remove("hidden");
  } else {
    $("btn-export-png").classList.add("hidden");
  }

  if (res.zipBlob) {
    $("btn-export-zip").href = trackBlobUrl(res.zipBlob);
    $("btn-export-zip").download = `${res.code_id}_tiles.zip`;
    $("btn-export-zip").classList.remove("hidden");
  } else {
    $("btn-export-zip").classList.add("hidden");
  }

  const stage = $("res-visual-stage");
  const grid = $("res-tile-grid");
  grid.innerHTML = "";
  if (res.pngBlob) {
    stage.classList.remove("hidden");
    $("res-visual-img").src = trackBlobUrl(res.pngBlob);
    $("res-visual-caption").textContent = `Mode A single visual NEXCODE (${res.visual_profile})`;
    grid.classList.add("hidden");
  } else if (res.sheetBlob) {
    stage.classList.remove("hidden");
    $("res-visual-img").src = trackBlobUrl(res.sheetBlob);
    $("res-visual-caption").textContent = `Mode B contact sheet — ${res.total_tiles} indexed tiles`;
    if (res.tilePreviewUrls && res.tilePreviewUrls.length) {
      grid.classList.remove("hidden");
      res.tilePreviewUrls.forEach((url, idx) => {
        const item = document.createElement("div");
        item.className = "tile-thumb";
        item.innerHTML = `<img src="${url}" alt="Segment ${idx + 1}" /><span>Seg ${idx + 1}/${res.total_tiles}</span>`;
        item.addEventListener("click", () => {
          $("res-visual-img").src = url;
          $("res-visual-caption").textContent = `Segment ${idx + 1} of ${res.total_tiles}`;
        });
        grid.appendChild(item);
      });
    }
  } else {
    stage.classList.add("hidden");
  }
}

$("btn-fs-save-nxc").addEventListener("click", async () => {
  const r = state.lastEncoded;
  if (!r || !r.nxcBlob || typeof window.showSaveFilePicker !== "function") return;
  try {
    const stem = (r.filename || "nexcode").replace(/\.[^.]+$/, "");
    const handle = await window.showSaveFilePicker({
      suggestedName: `${stem}.nxc`,
      types: [{ description: "NEXCODE Container", accept: { "application/octet-stream": [".nxc"] } }],
    });
    const writable = await handle.createWritable();
    await writable.write(r.nxcBlob);
    await writable.close();
    toast("Saved .nxc directly to disk via File System Access API.");
  } catch (err) {
    if (err.name !== "AbortError") toast(`Save failed: ${err.message}`);
  }
});

$("btn-save-code").addEventListener("click", async () => {
  const r = state.lastEncoded;
  if (!r) return;
  try {
    await putCode({
      code_id: r.code_id,
      format_version: r.format_version,
      filename: r.filename,
      mime_type: r.mime_type,
      original_size: r.original_size,
      compressed_payload_size: r.compressed_payload_size,
      container_size: r.container_size,
      compression_percentage: r.compression_percentage,
      encoding_overhead_bytes: r.encoding_overhead_bytes,
      is_smaller_than_original: r.is_smaller_than_original,
      compression_alg: r.compression_alg,
      original_sha256: r.original_sha256,
      encrypted: r.encrypted,
      ecc_enabled: r.ecc_enabled,
      mode: r.mode,
      visual_profile: r.visual_profile,
      created_at: r.created_at,
      nxcBlob: r.nxcBlob,
      pngBlob: r.pngBlob || null,
      zipBlob: r.zipBlob || null,
    });
    r.saved = true;
    $("btn-save-code").textContent = "Saved in My Codes";
    $("btn-save-code").disabled = true;
    toast("Saved locally in IndexedDB.");
    refreshHomeStats();
  } catch (err) {
    toast(`Save failed: ${err.message}`);
  }
});

$("btn-verify-now").addEventListener("click", async () => {
  const r = state.lastEncoded;
  if (!r || !r.nxcBlob) return;
  const pw = $("opt-password").value;
  navigate("scan");
  await decodeNxcLocal(r.nxcBlob, pw);
});

// -------- 3. Scan & Recover (100% Client-Side) --------
async function decodeNxcLocal(blob, password) {
  $("scan-error").classList.add("hidden");
  $("scan-result-panel").classList.add("hidden");
  $("btn-cancel-decode").classList.remove("hidden");
  showProgress("scan", 5, "Decoding & verifying SHA-256 locally…");

  try {
    const res = await runWorkerTask(
      { cmd: "decode", file: blob, password: password || null },
      (pct, stage) => showProgress("scan", pct, stage === "decoding" ? "Verifying chunks & SHA-256…" : stage)
    );
    const outBlob = res.file_blob || new Blob([res.file_buffer], { type: res.info.mime_type });
    showProgress("scan", 100, "Verified locally");
    renderRecovered(res, outBlob);
    toast("Recovered & SHA-256 verified offline!");
  } catch (err) {
    hideProgress("scan");
    $("scan-error").textContent = err.message;
    $("scan-error").classList.remove("hidden");
  } finally {
    $("btn-cancel-decode").classList.add("hidden");
  }
}

$("btn-cancel-decode").addEventListener("click", cancelActiveWorker);

wireDropzone($("scan-nxc-dropzone"), $("scan-nxc-input"), async (files) => {
  const f = files[0];
  if (!f) return;
  state.scanNxcFile = f;
  $("scan-error").classList.add("hidden");
  $("inspect-nxc-box").classList.add("hidden");
  $("btn-decode-nxc").disabled = true;

  try {
    const info = await runWorkerTask({ cmd: "inspect", file: f });
    $("inspect-nxc-kv").innerHTML = `
      <div class="kv-item"><div class="kv-label">Filename</div><div class="kv-val mono">${escapeHtml(info.filename)}</div></div>
      <div class="kv-item"><div class="kv-label">Code ID</div><div class="kv-val mono">${escapeHtml(info.code_id)}</div></div>
      <div class="kv-item"><div class="kv-label">Format / Compression</div><div class="kv-val mono">NXC v${info.format_version} · ${escapeHtml(info.compression_alg)}</div></div>
      <div class="kv-item"><div class="kv-label">Original Size</div><div class="kv-val mono">${fmtBytes(info.original_size)} (${info.original_size.toLocaleString()} B)</div></div>
      <div class="kv-item"><div class="kv-label">Encryption / ECC</div><div class="kv-val">${info.encrypted ? '<span class="badge badge-warn">AES-256-GCM</span>' : 'None'} ${info.ecc_enabled ? '<span class="badge">RS ECC</span>' : ''}</div></div>
      <div class="kv-item"><div class="kv-label">Created</div><div class="kv-val">${escapeHtml(fmtDate(info.created_at))}</div></div>
    `;
    $("inspect-nxc-box").classList.remove("hidden");
    $("btn-decode-nxc").disabled = false;
  } catch (err) {
    $("scan-error").textContent = err.message;
    $("scan-error").classList.remove("hidden");
  }
});

$("btn-clear-scan-nxc").addEventListener("click", () => {
  state.scanNxcFile = null;
  $("scan-nxc-input").value = "";
  $("inspect-nxc-box").classList.add("hidden");
  $("btn-decode-nxc").disabled = true;
  $("scan-error").classList.add("hidden");
});

$("btn-decode-nxc").addEventListener("click", async () => {
  if (!state.scanNxcFile) return;
  await decodeNxcLocal(state.scanNxcFile, $("scan-password").value);
});

// Lazy-load self-hosted OpenCV.js (zero CDN!)
$("btn-load-opencv").addEventListener("click", async () => {
  if (state.opencvLoaded || state.opencvLoading) return;
  state.opencvLoading = true;
  $("btn-load-opencv").disabled = true;
  $("btn-load-opencv").textContent = "Loading OpenCV.js…";
  try {
    await new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = "./vendor/opencv.js";
      s.async = true;
      s.onload = () => {
        const waitReady = () => {
          if (window.cv && window.cv.Mat) resolve();
          else setTimeout(waitReady, 60);
        };
        if (window.cv && window.cv.onRuntimeInitialized !== undefined) {
          window.cv.onRuntimeInitialized = () => resolve();
        }
        waitReady();
      };
      s.onerror = () => reject(new Error("Could not load ./vendor/opencv.js"));
      document.head.appendChild(s);
    });
    state.opencvLoaded = true;
    $("cv-engine-status").textContent = "Scanner engine: Self-hosted OpenCV.js 4.10.0 active (Pure-JS fallback enabled)";
    $("btn-load-opencv").textContent = "OpenCV.js Ready";
    toast("Self-hosted OpenCV.js loaded locally.");
  } catch (err) {
    $("btn-load-opencv").disabled = false;
    $("btn-load-opencv").textContent = "Load Self-Hosted OpenCV.js (9.9 MB)";
    toast(err.message);
  } finally {
    state.opencvLoading = false;
  }
});

async function decodeImageFileToRgba(file) {
  const bmp = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  canvas.width = bmp.width;
  canvas.height = bmp.height;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(bmp, 0, 0);
  const data = ctx.getImageData(0, 0, bmp.width, bmp.height);
  bmp.close();
  return data;
}

wireDropzone($("scan-image-dropzone"), $("scan-image-input"), (files) => {
  state.scanImages = files;
  $("scan-image-list").innerHTML = files
    .map((f) => `<span class="badge" style="margin:3px 4px 0 0;">${escapeHtml(f.name)} (${fmtBytes(f.size)})</span>`)
    .join("");
  $("btn-scan-images").disabled = files.length === 0;
  $("scan-error").classList.add("hidden");
  $("scan-incomplete-slots").innerHTML = "";
});

$("btn-clear-scan-images").addEventListener("click", () => {
  state.scanImages = [];
  $("scan-image-input").value = "";
  $("scan-image-list").innerHTML = "";
  $("btn-scan-images").disabled = true;
  $("scan-error").classList.add("hidden");
  $("scan-incomplete-slots").innerHTML = "";
});

$("btn-scan-images").addEventListener("click", async () => {
  if (!state.scanImages.length) return;
  $("scan-error").classList.add("hidden");
  $("scan-incomplete-slots").innerHTML = "";
  $("scan-result-panel").classList.add("hidden");

  showProgress("scan", 10, "Scanning image(s) locally on-device…");
  const decodedTiles = [];
  const errors = [];

  for (let i = 0; i < state.scanImages.length; i++) {
    const f = state.scanImages[i];
    try {
      const imgData = await decodeImageFileToRgba(f);
      const tile = scanImageRgba(imgData.data, imgData.width, imgData.height);
      decodedTiles.push(tile);
    } catch (err) {
      errors.push(`${f.name}: ${err.message}`);
    }
    showProgress("scan", 10 + Math.round(((i + 1) / state.scanImages.length) * 60), `Scanned ${i + 1}/${state.scanImages.length} image(s)…`);
  }

  if (!decodedTiles.length) {
    hideProgress("scan");
    $("scan-error").textContent = errors[0] || "No NEXCODE detected in uploaded image(s).";
    $("scan-error").classList.remove("hidden");
    return;
  }

  try {
    const { containerBytes, correctedSymbols } = reassembleTiles(decodedTiles);
    const nxcBlob = new Blob([containerBytes], { type: "application/octet-stream" });
    const res = await runWorkerTask({ cmd: "decode", file: nxcBlob, password: $("scan-password").value || null });
    res.corrected_symbols = (res.corrected_symbols || 0) + correctedSymbols;
    const outBlob = res.file_blob || new Blob([res.file_buffer], { type: res.info.mime_type });
    showProgress("scan", 100, `Verified locally (${decodedTiles[0].scanner_engine})`);
    renderRecovered(res, outBlob);
    toast("Visual NEXCODE decoded & SHA-256 verified offline!");
  } catch (err) {
    hideProgress("scan");
    $("scan-error").textContent = err.message;
    $("scan-error").classList.remove("hidden");
    if (err.name === "IncompleteCodeError") {
      renderSegmentSlots($("scan-incomplete-slots"), err.totalTiles, err.received);
    }
  }
});

function renderSegmentSlots(container, total, receivedOneBased) {
  const recSet = new Set(receivedOneBased);
  const cap = Math.min(total, 64);
  const html = [];
  for (let i = 1; i <= cap; i++) {
    const ok = recSet.has(i);
    html.push(`<div class="seg-slot ${ok ? "ok" : "missing"}">${ok ? "✓" : "✕"} #${i}</div>`);
  }
  if (total > cap) html.push(`<div class="seg-slot">+${total - cap} more</div>`);
  container.innerHTML = html.join("");
}

// Camera Scanner (100% local frame decoding)
function stopCameraUI() {
  camera.stop($("camera-video"));
  $("camera-video").classList.add("hidden");
  $("camera-reticle").classList.add("hidden");
  $("camera-placeholder").classList.remove("hidden");
  $("btn-cam-start").classList.remove("hidden");
  $("btn-cam-capture").classList.add("hidden");
  $("btn-cam-stop").classList.add("hidden");
}

$("btn-cam-start").addEventListener("click", async () => {
  $("camera-status").classList.add("hidden");
  camera.resetQueue();
  $("camera-segment-slots").innerHTML = "";
  try {
    await camera.start($("camera-video"));
    $("camera-placeholder").classList.add("hidden");
    $("camera-video").classList.remove("hidden");
    $("camera-reticle").classList.remove("hidden");
    $("btn-cam-start").classList.add("hidden");
    $("btn-cam-capture").classList.remove("hidden");
    $("btn-cam-stop").classList.remove("hidden");
    $("btn-cam-decode-queue").classList.add("hidden");
  } catch (err) {
    $("camera-status").textContent = err.message;
    $("camera-status").className = "alert alert-err";
    $("camera-status").classList.remove("hidden");
  }
});

$("btn-cam-stop").addEventListener("click", stopCameraUI);

$("btn-cam-capture").addEventListener("click", () => {
  $("camera-status").classList.add("hidden");
  try {
    const q = camera.captureAndDecode($("camera-video"), $("camera-canvas"));
    $("camera-status").textContent = `Captured segment ${q.tile.tile_index + 1}/${q.total} (${q.tile.scanner_engine}) — ${q.received.length}/${q.total} collected.`;
    $("camera-status").className = q.complete ? "alert alert-ok" : "alert";
    $("camera-status").classList.remove("hidden");
    renderSegmentSlots($("camera-segment-slots"), q.total, q.received.map((i) => i + 1));
    $("btn-cam-decode-queue").classList.remove("hidden");
  } catch (err) {
    $("camera-status").textContent = err.message;
    $("camera-status").className = "alert alert-warn";
    $("camera-status").classList.remove("hidden");
  }
});

$("btn-cam-decode-queue").addEventListener("click", async () => {
  const tiles = camera.getQueuedTiles();
  if (!tiles.length) return;
  try {
    const { containerBytes, correctedSymbols } = reassembleTiles(tiles);
    const nxcBlob = new Blob([containerBytes], { type: "application/octet-stream" });
    const res = await runWorkerTask({ cmd: "decode", file: nxcBlob, password: $("scan-password").value || null });
    res.corrected_symbols = (res.corrected_symbols || 0) + correctedSymbols;
    const outBlob = res.file_blob || new Blob([res.file_buffer], { type: res.info.mime_type });
    renderRecovered(res, outBlob);
    stopCameraUI();
    toast("Camera NEXCODE verified offline!");
  } catch (err) {
    $("scan-error").textContent = err.message;
    $("scan-error").classList.remove("hidden");
  }
});

function renderRecovered(res, blob) {
  if (state.currentRecovered && state.currentRecovered.objectUrl) {
    URL.revokeObjectURL(state.currentRecovered.objectUrl);
  }
  const info = res.info;
  const objUrl = URL.createObjectURL(blob);
  state.currentRecovered = { ...info, blob, objectUrl: objUrl };
  state.previewVisible = false;

  $("scan-result-panel").classList.remove("hidden");
  $("rec-filename").textContent = info.filename;
  $("rec-code-id").textContent = `${info.code_id} (NXC v${info.format_version})`;
  $("rec-size").textContent = `${fmtBytes(res.bytes_written)} (${res.bytes_written.toLocaleString()} B)`;
  $("rec-mime").textContent = `${info.compression_alg || "none"} · ${info.mime_type}`;
  $("rec-sha256").textContent = res.original_sha256;

  $("btn-rec-download").href = objUrl;
  $("btn-rec-download").download = info.filename;

  if (res.corrected_symbols > 0) {
    $("rec-ecc-badge").textContent = `REPAIRED ${res.corrected_symbols} RS SYMBOL(S)`;
    $("rec-ecc-badge").className = "badge badge-accent";
    $("rec-ecc-badge").classList.remove("hidden");
  } else {
    $("rec-ecc-badge").classList.add("hidden");
  }

  $("rec-preview-box").classList.add("hidden");
  $("rec-preview-box").innerHTML = "";
  if (info.previewable) {
    $("btn-rec-preview").classList.remove("hidden");
    $("btn-rec-preview").textContent = "Show Preview";
    $("rec-preview-note").classList.add("hidden");
  } else {
    $("btn-rec-preview").classList.add("hidden");
    $("rec-preview-note").textContent =
      "Inline preview is disabled for this file format for security. The recovered file is verified and ready to download.";
    $("rec-preview-note").classList.remove("hidden");
  }
}

$("btn-rec-preview").addEventListener("click", async () => {
  const rec = state.currentRecovered;
  if (!rec) return;
  const box = $("rec-preview-box");
  if (state.previewVisible) {
    box.classList.add("hidden");
    $("btn-rec-preview").textContent = "Show Preview";
    state.previewVisible = false;
    return;
  }
  box.innerHTML = "";
  const mime = rec.mime_type;
  if (mime.startsWith("image/")) {
    box.innerHTML = `<img src="${rec.objectUrl}" alt="Recovered image preview" />`;
  } else if (mime === "application/pdf") {
    box.innerHTML = `<iframe src="${rec.objectUrl}" title="Recovered PDF preview"></iframe>`;
  } else if (mime.startsWith("audio/")) {
    box.innerHTML = `<audio controls src="${rec.objectUrl}"></audio>`;
  } else if (mime.startsWith("video/")) {
    box.innerHTML = `<video controls src="${rec.objectUrl}"></video>`;
  } else {
    const text = await rec.blob.slice(0, 128 * 1024).text();
    const pre = document.createElement("pre");
    pre.textContent = text;
    box.appendChild(pre);
  }
  box.classList.remove("hidden");
  $("btn-rec-preview").textContent = "Hide Preview";
  state.previewVisible = true;
});

// -------- 4. My Codes (IndexedDB) --------
async function refreshCodes() {
  try {
    state.codesCache = await listCodes();
    renderCodesTable();
  } catch (err) {
    toast(`Could not load local library: ${err.message}`);
  }
}

function renderCodesTable() {
  const q = ($("codes-search").value || "").trim().toLowerCase();
  const list = state.codesCache.filter((c) => !q || c.filename.toLowerCase().includes(q) || c.code_id.toLowerCase().includes(q));
  const body = $("codes-table-body");
  if (!list.length) {
    body.innerHTML = `<tr><td colspan="6" style="padding:28px; text-align:center; color:var(--ink-muted);">No matching NEXCODEs in this browser yet.</td></tr>`;
    return;
  }
  body.innerHTML = list
    .map((c) => {
      const pct = Number(c.compression_percentage || 0);
      const badge = c.is_smaller_than_original
        ? `<span class="badge badge-ok">${pct.toFixed(1)}%</span>`
        : `<span class="badge badge-warn">+${fmtBytes(Math.max(0, c.container_size - c.original_size))}</span>`;
      return `
      <tr>
        <td><strong>${escapeHtml(c.filename)}</strong>${c.encrypted ? ' <span class="badge badge-warn">ENC</span>' : ""}</td>
        <td class="mono" style="font-size:12px;">${escapeHtml(c.code_id)}</td>
        <td class="mono" style="font-size:12px;">${escapeHtml(c.compression_alg || "none")} · ${fmtBytes(c.original_size)} → ${fmtBytes(c.container_size)}</td>
        <td>${badge}</td>
        <td style="font-size:12.5px; color:var(--ink-secondary);">${escapeHtml(fmtDate(c.created_at))}</td>
        <td>
          <div class="btn-row" style="gap:6px;">
            <button class="btn btn-sm" data-exp-nxc="${escapeHtml(c.code_id)}" type="button">.nxc</button>
            ${c.pngBlob ? `<button class="btn btn-sm" data-exp-png="${escapeHtml(c.code_id)}" type="button">PNG</button>` : ""}
            ${c.zipBlob ? `<button class="btn btn-sm" data-exp-zip="${escapeHtml(c.code_id)}" type="button">ZIP</button>` : ""}
            <button class="btn btn-sm" data-recover="${escapeHtml(c.code_id)}" data-enc="${c.encrypted ? "1" : "0"}" type="button">Recover</button>
            <button class="btn btn-sm btn-danger" data-delete="${escapeHtml(c.code_id)}" type="button">Delete</button>
          </div>
        </td>
      </tr>`;
    })
    .join("");

  const dl = (blob, filename) => {
    const a = document.createElement("a");
    const u = URL.createObjectURL(blob);
    a.href = u;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1000);
  };

  body.querySelectorAll("[data-exp-nxc]").forEach((b) =>
    b.addEventListener("click", async () => {
      const r = await getCode(b.dataset.expNxc);
      if (r && r.nxcBlob) dl(r.nxcBlob, `${r.filename.replace(/\.[^.]+$/, "")}.nxc`);
    })
  );
  body.querySelectorAll("[data-exp-png]").forEach((b) =>
    b.addEventListener("click", async () => {
      const r = await getCode(b.dataset.expPng);
      if (r && r.pngBlob) dl(r.pngBlob, `${r.code_id}.png`);
    })
  );
  body.querySelectorAll("[data-exp-zip]").forEach((b) =>
    b.addEventListener("click", async () => {
      const r = await getCode(b.dataset.expZip);
      if (r && r.zipBlob) dl(r.zipBlob, `${r.code_id}_tiles.zip`);
    })
  );
  body.querySelectorAll("[data-recover]").forEach((b) =>
    b.addEventListener("click", async () => {
      const r = await getCode(b.dataset.recover);
      if (!r || !r.nxcBlob) return;
      let pw = "";
      if (b.dataset.enc === "1") {
        pw = prompt("This NEXCODE is encrypted. Enter password:") || "";
        if (!pw) return;
      }
      navigate("scan");
      await decodeNxcLocal(r.nxcBlob, pw);
    })
  );
  body.querySelectorAll("[data-delete]").forEach((b) =>
    b.addEventListener("click", async () => {
      const id = b.dataset.delete;
      if (!confirm(`Delete ${id} from this browser?`)) return;
      await deleteCode(id);
      toast(`Deleted ${id} from local browser library.`);
      refreshCodes();
      refreshHomeStats();
    })
  );
}

$("codes-search").addEventListener("input", renderCodesTable);
$("btn-refresh-codes").addEventListener("click", refreshCodes);

// -------- 5. Settings & Capability Matrix --------
function loadSettingsUI() {
  $("set-profile").value = state.prefs.default_visual_profile;
  $("set-max-tiles").value = state.prefs.max_visual_tiles;
  $("set-caption").checked = Boolean(state.prefs.include_caption);
  $("set-dark-mode").checked = Boolean(state.prefs.dark_mode);

  const items = [
    ["WebCrypto (AES-256-GCM)", Boolean(window.crypto && window.crypto.subtle)],
    ["CompressionStream (DEFLATE)", isZlibSupported()],
    ["Web Workers (module)", typeof Worker !== "undefined"],
    ["OPFS Temp Storage", Boolean(navigator.storage && navigator.storage.getDirectory)],
    ["File System Access API", typeof window.showSaveFilePicker === "function"],
    ["IndexedDB (My Codes)", Boolean(window.indexedDB)],
    ["Camera API (getUserMedia)", Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)],
    ["Network Uploads", "NONE (0 bytes)"],
  ];
  $("cap-matrix").innerHTML = items
    .map(
      ([label, val]) => `
      <div class="kv-item">
        <div class="kv-label">${escapeHtml(label)}</div>
        <div class="kv-val mono">${
          typeof val === "boolean"
            ? val ? '<span class="badge badge-ok">Supported</span>' : '<span class="badge badge-warn">Fallback</span>'
            : `<span class="badge badge-ok">${escapeHtml(val)}</span>`
        }</div>
      </div>`
    )
    .join("");
}

$("set-dark-mode").addEventListener("change", (e) => applyTheme(e.target.checked));
$("btn-save-settings").addEventListener("click", () => {
  state.prefs.default_visual_profile = $("set-profile").value;
  state.prefs.max_visual_tiles = Math.max(1, Math.min(1024, Number($("set-max-tiles").value) || 256));
  state.prefs.include_caption = $("set-caption").checked;
  savePrefs(state.prefs);
  $("opt-profile").value = state.prefs.default_visual_profile;
  toast("Preferences saved locally.");
});

document.querySelectorAll(".calc-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    const bytes = Number(btn.dataset.bytes);
    const profile = $("set-profile").value || "standard";
    const est = estimateVisualTiles(bytes + 280, profile);
    const out = $("calc-output");
    out.innerHTML = `<strong>${fmtBytes(bytes)}</strong> at <strong>${est.profile} (${est.grid_size}×${est.grid_size})</strong>:
      <span class="mono">${est.payload_bytes_per_tile.toLocaleString()} B/tile</span> →
      <strong>${est.estimated_tiles.toLocaleString()} visual tile(s)</strong>.
      <div style="margin-top:6px; font-size:12.5px;">Computed 100% locally. Multi-GB files (1–100 GB) are impractical as printed monochrome tiles; use <span class="mono">python3 -m nexcode.cli</span> for local streaming containers.</div>`;
    out.classList.remove("hidden");
  });
});

// Init
applyTheme(state.prefs.dark_mode);
$("opt-profile").value = state.prefs.default_visual_profile;
refreshHomeStats();
