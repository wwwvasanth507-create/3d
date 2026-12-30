/**
 * Streaming Chunked NXC v2 Encoder (Browser & Node.js compatible)
 * Processes files via abstract slice reader (`Blob.slice()` or `Uint8Array`)
 * and streaming sink writer (OPFS / FileSystemWritableFileStream / chunk list)
 * so huge files are NEVER loaded into RAM all at once.
 */

import { compressChunk, selectCompression } from "./compression.js";
import {
  APP_VERSION,
  CHUNK_FLAG_COMPRESSED,
  CHUNK_FLAG_ECC,
  CHUNK_FLAG_ENCRYPTED,
  COMP_NONE,
  DEFAULT_CHUNK_SIZE,
  DEFAULT_RS_PARITY,
  DEFAULT_VISUAL_PROFILE,
  FLAG_COMPRESSED,
  FLAG_ECC,
  FLAG_ENCRYPTED,
  FLAG_SEGMENTED,
  MAX_CHUNK_SIZE,
  MIN_CHUNK_SIZE,
  NXC_FORMAT_VERSION,
  VISUAL_PROFILES,
} from "./constants.js";
import { EncryptionContext } from "./crypto.js";
import { rsInterleavedEncode } from "./ecc.js";
import {
  formatCodeId,
  packChunkHeader,
  packFooter,
  packHeader,
  packU32BE,
  randomCodeIdBytes,
  serializeMetadata,
} from "./format.js";
import { Sha256, concatBytes, crc32 } from "./hash.js";
import { detectMimeType, sanitizeFilename } from "./security.js";

export class EncodingCancelledError extends Error {
  constructor(msg = "Encoding was cancelled before completion.") {
    super(msg);
    this.name = "EncodingCancelledError";
  }
}

export function createByteSource(bytes) {
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  return {
    size: arr.length,
    async readSlice(start, end) {
      return arr.subarray(start, end);
    },
  };
}

export function createBlobSource(blob) {
  return {
    size: blob.size,
    async readSlice(start, end) {
      const ab = await blob.slice(start, end).arrayBuffer();
      return new Uint8Array(ab);
    },
  };
}

export function createMemorySink() {
  const parts = [];
  let length = 0;
  return {
    async write(chunk) {
      const copy = chunk instanceof Uint8Array ? chunk : new Uint8Array(chunk);
      parts.push(copy);
      length += copy.length;
    },
    getSize() {
      return length;
    },
    toUint8Array() {
      return concatBytes(parts);
    },
    toBlob(mime = "application/octet-stream") {
      return new Blob(parts, { type: mime });
    },
  };
}

/**
 * Stream-encode any source into a self-contained NXC v2 container.
 */
