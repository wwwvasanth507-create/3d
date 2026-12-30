/* NEXCODE v0.1 — Main Single-Page Application Logic */

(() => {
  const state = {
    selectedEncodeFile: null,
    lastEncoded: null,
    scanImages: [],
    scanNxcFile: null,
    codesCache: [],
    currentRecovered: null,
    previewVisible: false,
  };

  // ---------- Helpers ----------
  const $ = (id) => document.getElementById(id);

  function fmtBytes(n) {
    if (n === 0) return "0 B";
    if (!Number.isFinite(n)) return "—";
    const units = ["B", "KB", "MB", "GB", "TB"];
    const i = Math.min(units.length - 1, Math.floor(Math.log(n) / Math.log(1024)));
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
    setTimeout(() => el.remove(), 3400);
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
    localStorage.setItem("nexcode_theme", dark ? "dark" : "light");
    const chk = $("set-dark-mode");
    if (chk) chk.checked = dark;
  }

  // ---------- Navigation ----------
  function navigate(page) {
    document.querySelectorAll(".nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.page === page);
    });
    document.querySelectorAll(".page").forEach((p) => {
      p.classList.toggle("active", p.id === `page-${page}`);
    });
    if (page !== "scan" && window.NexCamera.isRunning()) {
      stopCameraUI();
    }
    if (page === "home") refreshHomeStats();
    if (page === "codes") refreshCodes();
    if (page === "settings") loadSettings();
  }

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.page));
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.goto));
  });

  // Scan Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `pane-${target}`));
      $("scan-error").classList.add("hidden");
      $("scan-incomplete-slots").innerHTML = "";
    });
  });

  // ---------- Dropzone Wire Helper ----------
  function wireDropzone(dropEl, inputEl, onFiles) {
    dropEl.addEventListener("click", () => inputEl.click());
    dropEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        inputEl.click();
      }
    });
    ["dragenter", "dragover"].forEach((ev) => {
      dropEl.addEventListener(ev, (e) => {
        e.preventDefault();
        dropEl.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      dropEl.addEventListener(ev, (e) => {
        e.preventDefault();
        dropEl.classList.remove("dragover");
      });
    });
    dropEl.addEventListener("drop", (e) => {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        onFiles(Array.from(e.dataTransfer.files));
      }
    });
    inputEl.addEventListener("change", () => {
      if (inputEl.files && inputEl.files.length) {
        onFiles(Array.from(inputEl.files));
      }
    });
  }

  // ---------- 1. Home Stats ----------
  async function refreshHomeStats() {
    try {
      const s = await window.NexAPI.stats();
      $("stat-total-codes").textContent = String(s.total_codes);
      $("stat-orig-bytes").textContent = fmtBytes(s.total_original_bytes);
      $("stat-encrypted").textContent = String(s.encrypted_codes);
      $("stat-modes").textContent = `${s.single_mode_codes} / ${s.segmented_mode_codes}`;
      const isLocal = s.storage_mode === "local";
      $("stat-storage-sub").textContent = isLocal ? "Local offline library" : "Optional cloud mode";
      $("sidebar-storage-label").textContent = isLocal ? "Local Offline Mode" : "Cloud Mode (Optional)";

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
    } catch (err) {
      toast(`Could not load status: ${err.message}`);
    }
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
        : `${est.estimated_tiles.toLocaleString()} tiles (exceeds cap; .nxc still lossless)`;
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
    $("encode-file-type").textContent = f.type || "application/octet-stream (raw binary)";
    $("encode-file-info").classList.remove("hidden");
    $("encode-error").classList.add("hidden");
    $("btn-start-encode").disabled = false;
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

    const fd = new FormData();
    fd.append("file", f);
    fd.append("visual_profile", $("opt-profile").value);
    fd.append("compress", $("opt-compress").checked ? "true" : "false");
    fd.append("enable_ecc", $("opt-ecc").checked ? "true" : "false");
    fd.append("chunk_size", $("opt-chunk-size").value);
    fd.append("save_to_library", $("opt-save-lib").checked ? "true" : "false");
    const pw = $("opt-password").value;
    if (pw) fd.append("password", pw);

    showProgress("encode", 5, "Uploading file…");
    try {
      const res = await window.NexAPI.encodeFile(fd, (pct) => {
        showProgress("encode", Math.min(95, pct), pct < 100 ? "Uploading stream…" : "Encoding container & visual matrix…");
      });
      showProgress("encode", 100, "Complete");
      state.lastEncoded = res;
      renderEncodeResult(res);
      toast(`NEXCODE created: ${res.code_id}`);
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
    $("res-code-id").textContent = res.code_id;
    $("res-sha256").textContent = res.original_sha256;
    $("res-sizes").textContent = `${fmtBytes(res.original_size)} → ${fmtBytes(res.container_size)}`;
    $("res-chunks-tiles").textContent = `${res.chunk_count} chunk(s) · ${res.total_tiles.toLocaleString()} tile(s)`;

    const badges = [];
    badges.push(`<span class="badge ${res.mode === "SINGLE" ? "badge-ok" : "badge-accent"}">Mode ${res.mode === "SINGLE" ? "A · SINGLE" : "B · SEGMENTED"}</span>`);
    if (res.encrypted) badges.push(`<span class="badge badge-warn">AES-256-GCM</span>`);
    if (res.ecc_enabled) badges.push(`<span class="badge">RS ECC</span>`);
    if (res.saved) badges.push(`<span class="badge badge-ok">SAVED</span>`);
    $("encode-result-badges").innerHTML = badges.join("");

    // Visual note (honest cap warning for huge files)
    if (res.visual_note) {
      $("res-visual-note").textContent = res.visual_note;
      $("res-visual-note").classList.remove("hidden");
    } else {
      $("res-visual-note").classList.add("hidden");
    }

    // Export links
    $("btn-export-nxc").href = res.urls.nxc_download;
    if (res.urls.single_png) {
      $("btn-export-png").href = res.urls.single_png;
      $("btn-export-png").classList.remove("hidden");
    } else {
      $("btn-export-png").classList.add("hidden");
    }
    if (res.urls.tiles_zip) {
      $("btn-export-zip").href = res.urls.tiles_zip;
      $("btn-export-zip").classList.remove("hidden");
    } else {
      $("btn-export-zip").classList.add("hidden");
    }

    // Save button state
    $("btn-save-code").textContent = res.saved ? "Saved in My Codes" : "Save NEXCODE";
    $("btn-save-code").disabled = Boolean(res.saved);

    // Visual stage
    const stage = $("res-visual-stage");
    const grid = $("res-tile-grid");
    grid.innerHTML = "";
    if (res.urls.single_png) {
      stage.classList.remove("hidden");
      $("res-visual-img").src = res.urls.single_png;
      $("res-visual-caption").textContent = `Single self-contained visual NEXCODE (${res.visual_profile} profile)`;
      grid.classList.add("hidden");
    } else if (res.urls.contact_sheet) {
      stage.classList.remove("hidden");
      $("res-visual-img").src = res.urls.contact_sheet;
      $("res-visual-caption").textContent = `Mode B contact sheet — ${res.total_tiles} indexed visual tiles under one logical Code ID`;
      if (res.urls.tiles && res.urls.tiles.length) {
        grid.classList.remove("hidden");
        res.urls.tiles.forEach((url, idx) => {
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

  $("btn-save-code").addEventListener("click", async () => {
    if (!state.lastEncoded) return;
    try {
      await window.NexAPI.saveCode(state.lastEncoded.code_id);
      state.lastEncoded.saved = true;
      $("btn-save-code").textContent = "Saved in My Codes";
      $("btn-save-code").disabled = true;
      toast("Saved to My Codes library.");
      refreshHomeStats();
    } catch (err) {
      toast(`Save failed: ${err.message}`);
    }
  });

  $("btn-verify-now").addEventListener("click", async () => {
    if (!state.lastEncoded) return;
    const pw = $("opt-password").value;
    navigate("scan");
    try {
      showProgress("scan", 45, "Decoding & verifying SHA-256…");
      const res = await window.NexAPI.decodeSaved(state.lastEncoded.code_id, pw);
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
    }
  });

  // ---------- 3. Scan NEXCODE ----------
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
        showProgress("scan", Math.min(95, pct), pct < 100 ? "Uploading image(s)…" : "Rectifying & running RS decoding…");
      });
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      toast("Visual NEXCODE verified and recovered.");
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
      if (err.payload && err.payload.status === "incomplete") {
        renderSegmentSlots(
          $("scan-incomplete-slots"),
          err.payload.total_tiles,
          err.payload.received_segments
        );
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
    if (total > cap) {
      html.push(`<div class="seg-slot">+${total - cap} more</div>`);
    }
    container.innerHTML = html.join("");
  }

  // Container import
  wireDropzone($("scan-nxc-dropzone"), $("scan-nxc-input"), async (files) => {
    const f = files[0];
    if (!f) return;
    state.scanNxcFile = f;
    $("scan-error").classList.add("hidden");
    $("inspect-nxc-box").classList.add("hidden");
    $("btn-decode-nxc").disabled = true;

    try {
      const info = await window.NexAPI.inspectNxc(f);
      $("inspect-nxc-kv").innerHTML = `
        <div class="kv-item"><div class="kv-label">Filename</div><div class="kv-val mono">${escapeHtml(info.filename)}</div></div>
        <div class="kv-item"><div class="kv-label">Code ID</div><div class="kv-val mono">${escapeHtml(info.code_id)}</div></div>
        <div class="kv-item"><div class="kv-label">Format Version</div><div class="kv-val mono">NXC v${info.format_version}</div></div>
        <div class="kv-item"><div class="kv-label">Original Size</div><div class="kv-val mono">${fmtBytes(info.original_size)} (${info.original_size.toLocaleString()} B)</div></div>
        <div class="kv-item"><div class="kv-label">Encryption</div><div class="kv-val">${info.encrypted ? '<span class="badge badge-warn">AES-256-GCM (password required)</span>' : 'None'}</div></div>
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
    $("scan-error").classList.add("hidden");
    $("scan-result-panel").classList.add("hidden");
    const fd = new FormData();
    fd.append("file", state.scanNxcFile);
    const pw = $("scan-password").value;
    if (pw) fd.append("password", pw);

    showProgress("scan", 15, "Decoding & verifying SHA-256…");
    try {
      const res = await window.NexAPI.scanContainer(fd, (pct) => {
        showProgress("scan", Math.min(95, pct), "Verifying container chunks & hash…");
      });
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      toast("Container decoded and SHA-256 verified.");
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
    }
  });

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
      showProgress("scan", 100, "Verified");
      renderRecovered(res);
      stopCameraUI();
    } catch (err) {
      hideProgress("scan");
      $("scan-error").textContent = err.message;
      $("scan-error").classList.remove("hidden");
    }
  });

  // Recovered File Renderer
  function renderRecovered(res) {
    const rec = res.recovered;
    state.currentRecovered = rec;
    state.previewVisible = false;
    $("scan-result-panel").classList.remove("hidden");
    $("rec-filename").textContent = rec.filename;
    $("rec-code-id").textContent = `${rec.code_id} (NXC v${res.format_version})`;
    $("rec-size").textContent = `${fmtBytes(rec.size)} (${rec.size.toLocaleString()} B)`;
    $("rec-mime").textContent = rec.mime_type;
    $("rec-sha256").textContent = rec.sha256;
    $("btn-rec-download").href = `/api/recovered/${rec.token}/download`;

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
        "Inline preview is disabled for this binary/executable format for safety. The recovered file is verified and ready to download.";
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
    const url = `/api/recovered/${rec.token}/preview`;
    box.innerHTML = "";
    const mime = rec.mime_type;
    if (mime.startsWith("image/")) {
      box.innerHTML = `<img src="${url}" alt="Recovered image preview" />`;
    } else if (mime === "application/pdf") {
      box.innerHTML = `<iframe src="${url}" title="Recovered PDF preview"></iframe>`;
    } else if (mime.startsWith("audio/")) {
      box.innerHTML = `<audio controls src="${url}"></audio>`;
    } else if (mime.startsWith("video/")) {
      box.innerHTML = `<video controls src="${url}"></video>`;
    } else {
      try {
        const res = await fetch(url);
        const text = await res.text();
        const pre = document.createElement("pre");
        pre.textContent = text;
        box.appendChild(pre);
      } catch (err) {
        box.textContent = `Preview failed: ${err.message}`;
      }
    }
    box.classList.remove("hidden");
    $("btn-rec-preview").textContent = "Hide Preview";
    state.previewVisible = true;
  });

  // ---------- 4. My Codes ----------
  async function refreshCodes() {
    try {
      const data = await window.NexAPI.listCodes();
      state.codesCache = data.codes || [];
      renderCodesTable();
    } catch (err) {
      toast(`Failed to load library: ${err.message}`);
    }
  }

  function renderCodesTable() {
    const q = ($("codes-search").value || "").trim().toLowerCase();
    const list = state.codesCache.filter(
      (c) =>
        !q ||
        c.filename.toLowerCase().includes(q) ||
        c.code_id.toLowerCase().includes(q)
    );
    const body = $("codes-table-body");
    if (!list.length) {
      body.innerHTML = `<tr><td colspan="6" style="padding:28px; text-align:center; color:var(--ink-muted);">No matching NEXCODEs found.</td></tr>`;
      return;
    }
    body.innerHTML = list
      .map(
        (c) => `
        <tr>
          <td>
            <strong>${escapeHtml(c.filename)}</strong>
            ${c.encrypted ? ' <span class="badge badge-warn">ENC</span>' : ""}
          </td>
          <td class="mono" style="font-size:12px;">${escapeHtml(c.code_id)}</td>
          <td><span class="badge ${c.mode === "SINGLE" ? "badge-ok" : "badge-accent"}">${c.mode}</span></td>
          <td class="mono">${fmtBytes(c.original_size)}</td>
          <td style="font-size:12.5px; color:var(--ink-secondary);">${escapeHtml(fmtDate(c.created_at))}</td>
          <td>
            <div class="btn-row" style="gap:6px;">
              <a class="btn btn-sm" href="${c.urls.nxc_download}" download>.nxc</a>
              ${c.urls.single_png ? `<a class="btn btn-sm" href="${c.urls.single_png}" download>PNG</a>` : ""}
              ${c.urls.tiles_zip ? `<a class="btn btn-sm" href="${c.urls.tiles_zip}" download>ZIP</a>` : ""}
              <button class="btn btn-sm" data-recover="${escapeHtml(c.code_id)}" data-enc="${c.encrypted ? "1" : "0"}" type="button">Recover</button>
              <button class="btn btn-sm btn-danger" data-delete="${escapeHtml(c.code_id)}" type="button">Delete</button>
            </div>
          </td>
        </tr>`
      )
      .join("");

    body.querySelectorAll("[data-delete]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.delete;
        if (!confirm(`Delete ${id} from local library?`)) return;
        try {
          await window.NexAPI.deleteCode(id);
          toast(`Deleted ${id}`);
          refreshCodes();
          refreshHomeStats();
        } catch (err) {
          toast(`Delete failed: ${err.message}`);
        }
      });
    });

    body.querySelectorAll("[data-recover]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.recover;
        let pw = "";
        if (btn.dataset.enc === "1") {
          pw = prompt("This NEXCODE is encrypted. Enter password:") || "";
          if (!pw) return;
        }
        navigate("scan");
        try {
          showProgress("scan", 45, "Decoding & verifying SHA-256…");
          const res = await window.NexAPI.decodeSaved(id, pw);
          showProgress("scan", 100, "Verified");
          renderRecovered(res);
        } catch (err) {
          hideProgress("scan");
          $("scan-error").textContent = err.message;
          $("scan-error").classList.remove("hidden");
        }
      });
    });
  }

  $("codes-search").addEventListener("input", renderCodesTable);
  $("btn-refresh-codes").addEventListener("click", refreshCodes);

  // ---------- 5. Settings ----------
  async function loadSettings() {
    try {
      const data = await window.NexAPI.getSettings();
      const s = data.settings;
      $("set-storage-mode").value = s.storage_mode;
      $("set-cloud-endpoint").value = s.cloud_endpoint || "";
      $("set-cloud-enc").checked = Boolean(s.cloud_require_encryption);
      $("set-profile").value = s.default_visual_profile;
      $("set-max-tiles").value = s.max_visual_tiles;
      $("set-compress").checked = Boolean(s.default_compress);
      $("set-caption").checked = Boolean(s.include_caption);
      $("set-cloud-status").textContent = data.cloud_status.message;
    } catch (err) {
      toast(`Could not load settings: ${err.message}`);
    }
  }

  $("set-dark-mode").addEventListener("change", (e) => applyTheme(e.target.checked));

  $("btn-save-settings").addEventListener("click", async () => {
    try {
      const patch = {
        storage_mode: $("set-storage-mode").value,
        cloud_endpoint: $("set-cloud-endpoint").value.trim(),
        cloud_require_encryption: $("set-cloud-enc").checked,
        default_visual_profile: $("set-profile").value,
        max_visual_tiles: Number($("set-max-tiles").value),
        default_compress: $("set-compress").checked,
        include_caption: $("set-caption").checked,
      };
      const data = await window.NexAPI.saveSettings(patch);
      $("opt-profile").value = data.settings.default_visual_profile;
      $("opt-compress").checked = Boolean(data.settings.default_compress);
      toast("Settings saved.");
      refreshHomeStats();
    } catch (err) {
      toast(`Settings error: ${err.message}`);
    }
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
  const savedTheme = localStorage.getItem("nexcode_theme");
  applyTheme(savedTheme === "dark");
  refreshHomeStats();
})();
