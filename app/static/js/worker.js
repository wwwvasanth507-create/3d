/* NEXCODE v0.2 — Client-Side Web Worker Encoder & Decoder
   Processes files 100% locally in the user's browser so original files NEVER leave the device!

   Format compatibility:
   - Encodes NXC v2 binary containers (`none` or RFC 1950 `zlib` via native CompressionStream("deflate"))
   - Decodes NXC v1 & v2 binary containers (`none` or `zlib` via native DecompressionStream("deflate"))
   - Verifies exact IEEE CRC-32 + SHA-256 before returning recovered bytes.

   For Zstandard (`zstd`), LZMA, AES-256-GCM (`scrypt`), Reed-Solomon ECC, or OpenCV visual
   matrix scanning, the UI delegates to the stateless zero-storage API (which deletes temp files immediately). */

const NXC_MAGIC_V1 = [0x4e, 0x58, 0x43, 0x01, 0x0d, 0x0a, 0x1a, 0x0a];
const NXC_MAGIC_V2 = [0x4e, 0x58, 0x43, 0x02, 0x0d, 0x0a, 0x1a, 0x0a];
const CHUNK_MAGIC = [0x4e, 0x43, 0x4b, 0x31];
const FOOTER_MAGIC = [0x4e, 0x58, 0x43, 0x45, 0x4f, 0x46, 0x01, 0x0a];
const FOOTER_END = [0x4e, 0x58, 0x43, 0x21];

const COMP_NONE = 0;
const COMP_ZLIB = 1;
const FLAG_COMPRESSED = 0x0001;
const FLAG_ENCRYPTED = 0x0002;
const FLAG_SEGMENTED = 0x0004;
const CHUNK_FLAG_COMPRESSED = 0x01;
const CHUNK_FLAG_ENCRYPTED = 0x02;
const CHUNK_FLAG_ECC = 0x04;

// IEEE CRC-32 lookup table
const CRC_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i++) {
  let c = i;
  for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
  CRC_TABLE[i] = c >>> 0;
}

function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function concatBytes(parts) {
  let total = 0;
  for (const p of parts) total += p.length;
  const out = new Uint8Array(total);
  let off = 0;
  for (const p of parts) {
    out.set(p, off);
    off += p.length;
  }
  return out;
}