export async function encodeStream({
  source,
  sink,
  filename,
  declaredMime = null,
  chunkSize = DEFAULT_CHUNK_SIZE,
  compress = true,
  compressionStrategy = "auto",
  password = null,
  enableEcc = false,
  eccParityBytes = DEFAULT_RS_PARITY,
  visualProfile = DEFAULT_VISUAL_PROFILE,
  codeIdBytes = null,
  onProgress = null,
  signal = null,
}) {
  const t0 = (typeof performance !== "undefined" ? performance.now() : Date.now());
  if (chunkSize < MIN_CHUNK_SIZE || chunkSize > MAX_CHUNK_SIZE) {
    throw new Error(`chunkSize must be between ${MIN_CHUNK_SIZE} and ${MAX_CHUNK_SIZE} bytes.`);
  }
  if (enableEcc && (eccParityBytes < 2 || eccParityBytes > 64 || eccParityBytes % 2 !== 0)) {
    throw new Error("eccParityBytes must be an even integer between 2 and 64.");
  }
  if (!(visualProfile in VISUAL_PROFILES)) {
    throw new Error(`Unknown visual profile: ${visualProfile}`);
  }

  const originalSize = source.size;
  if (originalSize < 0) throw new Error("source.size cannot be negative.");

  const safeName = sanitizeFilename(filename);
  const idBytes = codeIdBytes || randomCodeIdBytes();
  const codeId = formatCodeId(idBytes);
  const createdAt = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");

  // Peek first slice for magic-byte MIME sniffing and bounded-sample compression selection
  const firstEnd = Math.min(originalSize, chunkSize);
  const firstChunk = originalSize > 0 ? await source.readSlice(0, firstEnd) : new Uint8Array(0);
  const sniffedMime = detectMimeType(safeName, firstChunk.subarray(0, 64));
  const mimeType =
    sniffedMime !== "application/octet-stream"
      ? sniffedMime
      : (declaredMime && declaredMime.includes("/") ? declaredMime : sniffedMime);

  const chunkCount = originalSize === 0 ? 0 : Math.ceil(originalSize / chunkSize);

  const effStrategy = compress ? compressionStrategy : "none";
  const choice = await selectCompression(
    firstChunk.subarray(0, Math.min(firstChunk.length, 256 * 1024)),
    mimeType,
    originalSize,
    effStrategy
  );
  const selectedAlgId = choice.algId;
  const selectedAlgName = choice.algName;

  const encCtx = password ? await EncryptionContext.create(password) : null;
  const mode = originalSize <= 2048 ? "SINGLE" : "SEGMENTED";

  let hdrFlags = 0;
  if (selectedAlgId !== COMP_NONE) hdrFlags |= FLAG_COMPRESSED;
  if (encCtx) hdrFlags |= FLAG_ENCRYPTED;
  if (mode === "SEGMENTED") hdrFlags |= FLAG_SEGMENTED;
  if (enableEcc) hdrFlags |= FLAG_ECC;

  const [gridSize, modulePx] = VISUAL_PROFILES[visualProfile];
  const meta = {
    filename: safeName,
    mime_type: mimeType,
    created_at: createdAt,
    mode,
    app_version: APP_VERSION,
    compression: selectedAlgName,
    encryption: encCtx ? encCtx.toDescriptor() : null,
    visual_profile: { name: visualProfile, grid_size: gridSize, module_px: modulePx },
  };
  const metaBytes = serializeMetadata(meta);

  const headerBytes = packHeader({
    formatVersion: NXC_FORMAT_VERSION,
    flags: hdrFlags,
    codeIdBytes: idBytes,
    chunkSize,
    eccParityBytes: enableEcc ? eccParityBytes : 0,
    compressionAlg: selectedAlgId,
    originalSize,
    chunkCount,
    metadataLen: metaBytes.length,
    metaCrc32: crc32(metaBytes),
  });

  const origHasher = new Sha256();
  const contHasher = new Sha256();
  let containerSize = 0;
  let compressedPayloadSize = 0;
  let compressedChunks = 0;
  let bytesRead = 0;

  async function emit(bytes) {
    await sink.write(bytes);
    contHasher.update(bytes);
    containerSize += bytes.length;
  }

  await emit(headerBytes);
  await emit(metaBytes);

  if (onProgress) onProgress(0, originalSize, "encoding");

  for (let idx = 0; idx < chunkCount; idx++) {
    if (signal && signal.aborted) throw new EncodingCancelledError();
    const start = idx * chunkSize;
    const end = Math.min(originalSize, start + chunkSize);
    const rawChunk = idx === 0 ? firstChunk : await source.readSlice(start, end);
    if (rawChunk.length !== end - start) {
      throw new Error(`Unexpected short read at chunk ${idx}: got ${rawChunk.length}, expected ${end - start}.`);
    }

    origHasher.update(rawChunk);
    bytesRead += rawChunk.length;

    let chunkFlags = 0;
    let payload = rawChunk;

    if (selectedAlgId !== COMP_NONE && rawChunk.length > 0) {
      const candidate = await compressChunk(rawChunk, selectedAlgId);
      if (candidate.length < rawChunk.length) {
        payload = candidate;
        chunkFlags |= CHUNK_FLAG_COMPRESSED;
        compressedChunks += 1;
      }
    }

    compressedPayloadSize += payload.length;

    if (enableEcc && payload.length > 0) {
      chunkFlags |= CHUNK_FLAG_ECC;
    }

    if (encCtx) {
      chunkFlags |= CHUNK_FLAG_ENCRYPTED;
      payload = await encCtx.encryptChunk(payload, idBytes, idx, rawChunk.length, chunkFlags);
    }

    const ch = packChunkHeader(idx, rawChunk.length, payload.length, chunkFlags);
    const chAndPayload = concatBytes([ch, payload]);
    const cCrc = packU32BE(crc32(chAndPayload));

    await emit(ch);
    await emit(payload);
    await emit(cCrc);

    if (chunkFlags & CHUNK_FLAG_ECC) {
      const parity = rsInterleavedEncode(payload, eccParityBytes);
      await emit(parity);
    }

    if (onProgress) onProgress(bytesRead, originalSize, "encoding");
  }

  const origDigest = origHasher.digest();
  const footer = packFooter(origDigest, bytesRead, chunkCount);
  await emit(footer);

  const elapsedMs = (typeof performance !== "undefined" ? performance.now() : Date.now()) - t0;
  const payloadPct = originalSize > 0 ? Number(((1 - compressedPayloadSize / originalSize) * 100).toFixed(2)) : 0;
  const containerPct = originalSize > 0 ? Number(((1 - containerSize / originalSize) * 100).toFixed(2)) : 0;

  if (onProgress) onProgress(bytesRead, originalSize, "complete");

  return {
    code_id: codeId,
    format_version: NXC_FORMAT_VERSION,
    filename: safeName,
    mime_type: mimeType,
    content_category: choice.contentCategory,
    original_size: bytesRead,
    compressed_payload_size: compressedPayloadSize,
    container_size: containerSize,
    compression_percentage: containerPct,
    payload_compression_percentage: payloadPct,
    encoding_overhead_bytes: containerSize - compressedPayloadSize,
    is_smaller_than_original: containerSize < bytesRead,
    processing_time_ms: Number(elapsedMs.toFixed(2)),
    chunk_count: chunkCount,
    original_sha256: Array.from(origDigest).map((b) => b.toString(16).padStart(2, "0")).join(""),
    container_sha256: contHasher.hex(),
    compression_alg: compressedChunks > 0 ? selectedAlgName : "none",
    compression_reason: choice.reason,
    candidates_tested: choice.candidatesTested,
    compressed: compressedChunks > 0,
    compressed_chunks: compressedChunks,
    encrypted: Boolean(encCtx),
    ecc_enabled: Boolean(enableEcc),
    mode,
    visual_profile: visualProfile,
    created_at: createdAt,
    processing_location: "browser_client",
    server_storage: "zero_upload",
  };
}
