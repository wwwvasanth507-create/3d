/* NEXCODE v0.1 — API Client Helpers (Zero external dependencies) */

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
          const pct = Math.round((ev.loaded / ev.total) * 100);
          onProgress(pct, ev.loaded, ev.total);
        }
      };
      xhr.onload = () => {
        let data = null;
        try {
          data = JSON.parse(xhr.responseText);
        } catch (_) {
          data = null;
        }
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(data);
        } else {
          const err = new Error((data && data.detail) || `HTTP ${xhr.status}`);
          err.status = xhr.status;
          err.payload = data;
          reject(err);
        }
      };
      xhr.onerror = () => reject(new Error("Network error while communicating with local NEXCODE server."));
      xhr.send(formData);
    });
  }

  return {
    stats: () => requestJSON("/api/stats"),
    capacityEstimate: (bytes, profile) =>
      requestJSON(`/api/capacity-estimate?size_bytes=${encodeURIComponent(bytes)}&profile=${encodeURIComponent(profile)}`),
    listCodes: () => requestJSON("/api/codes"),
    saveCode: (codeId) => requestJSON(`/api/codes/${encodeURIComponent(codeId)}/save`, { method: "POST" }),
    deleteCode: (codeId) => requestJSON(`/api/codes/${encodeURIComponent(codeId)}`, { method: "DELETE" }),
    decodeSaved: (codeId, password) => {
      const fd = new FormData();
      if (password) fd.append("password", password);
      return requestJSON(`/api/codes/${encodeURIComponent(codeId)}/decode`, { method: "POST", body: fd });
    },
    getSettings: () => requestJSON("/api/settings"),
    saveSettings: (patch) =>
      requestJSON("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch),
      }),
    inspectNxc: (file) => {
      const fd = new FormData();
      fd.append("file", file);
      return requestJSON("/api/scan/inspect-nxc", { method: "POST", body: fd });
    },
    encodeFile: (formData, onProgress) => uploadWithProgress("/api/encode", formData, onProgress),
    scanContainer: (formData, onProgress) => uploadWithProgress("/api/scan/container", formData, onProgress),
    scanImages: (formData, onProgress) => uploadWithProgress("/api/scan/images", formData, onProgress),
    scanSingleFrame: (blob) => {
      const fd = new FormData();
      fd.append("file", blob, "frame.png");
      return requestJSON("/api/scan/image-tile", { method: "POST", body: fd });
    },
  };
})();