function bytesEqual(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

function hex(bytes) {
  return Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function formatCodeId(idBytes) {
  const h = hex(idBytes).toUpperCase();
  return `NXC-${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

function sanitizeFilename(name) {
  if (!name) return "recovered_file";
  const cleaned = String(name).replace(/[\x00-\x1f\x7f]/g, "").replace(/\\/g, "/").split("/").pop().trim();
  const safe = cleaned.replace(/^\.+/, "").replace(/[^A-Za-z0-9._()\- ]+/g, "_").trim();
  return safe || "recovered_file";
}

function detectMimeAndCategory(name, head) {
  const starts = (arr) => head.length >= arr.length && arr.every((v, i) => head[i] === v);
  const ascii = (off, s) => head.length >= off + s.length && s.split("").every((ch, i) => head[off + i] === ch.charCodeAt(0));

  if (ascii(0, "%PDF-")) return { mime: "application/pdf", category: "semi_compressed" };
  if (starts([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return { mime: "image/png", category: "already_compressed" };
  if (starts([0xff, 0xd8, 0xff])) return { mime: "image/jpeg", category: "already_compressed" };
  if (ascii(0, "RIFF") && ascii(8, "WEBP")) return { mime: "image/webp", category: "already_compressed" };
  if (ascii(0, "GIF87a") || ascii(0, "GIF89a")) return { mime: "image/gif", category: "already_compressed" };
  if (ascii(4, "ftyp")) return { mime: ascii(8, "qt  ") ? "video/quicktime" : "video/mp4", category: "already_compressed" };
  if (starts([0x1a, 0x45, 0xdf, 0xa3])) return { mime: "video/x-matroska", category: "already_compressed" };
  if (ascii(0, "RIFF") && ascii(8, "AVI ")) return { mime: "video/x-msvideo", category: "already_compressed" };
  if (ascii(0, "ID3") || (head[0] === 0xff && (head[1] === 0xfb || head[1] === 0xf3))) return { mime: "audio/mpeg", category: "already_compressed" };
  if (ascii(0, "fLaC")) return { mime: "audio/flac", category: "already_compressed" };
  if (ascii(0, "RIFF") && ascii(8, "WAVE")) return { mime: "audio/wav", category: "semi_compressed" };
  if (starts([0x50, 0x4b, 0x03, 0x04])) {
    const lower = name.toLowerCase();
    if (lower.endsWith(".docx")) return { mime: "application/vnd.openxmlformats-officedocument.wordprocessingml.document", category: "semi_compressed" };
    if (lower.endsWith(".xlsx")) return { mime: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", category: "semi_compressed" };
    if (lower.endsWith(".pptx")) return { mime: "application/vnd.openxmlformats-officedocument.presentationml.presentation", category: "semi_compressed" };
    return { mime: "application/zip", category: "already_compressed" };
  }
  if (starts([0x52, 0x61, 0x72, 0x21, 0x1a, 0x07])) return { mime: "application/vnd.rar", category: "already_compressed" };
  if (starts([0x37, 0x7a, 0xbc, 0xaf, 0x27, 0x1c])) return { mime: "application/x-7z-compressed", category: "already_compressed" };
  if (starts([0x1f, 0x8b])) return { mime: "application/gzip", category: "already_compressed" };
  if (starts([0x28, 0xb5, 0x2f, 0xfd])) return { mime: "application/zstd", category: "already_compressed" };

  const lower = name.toLowerCase();
  if (lower.endsWith(".txt")) return { mime: "text/plain", category: "compressible" };
  if (lower.endsWith(".csv")) return { mime: "text/csv", category: "compressible" };
  if (lower.endsWith(".json")) return { mime: "application/json", category: "compressible" };
  return { mime: "application/octet-stream", category: "compressible" };
}

async function zlibCompress(chunk) {
  const cs = new CompressionStream("deflate");
  const writer = cs.writable.getWriter();
  writer.write(chunk);
  writer.close();
  const ab = await new Response(cs.readable).arrayBuffer();
  return new Uint8Array(ab);
}

async function zlibDecompress(chunk) {
  const ds = new DecompressionStream("deflate");
  const writer = ds.writable.getWriter();
  writer.write(chunk);
  writer.close();
  const ab = await new Response(ds.readable).arrayBuffer();
  return new Uint8Array(ab);
}

function writeU64(view, offset, value) {
  const big = BigInt(value);
  view.setBigUint64(offset, big, false);
}

function readU64(view, offset) {
  return Number(view.getBigUint64(offset, false));
}

async function encodeLocal(msg) {
  const t0 = performance.now();
  const { fileBuffer, filename, declaredMime, compress, chunkSize, visualProfile } = msg;
  const raw = new Uint8Array(fileBuffer);
  const originalSize = raw.length;
  const safeName = sanitizeFilename(filename);

  const sniff = detectMimeAndCategory(safeName, raw.subarray(0, 64));
  const mimeType = sniff.mime !== "application/octet-stream" ? sniff.mime : (declaredMime || sniff.mime);
  const canZlib = typeof CompressionStream === "function";

  // Select algorithm locally on bounded sample (first chunk <= 256 KiB)
  let selectedAlg = COMP_NONE;
  let algName = "none";
  let compReason = "Compression disabled or unavailable in browser.";
  const tested = { none: Math.min(originalSize, 262144) };

  if (compress && originalSize > 0 && canZlib) {
    const sample = raw.subarray(0, Math.min(originalSize, 262144));
    if (sniff.category === "already_compressed") {
      const probe = await zlibCompress(sample);
      tested.zlib = probe.length;
      if (probe.length < Math.floor(sample.length * 0.98)) {
        selectedAlg = COMP_ZLIB;
        algName = "zlib";
        compReason = "Browser zlib probe found meaningful savings inside container.";
      } else {
        compReason = `Already-compressed format (${mimeType}); zlib yielded no meaningful reduction. Preserved losslessly.`;
      }
    } else {
      const cand = await zlibCompress(sample);
      tested.zlib = cand.length;
      if (cand.length < sample.length) {
        selectedAlg = COMP_ZLIB;
        algName = "zlib";
        const pct = ((1 - cand.length / sample.length) * 100).toFixed(1);
        compReason = `Selected zlib locally in browser (${pct}% sample reduction).`;
      } else {
        compReason = "zlib output was not smaller than raw sample. Preserved losslessly.";
      }
    }
  } else if (originalSize === 0) {
    compReason = "Empty file (0 bytes).";
  }

  // UUIDv4 code ID
  const codeIdBytes = new Uint8Array(16);
  crypto.getRandomValues(codeIdBytes);
  codeIdBytes[6] = (codeIdBytes[6] & 0x0f) | 0x40;
  codeIdBytes[8] = (codeIdBytes[8] & 0x3f) | 0x80;
  const codeIdStr = formatCodeId(codeIdBytes);

  const createdAt = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const mode = originalSize <= 2048 ? "SINGLE" : "SEGMENTED";
  const chunkCount = originalSize === 0 ? 0 : Math.ceil(originalSize / chunkSize);

  const profileMap = { compact: [64, 10], standard: [96, 8], dense: [128, 6], ultra: [160, 5] };
  const [gridSize, modulePx] = profileMap[visualProfile] || [96, 8];

  const metaObj = {
    app_version: "0.2",
    compression: algName,
    created_at: createdAt,
    encryption: null,
    filename: safeName,
    mime_type: mimeType,
    mode,
    visual_profile: { grid_size: gridSize, module_px: modulePx, name: visualProfile || "standard" },
  };
  const metaJson = JSON.stringify(metaObj, Object.keys(metaObj).sort());
  const metaBytes = new TextEncoder().encode(metaJson);

  // Compute original SHA-256 natively
  const origDigestBuf = await crypto.subtle.digest("SHA-256", raw);
  const origDigest = new Uint8Array(origDigestBuf);

  // Build chunk records
  const parts = [];
  let compressedPayloadSize = 0;
  let compressedChunks = 0;

  for (let idx = 0; idx < chunkCount; idx++) {
    const start = idx * chunkSize;
    const end = Math.min(originalSize, start + chunkSize);
    const chunk = raw.subarray(start, end);
    let payload = chunk;
    let cFlags = 0;

    if (selectedAlg === COMP_ZLIB && chunk.length > 0) {
      const candidate = await zlibCompress(chunk);
      if (candidate.length < chunk.length) {
        payload = candidate;
        cFlags |= CHUNK_FLAG_COMPRESSED;
        compressedChunks += 1;
      }
    }
    compressedPayloadSize += payload.length;

    const ch = new Uint8Array(24);
    const chView = new DataView(ch.buffer);
    ch.set(CHUNK_MAGIC, 0);
    writeU64(chView, 4, idx);
    chView.setUint32(12, chunk.length, false);
    chView.setUint32(16, payload.length, false);
    ch[20] = cFlags;
    // bytes 21..23 reserved 0

    const chAndPayload = concatBytes([ch, payload]);
    const cCrc = new Uint8Array(4);
    new DataView(cCrc.buffer).setUint32(0, crc32(chAndPayload), false);
    parts.push(ch, payload, cCrc);

    self.postMessage({ type: "progress", percent: Math.round(((idx + 1) / Math.max(1, chunkCount)) * 90), label: `Encoding chunk ${idx + 1}/${chunkCount} locally…` });
  }

  const effectiveAlg = compressedChunks > 0 ? selectedAlg : COMP_NONE;
  const effectiveAlgName = compressedChunks > 0 ? algName : "none";
  let hdrFlags = 0;
  if (effectiveAlg !== COMP_NONE) hdrFlags |= FLAG_COMPRESSED;
  if (mode === "SEGMENTED") hdrFlags |= FLAG_SEGMENTED;

  const header = new Uint8Array(64);
  const hv = new DataView(header.buffer);
  header.set(NXC_MAGIC_V2, 0);
  hv.setUint16(8, 2, false);
  hv.setUint16(10, hdrFlags, false);
  header.set(codeIdBytes, 12);
  hv.setUint32(28, chunkSize, false);
  hv.setUint16(32, 0, false); // ECC bytes
  header[34] = effectiveAlg;
  header[35] = 0;
  writeU64(hv, 36, originalSize);
  writeU64(hv, 44, chunkCount);
  hv.setUint32(52, metaBytes.length, false);
  hv.setUint32(56, crc32(header.subarray(0, 56)), false);
  hv.setUint32(60, crc32(metaBytes), false);

  const footer = new Uint8Array(64);
  const fv = new DataView(footer.buffer);
  footer.set(FOOTER_MAGIC, 0);
  footer.set(origDigest, 8);
  writeU64(fv, 40, originalSize);
  writeU64(fv, 48, chunkCount);
  fv.setUint32(56, crc32(footer.subarray(0, 56)), false);
  footer.set(FOOTER_END, 60);

  const container = concatBytes([header, metaBytes, ...parts, footer]);
  const contDigestBuf = await crypto.subtle.digest("SHA-256", container);
  const elapsed = performance.now() - t0;

  const payloadPct = originalSize > 0 ? Number(((1 - compressedPayloadSize / originalSize) * 100).toFixed(2)) : 0;
  const contPct = originalSize > 0 ? Number(((1 - container.length / originalSize) * 100).toFixed(2)) : 0;

  self.postMessage(
    {
      type: "result",
      data: {
        code_id: codeIdStr,
        format_version: 2,
        filename: safeName,
        mime_type: mimeType,
        content_category: sniff.category,
        original_size: originalSize,
        compressed_payload_size: compressedPayloadSize,
        container_size: container.length,
        compression_percentage: contPct,
        payload_compression_percentage: payloadPct,
        encoding_overhead_bytes: container.length - compressedPayloadSize,
        is_smaller_than_original: container.length < originalSize,
        processing_time_ms: Number(elapsed.toFixed(2)),
        compression_alg: effectiveAlgName,
        compression_reason: compReason,
        candidates_tested: tested,
        compressed: compressedChunks > 0,
        compressed_chunks: compressedChunks,
        chunk_count: chunkCount,
        original_sha256: hex(origDigest),
        container_sha256: hex(new Uint8Array(contDigestBuf)),
        encrypted: false,
        ecc_enabled: false,
        mode,
        visual_profile: visualProfile || "standard",
        total_tiles: 0,
        tiles_generated: false,
        created_at: createdAt,
        processing_location: "browser_worker",
        server_storage: "never_uploaded",
        nxc_buffer: container.buffer,
      },
    },
    [container.buffer]
  );
}

async function decodeLocal(msg) {
  const t0 = performance.now();
  const data = new Uint8Array(msg.nxcBuffer);
  if (data.length < 128) throw new Error("NEXCODE container is too small or truncated.");

  const dv = new DataView(data.buffer, data.byteOffset, data.byteLength);
  const magic = Array.from(data.subarray(0, 8));
  const version = dv.getUint16(8, false);
  const isV1 = bytesEqual(magic, NXC_MAGIC_V1) && version === 1;
  const isV2 = bytesEqual(magic, NXC_MAGIC_V2) && version === 2;
  if (!isV1 && !isV2) {
    throw new Error(`Unsupported or invalid NEXCODE header (version=${version}).`);
  }
  if (dv.getUint32(56, false) !== crc32(data.subarray(0, 56))) {
    throw new Error("Header CRC-32 mismatch. Container header is corrupted.");
  }

  const flags = dv.getUint16(10, false);
  if (flags & FLAG_ENCRYPTED) {
    throw new Error("NEEDS_API_ENCRYPTED");
  }
  const eccParity = dv.getUint16(32, false);
  if (eccParity > 0) {
    throw new Error("NEEDS_API_ECC");
  }
  const compAlg = isV1 ? ((flags & FLAG_COMPRESSED) ? COMP_ZLIB : COMP_NONE) : data[34];
  if (compAlg !== COMP_NONE && compAlg !== COMP_ZLIB) {
    throw new Error("NEEDS_API_COMPRESSION");
  }

  const codeId = formatCodeId(data.subarray(12, 28));
  const originalSize = readU64(dv, 36);
  const chunkCount = readU64(dv, 44);
  const metaLen = dv.getUint32(52, false);
  const metaCrc = dv.getUint32(60, false);

  let pos = 64;
  if (pos + metaLen > data.length) throw new Error("Truncated metadata block.");
  const metaBytes = data.subarray(pos, pos + metaLen);
  if (crc32(metaBytes) !== metaCrc) throw new Error("Metadata CRC-32 mismatch.");
  const meta = JSON.parse(new TextDecoder().decode(metaBytes));
  pos += metaLen;

  const outChunks = [];
  let bytesWritten = 0;

  for (let i = 0; i < chunkCount; i++) {
    if (pos + 24 > data.length) throw new Error(`Truncated chunk header at index ${i}.`);
    const ch = data.subarray(pos, pos + 24);
    const chv = new DataView(ch.buffer, ch.byteOffset, 24);
    if (!bytesEqual(Array.from(ch.subarray(0, 4)), CHUNK_MAGIC)) throw new Error(`Bad chunk magic at ${i}.`);
    const idx = readU64(chv, 4);
    if (idx !== i) throw new Error(`Chunk order mismatch: expected ${i}, got ${idx}.`);
    const rawLen = chv.getUint32(12, false);
    const storedLen = chv.getUint32(16, false);
    const cFlags = ch[20];
    if (cFlags & CHUNK_FLAG_ENCRYPTED) throw new Error("NEEDS_API_ENCRYPTED");
    if (cFlags & CHUNK_FLAG_ECC) throw new Error("NEEDS_API_ECC");
    pos += 24;

    if (pos + storedLen + 4 > data.length) throw new Error(`Truncated chunk payload at ${i}.`);
    let payload = data.subarray(pos, pos + storedLen);
    pos += storedLen;
    const storedCrc = dv.getUint32(pos, false);
    pos += 4;
    if (crc32(concatBytes([ch, payload])) !== storedCrc) {
      throw new Error(`Chunk ${i} CRC-32 mismatch (corrupted container).`);
    }

    if (cFlags & CHUNK_FLAG_COMPRESSED) {
      payload = await zlibDecompress(payload);
    }
    if (payload.length !== rawLen) {
      throw new Error(`Chunk ${i} length mismatch: got ${payload.length}, expected ${rawLen}.`);
    }
    outChunks.push(payload);
    bytesWritten += payload.length;
  }

  if (pos + 64 !== data.length) {
    throw new Error("Missing EOF footer or unexpected trailing bytes.");
  }
  const footer = data.subarray(pos, pos + 64);
  const fv = new DataView(footer.buffer, footer.byteOffset, 64);
  if (!bytesEqual(Array.from(footer.subarray(0, 8)), FOOTER_MAGIC) ||
      !bytesEqual(Array.from(footer.subarray(60, 64)), FOOTER_END)) {
    throw new Error("Invalid or missing EOF footer.");
  }
  if (fv.getUint32(56, false) !== crc32(footer.subarray(0, 56))) {
    throw new Error("Footer CRC-32 mismatch.");
  }
  const expectedSha = footer.subarray(8, 40);
  const recovered = concatBytes(outChunks);
  if (bytesWritten !== originalSize || recovered.length !== readU64(fv, 40)) {
    throw new Error("Decoded byte count mismatch.");
  }
  const actualSha = new Uint8Array(await crypto.subtle.digest("SHA-256", recovered));
  if (!bytesEqual(actualSha, expectedSha)) {
    throw new Error("SHA-256 verification failed! Container data is corrupted.");
  }

  const safeName = sanitizeFilename(meta.filename);
  const blockedExt = /\.(html|htm|xhtml|svg|xml|js|mjs|css|exe|dll|bat|cmd|ps1|sh|py|jar|msi)$/i.test(safeName);
  const allowedMimes = new Set([
    "text/plain", "text/csv", "application/json",
    "image/png", "image/jpeg", "image/webp", "image/gif",
    "application/pdf", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/flac", "audio/ogg",
    "video/mp4", "video/webm", "video/quicktime",
  ]);
  const previewable = !blockedExt && allowedMimes.has(meta.mime_type);
  const elapsed = performance.now() - t0;

  self.postMessage(
    {
      type: "result",
      data: {
        status: "verified",
        format_version: version,
        mode: meta.mode,
        created_at: meta.created_at,
        compression_alg: compAlg === COMP_ZLIB ? "zlib" : "none",
        compressed: compAlg !== COMP_NONE,
        encrypted: false,
        ecc_enabled: false,
        processing_time_ms: Number(elapsed.toFixed(2)),
        processing_location: "browser_worker",
        server_storage: "never_uploaded",
        recovered: {
          code_id: codeId,
          filename: safeName,
          mime_type: meta.mime_type,
          size: recovered.length,
          sha256: hex(actualSha),
          verified: true,
          corrected_symbols: 0,
          previewable,
          file_buffer: recovered.buffer,
        },
      },
    },
    [recovered.buffer]
  );
}

self.onmessage = async (ev) => {
  try {
    if (ev.data.cmd === "encode") await encodeLocal(ev.data);
    else if (ev.data.cmd === "decode") await decodeLocal(ev.data);
  } catch (err) {
    self.postMessage({ type: "error", message: err.message || String(err) });
  }
};
