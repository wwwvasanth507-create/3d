/**
 * NEXCODE v0.2 — Dedicated ES-Module Web Worker
 * 100% client-side streaming engine with ZERO network calls.
 * Supports:
 *   - Blob.slice() chunked reading (never loads huge files into RAM unnecessarily)
 *   - OPFS temporary scratch files (auto-cleaned on completion, error, or cancel)
 *   - Transferable ArrayBuffers for zero-copy UI transfer
 *   - Cooperative cancellation via AbortController
 *   - Full NXC v2 encode + NXC v1/v2 decode + AES-256-GCM + scrypt + Reed-Solomon ECC
 */

import {
  createBlobSource,
  createByteSource,
  createMemorySink,
  decodeStream,
  encodeStream,
  inspectSource,
} from "./core/index.js";

let activeController = null;

async function createTempSink(useOpfs = false, maxMemHintBytes = 32 * 1024 * 1024) {
  if (
    useOpfs &&
    typeof navigator !== "undefined" &&
    navigator.storage &&
    typeof navigator.storage.getDirectory === "function"
  ) {
    try {
      const root = await navigator.storage.getDirectory();
      const tmpName = `nxc_tmp_${Date.now()}_${Math.random().toString(36).slice(2, 8)}.bin`;
      const handle = await root.getFileHandle(tmpName, { create: true });
      if (typeof handle.createSyncAccessHandle === "function") {
        const access = await handle.createSyncAccessHandle();
        let offset = 0;
        return {
          kind: "opfs",
          async write(chunk) {
            const bytes = chunk instanceof Uint8Array ? chunk : new Uint8Array(chunk);
            access.write(bytes, { at: offset });
            offset += bytes.byteLength;
          },
          getSize() {
            return offset;
          },
          async toFile(mime = "application/octet-stream") {
            access.flush();
            access.close();
            const f = await handle.getFile();
            return new Blob([f], { type: mime });
          },
          async cleanup() {
            try { access.close(); } catch (_) {}
            try { await root.removeEntry(tmpName); } catch (_) {}
          },
        };
      }
      // Fallback async OPFS writable
      if (typeof handle.createWritable === "function") {
        const writable = await handle.createWritable();
        let size = 0;
        return {
          kind: "opfs",
          async write(chunk) {
            const bytes = chunk instanceof Uint8Array ? chunk : new Uint8Array(chunk);
            await writable.write(bytes);
            size += bytes.byteLength;
          },
          getSize() {
            return size;
          },
          async toFile(mime = "application/octet-stream") {
            await writable.close();
            const f = await handle.getFile();
            return new Blob([f], { type: mime });
          },
          async cleanup() {
            try { await writable.abort(); } catch (_) {}
            try { await root.removeEntry(tmpName); } catch (_) {}
          },
        };
      }
    } catch (_) {
      // OPFS blocked (e.g. private browsing); fall back cleanly to memory sink
    }
  }

  const mem = createMemorySink();
  return {
    kind: "memory",
    write: mem.write,
    getSize: mem.getSize,
    async toFile(mime = "application/octet-stream") {
      return mem.toBlob(mime);
    },
    async toUint8Array() {
      return mem.toUint8Array();
    },
    async cleanup() {},
  };
}

function makeSourceFromMsg(msg) {
  if (msg.file instanceof Blob) return createBlobSource(msg.file);
  if (msg.buffer) return createByteSource(new Uint8Array(msg.buffer));
  throw new Error("Worker message missing Blob/File or ArrayBuffer input.");
}

self.onmessage = async (ev) => {
  const msg = ev.data || {};
  if (msg.cmd === "cancel") {
    if (activeController) activeController.abort();
    return;
  }

  const controller = new AbortController();
  activeController = controller;
  let sink = null;

  try {
    if (msg.cmd === "inspect") {
      const source = makeSourceFromMsg(msg);
      const info = await inspectSource(source);
      self.postMessage({ type: "result", data: info });
      return;
    }

    if (msg.cmd === "encode") {
      const source = makeSourceFromMsg(msg);
      const preferOpfs = source.size > 16 * 1024 * 1024;
      sink = await createTempSink(preferOpfs);

      const res = await encodeStream({
        source,
        sink,
        filename: msg.filename,
        declaredMime: msg.declaredMime || null,
        chunkSize: msg.chunkSize || 256 * 1024,
        compress: msg.compress !== false,
        compressionStrategy: msg.compressionStrategy || "auto",
        password: msg.password || null,
        enableEcc: Boolean(msg.enableEcc),
        visualProfile: msg.visualProfile || "standard",
        signal: controller.signal,
        onProgress: (done, total, stage) => {
          const pct = total > 0 ? Math.round((done / total) * 100) : 100;
          self.postMessage({ type: "progress", percent: pct, done, total, stage });
        },
      });

      const nxcBlob = await sink.toFile("application/octet-stream");
      const outBytes = nxcBlob.size <= 32 * 1024 * 1024
        ? new Uint8Array(await nxcBlob.arrayBuffer())
        : null;
      await sink.cleanup();
      sink = null;

      const transfer = outBytes ? [outBytes.buffer] : [];
      self.postMessage(
        {
          type: "result",
          data: {
            ...res,
            temp_sink: preferOpfs ? "opfs_cleaned" : "memory",
            nxc_blob: outBytes ? null : nxcBlob,
            nxc_buffer: outBytes ? outBytes.buffer : null,
          },
        },
        transfer
      );
      return;
    }

    if (msg.cmd === "decode") {
      const source = makeSourceFromMsg(msg);
      const preferOpfs = source.size > 16 * 1024 * 1024;
      sink = await createTempSink(preferOpfs);

      const res = await decodeStream({
        source,
        sink,
        password: msg.password || null,
        signal: controller.signal,
        onProgress: (done, total, stage) => {
          const pct = total > 0 ? Math.round((done / total) * 100) : 100;
          self.postMessage({ type: "progress", percent: pct, done, total, stage });
        },
      });

      const recBlob = await sink.toFile(res.info.mime_type || "application/octet-stream");
      const outBytes = recBlob.size <= 32 * 1024 * 1024
        ? new Uint8Array(await recBlob.arrayBuffer())
        : null;
      await sink.cleanup();
      sink = null;

      const transfer = outBytes ? [outBytes.buffer] : [];
      self.postMessage(
        {
          type: "result",
          data: {
            ...res,
            file_blob: outBytes ? null : recBlob,
            file_buffer: outBytes ? outBytes.buffer : null,
          },
        },
        transfer
      );
      return;
    }

    throw new Error(`Unknown worker command: ${msg.cmd}`);
  } catch (err) {
    if (sink) await sink.cleanup();
    const cancelled = err && (err.name === "EncodingCancelledError" || err.name === "DecodingCancelledError");
    self.postMessage({
      type: cancelled ? "cancelled" : "error",
      message: err ? err.message : String(err),
    });
  } finally {
    if (activeController === controller) activeController = null;
  }
};
