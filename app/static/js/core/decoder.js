/**
 * Streaming Chunked NXC v1 / v2 Decoder & SHA-256 Verifier (Browser & Node.js compatible)
 * Validates version, CRCs, strict metadata schema, chunk order, lengths, optional
 * Reed-Solomon error repair, AES-256-GCM authentication, and authoritative EOF SHA-256.
 */

import { decompressChunk } from "./compression.js";
import {
  CHUNK_FLAG_COMPRESSED,
  CHUNK_FLAG_ECC,
  CHUNK_FLAG_ENCRYPTED,
  CHUNK_HEADER_SIZE,
  COMP_NONE,
  FLAG_ENCRYPTED,
  FOOTER_SIZE,
  HEADER_SIZE,
} from "./constants.js";
import { DecryptionError, EncryptionContext } from "./crypto.js";
import { ReedSolomonError, rsExpectedParityLen, rsInterleavedDecode } from "./ecc.js";
import {
  FormatError,
  parseChunkHeader,
  parseFooter,
  parseHeader,
  parseMetadata,
} from "./format.js";
import { Sha256, bytesEqual, bytesToHex, concatBytes, crc32 } from "./hash.js";
import { canPreviewInline } from "./security.js";

export class IntegrityError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "IntegrityError";
  }
}

export class DecodingCancelledError extends Error {
  constructor(msg = "Decoding was cancelled.") {
    super(msg);
    this.name = "DecodingCancelledError";
  }
}

class SliceCursor {
  constructor(source) {
    this.source = source;
    this.pos = 0;
  }

  async readExact(n, label) {
    if (this.pos + n > this.source.size) {
      const missing = this.pos + n - this.source.size;
      throw new FormatError(
        `Unexpected end of NEXCODE container while reading ${label} (missing ${missing} of ${n} bytes).`
      );
    }
    const data = await this.source.readSlice(this.pos, this.pos + n);
    if (data.length !== n) {
      throw new FormatError(`Short read while reading ${label}.`);
    }
    this.pos += n;
    return data;
  }

  remaining() {
    return this.source.size - this.pos;
  }
}

/**
 * Inspect only header + metadata of an NXC v1/v2 source without reading payload chunks.
 */
export async function inspectSource(source) {
  const cur = new SliceCursor(source);
  const rawHeader = await cur.readExact(HEADER_SIZE, "header");
  const header = parseHeader(rawHeader);
  const rawMeta = await cur.readExact(header.metadataLen, "metadata");
  const meta = parseMetadata(rawMeta, header.metaCrc32);
  return {
    code_id: header.codeId,
    format_version: header.formatVersion,
    filename: meta.filename,
    mime_type: meta.mime_type,
    original_size: header.originalSize,
    chunk_count: header.chunkCount,
    chunk_size: header.chunkSize,
    compressed: header.compressionAlg !== COMP_NONE,
    compression_alg: header.compressionName,
    encrypted: Boolean(header.flags & FLAG_ENCRYPTED),
    ecc_enabled: header.eccParityBytes > 0,
    ecc_parity_bytes: header.eccParityBytes,
    mode: meta.mode,
    created_at: meta.created_at,
    metadata: meta,
  };
}

/**
 * Stream-decode and verify an NXC v1/v2 container into `sink`.
 */
