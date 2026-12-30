/* NEXCODE v0.2 — Stateless API Client & Base64 Binary Helpers */

window.NexAPI = (() => {
  async function requestJSON(url, options = {}) {
    const res = await fetch(url, options);
    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = null;
    }
    if (!res.ok) {
      const err = new Error((data && data.detail) || `Request failed (${res.status})`);
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  function uploadWithProgress(url, formData, onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", url);
      xhr.upload.onprogress = (ev) => {
        if (ev.lengthComputable && typeof onProgress === "function") {
          onProgress(Math.round((ev.loaded / ev.total) * 100), ev.loaded, ev.total);
        }
      };
      xhr.onload = () => {
        let data = null;
        try {
          data = JSON.parse(xhr.responseText);
        } catch (_) {
          data = null;
        }
        if (xhr.status >= 200 && xhr.status < 300) resolve(data);
        else {
          const err = new Error((data && data.detail) || `HTTP ${xhr.status}`);
          err.status = xhr.status;
          err.payload = data;
          reject(err);
        }
      };
      xhr.onerror = () => reject(new Error("Network error while communicating with NEXCODE stateless API."));
      xhr.send(formData);
    });
  }

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  return {
    b64ToBytes,
    stats: () => requestJSON("/api/stats"),
    capacityEstimate: (bytes, profile) =>
      requestJSON(`/api/capacity-estimate?size_bytes=${encodeURIComponent(bytes)}&profile=${encodeURIComponent(profile)}`),
    inspectNxc: (file) => {
      const fd = new FormData();
      fd.append("file", file);
      return requestJSON("/api/scan/inspect-nxc", { method: "POST", body: fd });
    },
    encodeFile: (formData, onProgress) => uploadWithProgress("/api/encode", formData, onProgress),
    encodeStream: async (formData) => {
      const res = await fetch("/api/encode/stream", { method: "POST", body: formData });
      if (!res.ok) {
        let msg = `Stream encode failed (${res.status})`;
        try { msg = (await res.json()).detail || msg; } catch (_) {}
        throw new Error(msg);
      }
      const statsRaw = res.headers.get("X-NEXCODE-Stats");
      const stats = statsRaw ? JSON.parse(statsRaw) : {};
      const blob = await res.blob();
      return { blob, stats };
    },
    renderVisualFromNxc: (nxcBlob, filename, profile, maxTiles, includeCaption) => {
      const fd = new FormData();
      fd.append("file", nxcBlob, filename || "container.nxc");
      fd.append("visual_profile", profile);
      fd.append("max_visual_tiles", String(maxTiles));
      fd.append("include_caption", includeCaption ? "true" : "false");
      return requestJSON("/api/render-visual", { method: "POST", body: fd });
    },
    scanContainer: (formData, onProgress) => uploadWithProgress("/api/scan/container", formData, onProgress),
    scanImages: (formData, onProgress) => uploadWithProgress("/api/scan/images", formData, onProgress),
    scanSingleFrame: (blob) => {
      const fd = new FormData();
      fd.append("file", blob, "frame.png");
      return requestJSON("/api/scan/image-tile", { method: "POST", body: fd });
    },
  };
})();
