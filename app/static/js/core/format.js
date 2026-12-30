/**
 * NXC v1 / v2 Binary Container Framing — exact mirror of nexcode/format.py
 * Fixed 64-byte Header | Canonical Metadata UTF-8 JSON | Chunks | 64-byte EOF Footer
 */

import {
  CHUNK_HEADER_SIZE,
  CHUNK_MAGIC,
  COMP_ID_TO_NAME,
  COMP_NONE,
  COMP_ZLIB,
  FLAG_COMPRESSED,
  FOOTER_END_MAGIC,
  FOOTER_MAGIC,
  FOOTER_SIZE,
  HEADER_SIZE,
  MAX_METADATA_BYTES,
  NXC_FORMAT_VERSION,
  NXC_FORMAT_VERSION_V1,
  NXC_MAGIC,
  NXC_MAGIC_V1,
} from "./constants.js";
import { bytesEqual, bytesToHex, concatBytes, crc32, hexToBytes } from "./hash.js";
import { validateMetadata } from "./security.js";

export class FormatError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "FormatError";
  }
}

export class UnsupportedVersionError extends FormatError {
  constructor(msg) {
    super(msg);
    this.name = "UnsupportedVersionError";
  }
}

export function formatCodeId(idBytes) {
  const h = bytesToHex(idBytes).toUpperCase();
  return `NXC-${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

export function parseCodeId(codeIdStr) {
  const raw = String(codeIdStr).trim().toUpperCase().replace(/^NXC-/, "").replace(/-/g, "");
  if (!/^[0-9A-F]{32}$/.test(raw)) throw new FormatError(`Invalid NEXCODE ID: ${codeIdStr}`);
  return hexToBytes(raw);
}

export function randomCodeIdBytes() {
  const id = new Uint8Array(16);
  globalThis.crypto.getRandomValues(id);
  id[6] = (id[6] & 0x0f) | 0x40; // UUIDv4
  id[8] = (id[8] & 0x3f) | 0x80;
  return id;
}

export function serializeMetadata(meta) {
  const validated = validateMetadata({ ...meta });
  // Canonical sorted keys (matching Python json.dumps(sort_keys=True, separators=(',', ':')))
  const ordered = {};
  for (const key of Object.keys(validated).sort()) ordered[key] = validated[key];
  const raw = new TextEncoder().encode(JSON.stringify(ordered));
  if (raw.length > MAX_METADATA_BYTES) {
    throw new FormatError(`Metadata too large: ${raw.length} > ${MAX_METADATA_BYTES}`);
  }
  return raw;
}

export function packHeader({
  formatVersion = NXC_FORMAT_VERSION,
  flags,
  codeIdBytes,
  chunkSize,
  eccParityBytes = 0,
  compressionAlg = COMP_NONE,
  originalSize,
  chunkCount,
  metadataLen,
  metaCrc32,
}) {
  const buf = new Uint8Array(HEADER_SIZE);
  const dv = new DataView(buf.buffer);
  buf.set(formatVersion === NXC_FORMAT_VERSION ? NXC_MAGIC : NXC_MAGIC_V1, 0);
  dv.setUint16(8, formatVersion, false);
  dv.setUint16(10, flags, false);
  buf.set(codeIdBytes, 12);
  dv.setUint32(28, chunkSize, false);
  dv.setUint16(32, eccParityBytes, false);
  buf[34] = formatVersion >= 2 ? compressionAlg : 0;
  buf[35] = 0;
  dv.setBigUint64(36, BigInt(originalSize), false);
  dv.setBigUint64(44, BigInt(chunkCount), false);
  dv.setUint32(52, metadataLen, false);
  dv.setUint32(56, crc32(buf.subarray(0, 56)), false);
  dv.setUint32(60, metaCrc32 >>> 0, false);
  return buf;
}

export function parseHeader(rawHeader) {
  if (rawHeader.length !== HEADER_SIZE) {
    throw new FormatError(`Truncated NEXCODE header (${rawHeader.length} of ${HEADER_SIZE} bytes).`);
  }
  const dv = new DataView(rawHeader.buffer, rawHeader.byteOffset, HEADER_SIZE);
  const magic = rawHeader.subarray(0, 8);
  if (magic[0] !== 0x4e || magic[1] !== 0x58 || magic[2] !== 0x43) {
    throw new FormatError("Not a valid NEXCODE container (bad magic signature).");
  }
  const version = dv.getUint16(8, false);
  const isV1 = bytesEqual(magic, NXC_MAGIC_V1) && version === NXC_FORMAT_VERSION_V1;
  const isV2 = bytesEqual(magic, NXC_MAGIC) && version === NXC_FORMAT_VERSION;
  if (!isV1 && !isV2) {
    throw new UnsupportedVersionError(`Unsupported NEXCODE format version ${version} (supports v1 and v2).`);
  }
  const storedCrc = dv.getUint32(56, false);
  const expectedCrc = crc32(rawHeader.subarray(0, 56));
  if (storedCrc !== expectedCrc) {
    throw new FormatError(`Header CRC-32 mismatch (got 0x${storedCrc.toString(16)}, expected 0x${expectedCrc.toString(16)}).`);
  }
  if (rawHeader[35] !== 0) throw new FormatError("Unexpected non-zero reserved header field.");

  const flags = dv.getUint16(10, false);
  const compByte = rawHeader[34];
  let effectiveComp;
  if (isV1) {
    if (compByte !== 0) throw new FormatError("Unexpected non-zero reserved field in v1 header.");
    effectiveComp = (flags & FLAG_COMPRESSED) ? COMP_ZLIB : COMP_NONE;
  } else {
    if (!(compByte in COMP_ID_TO_NAME)) {
      throw new FormatError(`Unsupported compression algorithm ID ${compByte} in v2 header.`);
    }
    effectiveComp = compByte;
  }

  const chunkSize = dv.getUint32(28, false);
  const originalSize = Number(dv.getBigUint64(36, false));
  const chunkCount = Number(dv.getBigUint64(44, false));
  const metadataLen = dv.getUint32(52, false);
  if (chunkSize <= 0) throw new FormatError("Invalid chunk size in header.");
  if (metadataLen === 0 || metadataLen > MAX_METADATA_BYTES) {
    throw new FormatError(`Invalid metadata length: ${metadataLen}`);
  }
  if (originalSize === 0 && chunkCount !== 0) throw new FormatError("Inconsistent header: zero size with chunks.");
  if (originalSize > 0 && chunkCount === 0) throw new FormatError("Inconsistent header: non-zero size with zero chunks.");

  const codeIdBytes = rawHeader.slice(12, 28);
  return {
    formatVersion: version,
    flags,
    codeIdBytes,
    codeId: formatCodeId(codeIdBytes),
    chunkSize,
    eccParityBytes: dv.getUint16(32, false),
    compressionAlg: effectiveComp,
    compressionName: COMP_ID_TO_NAME[effectiveComp],
    originalSize,
    chunkCount,
    metadataLen,
    metaCrc32: dv.getUint32(60, false),
  };
}

export function parseMetadata(rawMeta, expectedCrc) {
  const actual = crc32(rawMeta);
  if (actual !== expectedCrc) {
    throw new FormatError("Metadata CRC-32 mismatch.");
  }
  let parsed;
  try {
    parsed = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(rawMeta));
  } catch (err) {
    throw new FormatError(`Metadata is not valid UTF-8 JSON: ${err.message}`);
  }
  return validateMetadata(parsed);
}

export function packChunkHeader(chunkIndex, rawLen, storedLen, chunkFlags) {
  const buf = new Uint8Array(CHUNK_HEADER_SIZE);
  const dv = new DataView(buf.buffer);
  buf.set(CHUNK_MAGIC, 0);
  dv.setBigUint64(4, BigInt(chunkIndex), false);
  dv.setUint32(12, rawLen, false);
  dv.setUint32(16, storedLen, false);
  buf[20] = chunkFlags & 0xff;
  return buf;
}

export function parseChunkHeader(raw) {
  if (raw.length !== CHUNK_HEADER_SIZE) throw new FormatError("Truncated chunk header.");
  if (!bytesEqual(raw.subarray(0, 4), CHUNK_MAGIC)) throw new FormatError("Invalid chunk magic.");
  if (raw[21] !== 0 || raw[22] !== 0 || raw[23] !== 0) throw new FormatError("Invalid reserved bytes in chunk header.");
  const dv = new DataView(raw.buffer, raw.byteOffset, CHUNK_HEADER_SIZE);
  return {
    chunkIndex: Number(dv.getBigUint64(4, false)),
    rawLen: dv.getUint32(12, false),
    storedLen: dv.getUint32(16, false),
    chunkFlags: raw[20],
  };
}

export function packU32BE(val) {
  const b = new Uint8Array(4);
  new DataView(b.buffer).setUint32(0, val >>> 0, false);
  return b;
}

export function packFooter(originalSha256, originalSize, chunkCount) {
  const buf = new Uint8Array(FOOTER_SIZE);
  const dv = new DataView(buf.buffer);
  buf.set(FOOTER_MAGIC, 0);
  buf.set(originalSha256, 8);
  dv.setBigUint64(40, BigInt(originalSize), false);
  dv.setBigUint64(48, BigInt(chunkCount), false);
  dv.setUint32(56, crc32(buf.subarray(0, 56)), false);
  buf.set(FOOTER_END_MAGIC, 60);
  return buf;
}

export function parseFooter(raw) {
  if (raw.length !== FOOTER_SIZE) {
    throw new FormatError("Missing or truncated EOF footer (encoding may have been interrupted).");
  }
  if (!bytesEqual(raw.subarray(0, 8), FOOTER_MAGIC) || !bytesEqual(raw.subarray(60, 64), FOOTER_END_MAGIC)) {
    throw new FormatError("Corrupted EOF footer.");
  }
  const dv = new DataView(raw.buffer, raw.byteOffset, FOOTER_SIZE);
  if (dv.getUint32(56, false) !== crc32(raw.subarray(0, 56))) {
    throw new FormatError("Footer CRC-32 mismatch.");
  }
  return {
    originalSha256: raw.slice(8, 40),
    originalSize: Number(dv.getBigUint64(40, false)),
    chunkCount: Number(dv.getBigUint64(48, false)),
  };
}

export { concatBytes };