export async function decodeStream({
  source,
  sink,
  password = null,
  onProgress = null,
  signal = null,
}) {
  const t0 = (typeof performance !== "undefined" ? performance.now() : Date.now());
  const cur = new SliceCursor(source);

  const rawHeader = await cur.readExact(HEADER_SIZE, "header");
  const header = parseHeader(rawHeader);
  const rawMeta = await cur.readExact(header.metadataLen, "metadata");
  const meta = parseMetadata(rawMeta, header.metaCrc32);

  const info = {
    code_id: header.codeId,
    format_version: header.formatVersion,
    filename: meta.filename,
    mime_type: meta.mime_type,
    original_size: header.originalSize,
    chunk_count: header.chunkCount,
    chunk_size: header.chunkSize,
    compressed: header.compressionAlg !== COMP_NONE,
    compression_alg: header.compressionName,
    encrypted: Boolean(header.flags & FLAG_ENCRYPTED),
    ecc_enabled: header.eccParityBytes > 0,
    ecc_parity_bytes: header.eccParityBytes,
    mode: meta.mode,
    created_at: meta.created_at,
    previewable: canPreviewInline(meta.mime_type, meta.filename),
  };

  let encCtx = null;
  if (info.encrypted) {
    if (!meta.encryption) {
      throw new DecryptionError("Container flagged as encrypted but missing encryption descriptor.");
    }
    encCtx = await EncryptionContext.fromDescriptor(password || "", meta.encryption);
  }

  const hasher = new Sha256();
  let bytesWritten = 0;
  let totalCorrected = 0;

  if (onProgress) onProgress(0, header.originalSize, "decoding");

  for (let expectedIdx = 0; expectedIdx < header.chunkCount; expectedIdx++) {
    if (signal && signal.aborted) throw new DecodingCancelledError();

    const rawCh = await cur.readExact(CHUNK_HEADER_SIZE, `chunk ${expectedIdx} header`);
    const ch = parseChunkHeader(rawCh);
    if (ch.chunkIndex !== expectedIdx) {
      throw new FormatError(`Chunk ordering error: expected ${expectedIdx}, got ${ch.chunkIndex}.`);
    }
    if (ch.rawLen > header.chunkSize) {
      throw new FormatError(`Chunk ${expectedIdx} rawLen (${ch.rawLen}) exceeds chunkSize (${header.chunkSize}).`);
    }
    if (ch.storedLen > header.chunkSize + 65536) {
      throw new FormatError(`Chunk ${expectedIdx} storedLen (${ch.storedLen}) exceeds safety bound.`);
    }

    let payload = await cur.readExact(ch.storedLen, `chunk ${expectedIdx} payload`);
    const rawCrc = await cur.readExact(4, `chunk ${expectedIdx} CRC`);
    const storedCrc = new DataView(rawCrc.buffer, rawCrc.byteOffset, 4).getUint32(0, false);
    const computedCrc = crc32(concatBytes([rawCh, payload]));

    if (ch.chunkFlags & CHUNK_FLAG_ECC) {
      if (header.eccParityBytes <= 0) {
        throw new FormatError(`Chunk ${expectedIdx} claims ECC parity but header eccParityBytes=0.`);
      }
      const pLen = rsExpectedParityLen(payload.length, header.eccParityBytes);
      const parity = await cur.readExact(pLen, `chunk ${expectedIdx} ECC parity`);
      if (computedCrc !== storedCrc) {
        let repaired;
        try {
          repaired = rsInterleavedDecode(payload, parity, header.eccParityBytes);
        } catch (err) {
          throw new IntegrityError(
            `Chunk ${expectedIdx} is corrupted beyond Reed-Solomon recovery: ${err.message}`
          );
        }
        payload = repaired.data;
        totalCorrected += repaired.correctedSymbols;
        if (crc32(concatBytes([rawCh, payload])) !== storedCrc) {
          throw new IntegrityError(`Chunk ${expectedIdx} CRC still invalid after ECC attempt.`);
        }
      }
    } else if (computedCrc !== storedCrc) {
      throw new IntegrityError(`Chunk ${expectedIdx} CRC-32 mismatch (data damaged or tampered).`);
    }

    if (ch.chunkFlags & CHUNK_FLAG_ENCRYPTED) {
      if (!encCtx) {
        throw new DecryptionError(`Chunk ${expectedIdx} is encrypted, but header lacks encryption flag.`);
      }
      payload = await encCtx.decryptChunk(payload, header.codeIdBytes, ch.chunkIndex, ch.rawLen, ch.chunkFlags);
    } else if (encCtx) {
      throw new FormatError(`Chunk ${expectedIdx} is unencrypted inside an encrypted container.`);
    }

    let rawChunk;
    if (ch.chunkFlags & CHUNK_FLAG_COMPRESSED) {
      try {
        rawChunk = await decompressChunk(payload, header.compressionAlg, ch.rawLen);
      } catch (err) {
        throw new FormatError(`Chunk ${expectedIdx} decompression failed (${info.compression_alg}): ${err.message}`);
      }
    } else {
      rawChunk = payload;
    }

    if (rawChunk.length !== ch.rawLen) {
      throw new FormatError(
        `Chunk ${expectedIdx} plaintext length mismatch: got ${rawChunk.length}, expected ${ch.rawLen}.`
      );
    }

    hasher.update(rawChunk);
    await sink.write(rawChunk);
    bytesWritten += rawChunk.length;

    if (onProgress) onProgress(bytesWritten, header.originalSize, "decoding");
  }

  const rawFooter = await cur.readExact(FOOTER_SIZE, "EOF footer (encoding may have been interrupted)");
  const footer = parseFooter(rawFooter);
  if (cur.remaining() > 0) {
    throw new FormatError("Unexpected trailing data after NEXCODE EOF footer.");
  }

  if (footer.originalSize !== header.originalSize || bytesWritten !== footer.originalSize) {
    throw new IntegrityError(
      `Decoded byte count (${bytesWritten}) does not match container size (${header.originalSize}).`
    );
  }
  if (footer.chunkCount !== header.chunkCount) {
    throw new IntegrityError(`Footer chunk count (${footer.chunkCount}) != header (${header.chunkCount}).`);
  }

  const actualDigest = hasher.digest();
  if (!bytesEqual(actualDigest, footer.originalSha256)) {
    throw new IntegrityError(
      `SHA-256 verification failed! Expected ${bytesToHex(footer.originalSha256)}, got ${bytesToHex(actualDigest)}.`
    );
  }

  const elapsedMs = (typeof performance !== "undefined" ? performance.now() : Date.now()) - t0;
  if (onProgress) onProgress(bytesWritten, header.originalSize, "verified");

  return {
    status: "verified",
    info,
    original_sha256: bytesToHex(actualDigest),
    verified: true,
    bytes_written: bytesWritten,
    corrected_symbols: totalCorrected,
    processing_time_ms: Number(elapsedMs.toFixed(2)),
    processing_location: "browser_client",
    server_storage: "zero_upload",
  };
}
