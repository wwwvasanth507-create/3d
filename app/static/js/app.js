/* NEXCODE v0.2 — Main SPA Controller
   Supports both:
   - Client-side Web Worker processing (original files NEVER leave the device)
   - Stateless Zero-Storage API (Zstandard, LZMA, AES-256-GCM, RS ECC, OpenCV visual scanning)
   All saved codes live strictly in the user's browser IndexedDB (never on Render). */

(() => {
  const MAX_BROWSER_WARN_BYTES = 100 * 1024 * 1024; // 100 MiB warning threshold
  const MAX_INLINE_API_BYTES = 16 * 1024 * 1024;    // 16 MiB inline JSON threshold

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
    lastEncoded: null,     // includes Blob `nxcBlob`, optional `pngBlob`, `zipBlob`
    activeObjectUrls: [],
    scanImages: [],
    scanNxcFile: null,
    codesCache: [],
    currentRecovered: null, // includes `blob`, `objectUrl`
    previewVisible: false,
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

  function runWorker(payload, onProgress) {
    return new Promise((resolve, reject) => {
      const worker = new Worker("/js/worker.js");
      worker.onmessage = (ev) => {
        if (ev.data.type === "progress") {
          if (onProgress) onProgress(ev.data.percent, ev.data.label);
        } else if (ev.data.type === "result") {
          worker.terminate();
          resolve(ev.data.data);
        } else if (ev.data.type === "error") {
          worker.terminate();
          reject(new Error(ev.data.message));
        }
      };
      worker.onerror = (err) => {
        worker.terminate();
        reject(new Error(err.message || "Web Worker error"));
      };
      const transfer = [];
      if (payload.fileBuffer) transfer.push(payload.fileBuffer);
      if (payload.nxcBuffer) transfer.push(payload.nxcBuffer);
      worker.postMessage(payload, transfer);
    });
  }

  // ---------- Navigation ----------
  function navigate(page) {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
    document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === `page-${page}`));
    if (page !== "scan" && window.NexCamera.isRunning()) stopCameraUI();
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

  // ---------- 1. Home Stats (from Local IndexedDB + API profiles) ----------
  async function refreshHomeStats() {
    try {
      const local = await window.NexLibrary.stats();
      $("stat-total-codes").textContent = String(local.total_codes);
      $("stat-orig-bytes").textContent = fmtBytes(local.total_original_bytes);
      $("stat-cont-bytes").textContent = fmtBytes(local.total_container_bytes);
    } catch (_) {}

    try {
      const s = await window.NexAPI.stats();
      const useNotes = {
        compact: "Low-light camera scanning & small notes",
        standard: "Default balanced camera/screen profile",
        dense: "Higher payload for crisp screens/prints",
        ultra: "Max monochrome capacity per tile",
      };
      $("home-profile-table").innerHTML = (s.profiles || [])
        .map(
          (p) => `
          <tr>
            <td><strong>${escapeHtml(p.name)}</strong></td>
            <td class="mono">${p.grid_size}×${p.grid_size}</td>
            <td class="mono">${p.payload_bytes_per_tile.toLocaleString()} B</td>
            <td class="mono">${p.ecc_parity} B / blk</td>
            <td style="color:var(--ink-secondary);">${escapeHtml(useNotes[p.name] || "")}</td>
          </tr>`
        )
        .join("");
    } catch (_) {}
  }

  // ---------- 2. Create NEXCODE ----------
  async function updateEncodeEstimate() {
    const f = state.selectedEncodeFile;
    if (!f) return;
    const profile = $("opt-profile").value;
    try {
      const est = await window.NexAPI.capacityEstimate(f.size, profile);
      $("encode-est-mode").innerHTML = est.single_visual_possible
        ? `<span class="badge badge-ok">Mode A · Single</span>`
        : `<span class="badge badge-accent">Mode B · Segmented</span>`;
      $("encode-est-tiles").textContent = est.within_request_tile_limit
        ? `${est.estimated_tiles.toLocaleString()} tile(s)`
        : `${est.estimated_tiles.toLocaleString()} tiles (exceeds cap; .nxc lossless)`;
    } catch (_) {
      $("encode-est-tiles").textContent = "—";
    }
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
      warn.innerHTML = `<strong>Large file (${fmtBytes(f.size)}):</strong> Browser memory limits may apply for in-browser encoding. For multi-GB / 100 GB files, use the offline streaming CLI: <span class="mono">python -m nexcode.cli encode "${escapeHtml(f.name)}" out.nxc</span>.`;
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

  $("btn-start-encode").addEventListener("click", async () => {
    const f = state.selectedEncodeFile;
    if (!f) return;
    $("encode-error").classList.add("hidden");
    $("encode-result-panel").classList.add("hidden");
    $("btn-start-encode").disabled = true;
    revokeTempUrls();

    const engine = $("opt-engine").value;
    const strategy = $("opt-comp-strategy").value;
    const profile = $("opt-profile").value;
    const chunkSize = Number($("opt-chunk-size").value);
    const pw = $("opt-password").value;
    const enableEcc = $("opt-ecc").checked;
    const saveLocal = $("opt-save-lib").checked;

    try {
      let result = null;
      let nxcBlob = null;
      let pngBlob = null;
      let sheetBlob = null;
      let zipBlob = null;
      let tilePreviewUrls = [];

      if (engine === "browser") {
        if (pw || enableEcc) {
          throw new Error("AES-256-GCM encryption and RS ECC require the Stateless API engine (or uncheck them for 100% browser-local encoding).");
        }
        if (strategy === "zstd" || strategy === "lzma") {
          toast(`Browser Web Worker supports zlib/none natively; switching to Stateless API for ${strategy} (zero server storage).`);
        } else {
          showProgress("encode", 10, "Reading file locally in browser…");
          const buf = await f.arrayBuffer();
          const workerRes = await runWorker(
            {
              cmd: "encode",
              fileBuffer: buf,
              filename: f.name,
              declaredMime: f.type || "application/octet-stream",
              compress: strategy !== "none",
              chunkSize,
              visualProfile: profile,
            },
            (pct, label) => showProgress("encode", pct, label)
          );
          nxcBlob = new Blob([workerRes.nxc_buffer], { type: "application/octet-stream" });
          delete workerRes.nxc_buffer;
          result = workerRes;
        }
      }

      if (!result) {
        // Stateless zero-storage API
        const fd = new FormData();
        fd.append("file", f);
        fd.append("visual_profile", profile);
        fd.append("compression_strategy", strategy);
        fd.append("compress", strategy === "none" ? "false" : "true");
        fd.append("enable_ecc", enableEcc ? "true" : "false");
        fd.append("chunk_size", String(chunkSize));
        fd.append("max_visual_tiles", String(state.prefs.max_visual_tiles));
        fd.append("include_caption", state.prefs.include_caption ? "true" : "false");
        if (pw) fd.append("password", pw);

        if (f.size > MAX_INLINE_API_BYTES) {
          showProgress("encode", 25, "Streaming to stateless API (zero persistence)…");
          const { blob, stats } = await window.NexAPI.encodeStream(fd);
          nxcBlob = blob;
          result = { ...stats, processing_location: "stateless_api_stream", total_tiles: 0, tiles_generated: false, mode: "SEGMENTED" };
        } else {
          showProgress("encode", 10, "Uploading to stateless API (temp wiped after encode)…");
          const apiRes = await window.NexAPI.encodeFile(fd, (pct) => {
            showProgress("encode", Math.min(92, pct), pct < 100 ? "Sending stream…" : "Compressing & generating visual matrix…");
          });
          nxcBlob = new Blob([window.NexAPI.b64ToBytes(apiRes.nxc_b64)], { type: "application/octet-stream" });
          if (apiRes.visual_png_b64) {
            pngBlob = new Blob([window.NexAPI.b64ToBytes(apiRes.visual_png_b64)], { type: "image/png" });
          }
          if (apiRes.contact_sheet_b64) {
            sheetBlob = new Blob([window.NexAPI.b64ToBytes(apiRes.contact_sheet_b64)], { type: "image/png" });
          }
          if (apiRes.tiles_zip_b64) {
            zipBlob = new Blob([window.NexAPI.b64ToBytes(apiRes.tiles_zip_b64)], { type: "application/zip" });
          }
          if (Array.isArray(apiRes.tiles_preview_b64)) {
            tilePreviewUrls = apiRes.tiles_preview_b64.filter(Boolean).map((b64) => trackBlobUrl(new Blob([window.NexAPI.b64ToBytes(b64)], { type: "image/png" })));
          }
          result = apiRes;
        }
      }

      showProgress("encode", 100, "Complete");
      const entry = {
        ...result,
        nxcBlob,
        pngBlob,
        sheetBlob,
        zipBlob,
        tilePreviewUrls,
        saved: false,
      };
      // Strip huge base64 strings before saving to IndexedDB
      delete entry.nxc_b64;
      delete entry.visual_png_b64;
      delete entry.contact_sheet_b64;
      delete entry.tiles_zip_b64;
      delete entry.tiles_preview_b64;

      if (saveLocal) {
        await window.NexLibrary.put({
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
          processing_location: entry.processing_location,
          created_at: entry.created_at,
          nxcBlob: entry.nxcBlob,
          pngBlob: entry.pngBlob || null,
          zipBlob: entry.zipBlob || null,
        });
        entry.saved = true;
      }

      state.lastEncoded = entry;
      renderEncodeResult(entry);
      toast(`NEXCODE created (${entry.processing_location === "browser_worker" ? "100% in browser" : "stateless API"})`);
      refreshHomeStats();
    } catch (err) {
      $("encode-error").textContent = err.message;
      $("encode-error").classList.remove("hidden");
      hideProgress("encode");
    } finally {
      $("btn-start-encode").disabled = false;
    }
  });

  function renderEncodeResult(res) {
    $("encode-result-panel").classList.remove("hidden");
    $("res-orig-size").textContent = `${fmtBytes(res.original_size)}`;
    $("res-comp-payload").textContent = `${fmtBytes(res.compressed_payload_size)}`;
    $("res-cont-size").textContent = `${fmtBytes(res.container_size)}`;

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
    $("res-proc-loc").textContent = res.processing_location === "browser_worker"
      ? "Local Web Worker (never uploaded)"
      : "Stateless API (temp wiped immediately)";
    $("res-sha256").textContent = res.original_sha256;

    const candParts = res.candidates_tested
      ? Object.entries(res.candidates_tested).map(([k, v]) => `${k}: ${fmtBytes(v)}`).join(" · ")
      : "";
    $("res-comp-reason").innerHTML = `<strong>Compression Decision:</strong> ${escapeHtml(res.compression_reason || "")}` +
      (candParts ? `<div class="mono" style="margin-top:4px; font-size:12px;">Tested on sample → ${escapeHtml(candParts)}</div>` : "");

    const badges = [];
    badges.push(`<span class="badge">NXC v${res.format_version || 2}</span>`);
    badges.push(`<span class="badge ${res.processing_location === "browser_worker" ? "badge-ok" : "badge-accent"}">${res.processing_location === "browser_worker" ? "ON-DEVICE" : "ZERO-STORAGE API"}</span>`);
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

    $("btn-save-code").textContent = res.saved ? "Saved Locally (My Codes)" : "Save to Device (My Codes)";
    $("btn-save-code").disabled = Boolean(res.saved);

    if (res.pngBlob) {
      $("btn-export-png").href = trackBlobUrl(res.pngBlob);
      $("btn-export-png").download = `${stem}_nexcode.png`;
      $("btn-export-png").classList.remove("hidden");
      $("btn-gen-visual").classList.add("hidden");
    } else {
      $("btn-export-png").classList.add("hidden");
      $("btn-gen-visual").classList.toggle("hidden", Boolean(res.zipBlob));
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

  $("btn-gen-visual").addEventListener("click", async () => {
    const r = state.lastEncoded;
    if (!r || !r.nxcBlob) return;
    try {
      toast("Rendering visual matrix from .nxc container (stateless)…");
      const vis = await window.NexAPI.renderVisualFromNxc(
        r.nxcBlob,
        `${r.code_id}.nxc`,
        r.visual_profile || "standard",
        state.prefs.max_visual_tiles,
        state.prefs.include_caption
      );
      r.mode = vis.mode;
      r.total_tiles = vis.total_tiles;
      r.tiles_generated = vis.tiles_generated;
      r.visual_note = vis.visual_note;
      if (vis.visual_png_b64) r.pngBlob = new Blob([window.NexAPI.b64ToBytes(vis.visual_png_b64)], { type: "image/png" });
      if (vis.contact_sheet_b64) r.sheetBlob = new Blob([window.NexAPI.b64ToBytes(vis.contact_sheet_b64)], { type: "image/png" });
      if (vis.tiles_zip_b64) r.zipBlob = new Blob([window.NexAPI.b64ToBytes(vis.tiles_zip_b64)], { type: "application/zip" });
      renderEncodeResult(r);
    } catch (err) {
      toast(`Visual render failed: ${err.message}`);
    }
  });

  $("btn-save-code").addEventListener("click", async () => {
    const r = state.lastEncoded;
    if (!r) return;
    try {
      await window.NexLibrary.put({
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
        processing_location: r.processing_location,
        created_at: r.created_at,
        nxcBlob: r.nxcBlob,
        pngBlob: r.pngBlob || null,
        zipBlob: r.zipBlob || null,
      });
      r.saved = true;
      $("btn-save-code").textContent = "Saved Locally (My Codes)";
      $("btn-save-code").disabled = true;
      toast("Saved to browser IndexedDB (My Codes).");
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
    await decodeNxcBlob(new File([r.nxcBlob], `${r.code_id}.nxc`, { type: "application/octet-stream" }), pw);
  });

  // ---------- 3. Scan & Offline Decode ----------
  async function decodeNxcBlob(file, password) {
    $("scan-error").classList.add("hidden");
    $("scan-result-panel").classList.add("hidden");
    showProgress("scan", 20, "Attempting offline Web Worker decode…");

    try {
      // Try 100% local offline Web Worker first when no password is supplied
      if (!password && file.size <= MAX_BROWSER_WARN_BYTES) {
        try {
          const buf = await file.arrayBuffer();
          const res = await runWorker({ cmd: "decode", nxcBuffer: buf });
          const blob = new Blob([res.recovered.file_buffer], { type: res.recovered.mime_type });
          delete res.recovered.file_buffer;
          res.recovered.blob = blob;
          showProgress("scan", 100, "Verified offline");
          renderRecovered(res);
          toast("Verified offline in browser Web Worker!");
          return;
        } catch (err) {
          if (!/^NEEDS_API_/.test(err.message)) {
            throw err;
          }
          // Fall through cleanly to stateless API for zstd/lzma/AES/ECC
        }
      }

      showProgress("scan", 45, "Decoding via stateless API (zero persistence)…");
      const fd = new FormData();
      fd.append("file", file);
      if (password) fd.append("password", password);
      const res = await window.NexAPI.scanContainer(fd, (pct) => {
        showProgress("scan", Math.min(95, pct), "Verifying SHA-256 & decompressing…");
      });
      res.recovered.blob = new Blob([window.NexAPI.b64ToBytes(res.recovered.file_b64)], { type: res.recovered.mime_type });
      delete res.recovered.file_b64;
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      toast("Verified via stateless API (temp wiped).");
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
    }
  }

  wireDropzone($("scan-nxc-dropzone"), $("scan-nxc-input"), async (files) => {
    const f = files[0];
    if (!f) return;
    state.scanNxcFile = f;
    $("scan-error").classList.add("hidden");
    $("inspect-nxc-box").classList.add("hidden");
    $("btn-decode-nxc").disabled = false;
    try {
      const info = await window.NexAPI.inspectNxc(f);
      $("inspect-nxc-kv").innerHTML = `
        <div class="kv-item"><div class="kv-label">Filename</div><div class="kv-val mono">${escapeHtml(info.filename)}</div></div>
        <div class="kv-item"><div class="kv-label">Code ID</div><div class="kv-val mono">${escapeHtml(info.code_id)}</div></div>
        <div class="kv-item"><div class="kv-label">Format / Compression</div><div class="kv-val mono">NXC v${info.format_version} · ${escapeHtml(info.compression_alg || "none")}</div></div>
        <div class="kv-item"><div class="kv-label">Original Size</div><div class="kv-val mono">${fmtBytes(info.original_size)} (${info.original_size.toLocaleString()} B)</div></div>
        <div class="kv-item"><div class="kv-label">Encryption</div><div class="kv-val">${info.encrypted ? '<span class="badge badge-warn">AES-256-GCM</span>' : 'None'}</div></div>
        <div class="kv-item"><div class="kv-label">Created</div><div class="kv-val">${escapeHtml(fmtDate(info.created_at))}</div></div>
      `;
      $("inspect-nxc-box").classList.remove("hidden");
    } catch (_) {
      // Offline mode: user can still click Decode & Verify .nxc directly in Web Worker!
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
    await decodeNxcBlob(state.scanNxcFile, $("scan-password").value);
  });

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
    const fd = new FormData();
    state.scanImages.forEach((f) => fd.append("files", f));
    const pw = $("scan-password").value;
    if (pw) fd.append("password", pw);

    showProgress("scan", 15, "Scanning visual matrix with OpenCV…");
    try {
      const res = await window.NexAPI.scanImages(fd, (pct) => {
        showProgress("scan", Math.min(95, pct), "Rectifying & running RS decoding…");
      });
      res.recovered.blob = new Blob([window.NexAPI.b64ToBytes(res.recovered.file_b64)], { type: res.recovered.mime_type });
      delete res.recovered.file_b64;
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      toast("Visual NEXCODE verified and recovered.");
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
      if (err.payload && err.payload.status === "incomplete") {
        renderSegmentSlots($("scan-incomplete-slots"), err.payload.total_tiles, err.payload.received_segments);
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

  // Camera Scanner
  function stopCameraUI() {
    window.NexCamera.stop($("camera-video"));
    $("camera-video").classList.add("hidden");
    $("camera-reticle").classList.add("hidden");
    $("camera-placeholder").classList.remove("hidden");
    $("btn-cam-start").classList.remove("hidden");
    $("btn-cam-capture").classList.add("hidden");
    $("btn-cam-stop").classList.add("hidden");
  }

  $("btn-cam-start").addEventListener("click", async () => {
    $("camera-status").classList.add("hidden");
    window.NexCamera.resetQueue();
    $("camera-segment-slots").innerHTML = "";
    try {
      await window.NexCamera.start($("camera-video"));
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

  $("btn-cam-capture").addEventListener("click", async () => {
    $("camera-status").classList.add("hidden");
    try {
      const q = await window.NexCamera.captureAndQueue($("camera-video"), $("camera-canvas"));
      $("camera-status").textContent = `Captured segment ${q.meta.tile_index + 1}/${q.total} for ${q.codeId} (${q.received.length}/${q.total} collected).`;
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
    const files = window.NexCamera.getQueuedBlobs();
    if (!files.length) return;
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    const pw = $("scan-password").value;
    if (pw) fd.append("password", pw);
    $("scan-error").classList.add("hidden");
    try {
      showProgress("scan", 45, "Reassembling camera segments…");
      const res = await window.NexAPI.scanImages(fd);
      res.recovered.blob = new Blob([window.NexAPI.b64ToBytes(res.recovered.file_b64)], { type: res.recovered.mime_type });
      delete res.recovered.file_b64;
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      stopCameraUI();
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
    }
  });

  function renderRecovered(res) {
    if (state.currentRecovered && state.currentRecovered.objectUrl) {
      URL.revokeObjectURL(state.currentRecovered.objectUrl);
    }
    const rec = res.recovered;
    const objUrl = URL.createObjectURL(rec.blob);
    rec.objectUrl = objUrl;
    state.currentRecovered = rec;
    state.previewVisible = false;

    $("scan-result-panel").classList.remove("hidden");
    $("rec-filename").textContent = rec.filename;
    $("rec-code-id").textContent = `${rec.code_id} (NXC v${res.format_version})`;
    $("rec-size").textContent = `${fmtBytes(rec.size)} (${rec.size.toLocaleString()} B)`;
    $("rec-mime").textContent = `${res.compression_alg || "none"} · ${rec.mime_type}`;
    $("rec-sha256").textContent = rec.sha256;
    $("rec-loc-badge").textContent = res.processing_location === "browser_worker" ? "OFFLINE BROWSER" : "STATELESS API";
    $("rec-loc-badge").className = `badge ${res.processing_location === "browser_worker" ? "badge-ok" : "badge-accent"}`;

    $("btn-rec-download").href = objUrl;
    $("btn-rec-download").download = rec.filename;

    const totalCorrected = (rec.corrected_symbols || 0) + (res.visual_ecc_corrected || 0);
    if (totalCorrected > 0) {
      $("rec-ecc-badge").textContent = `REPAIRED ${totalCorrected} RS SYMBOL(S)`;
      $("rec-ecc-badge").className = "badge badge-accent";
      $("rec-ecc-badge").classList.remove("hidden");
    } else {
      $("rec-ecc-badge").classList.add("hidden");
    }

    $("rec-preview-box").classList.add("hidden");
    $("rec-preview-box").innerHTML = "";
    if (rec.previewable) {
      $("btn-rec-preview").classList.remove("hidden");
      $("btn-rec-preview").textContent = "Show Preview";
      $("rec-preview-note").classList.add("hidden");
    } else {
      $("btn-rec-preview").classList.add("hidden");
      $("rec-preview-note").textContent =
        "Inline preview is disabled for this file format for safety. The recovered file is verified and ready to download.";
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

  // ---------- 4. My Codes (Local IndexedDB) ----------
  async function refreshCodes() {
    try {
      state.codesCache = await window.NexLibrary.list();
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
      body.innerHTML = `<tr><td colspan="6" style="padding:28px; text-align:center; color:var(--ink-muted);">No saved NEXCODEs in this browser yet.</td></tr>`;
      return;
    }
    body.innerHTML = list
      .map((c) => {
        const pct = Number(c.compression_percentage || 0);
        const savingsBadge = c.is_smaller_than_original
          ? `<span class="badge badge-ok">${pct.toFixed(1)}%</span>`
          : `<span class="badge badge-warn">+${fmtBytes(c.container_size - c.original_size)}</span>`;
        return `
        <tr>
          <td><strong>${escapeHtml(c.filename)}</strong>${c.encrypted ? ' <span class="badge badge-warn">ENC</span>' : ""}</td>
          <td class="mono" style="font-size:12px;">${escapeHtml(c.code_id)}</td>
          <td class="mono" style="font-size:12px;">${escapeHtml(c.compression_alg || "none")} · ${fmtBytes(c.original_size)} → ${fmtBytes(c.container_size)}</td>
          <td>${savingsBadge}</td>
          <td style="font-size:12.5px; color:var(--ink-secondary);">${escapeHtml(fmtDate(c.created_at))}</td>
          <td>
            <div class="btn-row" style="gap:6px;">
              <button class="btn btn-sm" data-exp-nxc="${escapeHtml(c.code_id)}" type="button">.nxc</button>
              ${c.pngBlob ? `<button class="btn btn-sm" data-exp-png="${escapeHtml(c.code_id)}" type="button">PNG</button>` : ""}
              <button class="btn btn-sm" data-recover="${escapeHtml(c.code_id)}" data-enc="${c.encrypted ? "1" : "0"}" type="button">Recover</button>
              <button class="btn btn-sm btn-danger" data-delete="${escapeHtml(c.code_id)}" type="button">Delete</button>
            </div>
          </td>
        </tr>`;
      })
      .join("");

    body.querySelectorAll("[data-exp-nxc]").forEach((b) =>
      b.addEventListener("click", async () => {
        const rec = await window.NexLibrary.get(b.dataset.expNxc);
        if (!rec || !rec.nxcBlob) return;
        const a = document.createElement("a");
        const url = URL.createObjectURL(rec.nxcBlob);
        a.href = url;
        a.download = `${rec.filename.replace(/\.[^.]+$/, "")}.nxc`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      })
    );
    body.querySelectorAll("[data-exp-png]").forEach((b) =>
      b.addEventListener("click", async () => {
        const rec = await window.NexLibrary.get(b.dataset.expPng);
        if (!rec || !rec.pngBlob) return;
        const a = document.createElement("a");
        const url = URL.createObjectURL(rec.pngBlob);
        a.href = url;
        a.download = `${rec.code_id}.png`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      })
    );
    body.querySelectorAll("[data-recover]").forEach((b) =>
      b.addEventListener("click", async () => {
        const rec = await window.NexLibrary.get(b.dataset.recover);
        if (!rec || !rec.nxcBlob) return;
        let pw = "";
        if (b.dataset.enc === "1") {
          pw = prompt("This NEXCODE is encrypted. Enter password:") || "";
          if (!pw) return;
        }
        navigate("scan");
        await decodeNxcBlob(new File([rec.nxcBlob], `${rec.code_id}.nxc`, { type: "application/octet-stream" }), pw);
      })
    );
    body.querySelectorAll("[data-delete]").forEach((b) =>
      b.addEventListener("click", async () => {
        const id = b.dataset.delete;
        if (!confirm(`Delete ${id} from this browser?`)) return;
        await window.NexLibrary.remove(id);
        toast(`Deleted ${id} from local browser library.`);
        refreshCodes();
        refreshHomeStats();
      })
    );
  }

  $("codes-search").addEventListener("input", renderCodesTable);
  $("btn-refresh-codes").addEventListener("click", refreshCodes);

  // ---------- 5. Settings ----------
  function loadSettingsUI() {
    $("set-profile").value = state.prefs.default_visual_profile;
    $("set-max-tiles").value = state.prefs.max_visual_tiles;
    $("set-caption").checked = Boolean(state.prefs.include_caption);
    $("set-dark-mode").checked = Boolean(state.prefs.dark_mode);
  }

  $("set-dark-mode").addEventListener("change", (e) => applyTheme(e.target.checked));
  $("btn-save-settings").addEventListener("click", () => {
    state.prefs.default_visual_profile = $("set-profile").value;
    state.prefs.max_visual_tiles = Math.max(1, Math.min(1024, Number($("set-max-tiles").value) || 256));
    state.prefs.include_caption = $("set-caption").checked;
    savePrefs(state.prefs);
    $("opt-profile").value = state.prefs.default_visual_profile;
    toast("Preferences saved locally in browser.");
  });

  document.querySelectorAll(".calc-preset").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const bytes = Number(btn.dataset.bytes);
      const profile = $("set-profile").value || "standard";
      try {
        const est = await window.NexAPI.capacityEstimate(bytes, profile);
        const out = $("calc-output");
        out.innerHTML = `<strong>${fmtBytes(bytes)}</strong> at <strong>${escapeHtml(est.profile)} (${est.grid_size}×${est.grid_size})</strong>:
          <span class="mono">${est.payload_bytes_per_tile.toLocaleString()} B/tile</span> →
          <strong>${est.estimated_tiles.toLocaleString()} visual tile(s)</strong>.
          <div style="margin-top:6px; font-size:12.5px;">${escapeHtml(est.honest_note)}</div>`;
        out.classList.remove("hidden");
      } catch (err) {
        toast(err.message);
      }
    });
  });

  // Init
  applyTheme(state.prefs.dark_mode);
  $("opt-profile").value = state.prefs.default_visual_profile;
  refreshHomeStats();
})();
