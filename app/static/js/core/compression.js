/**
 * Browser-Side Content-Aware Compression Engine (Zero third-party CDN dependencies)
 * Uses native Web Streams `CompressionStream("deflate")` / `DecompressionStream("deflate")`
 * (RFC 1950 zlib format — byte-for-byte compatible with Python zlib.compress/decompress).
 *
 * Automatically preserves already-compressed formats (JPG, PNG, WEBP, MP4, MKV, MP3, ZIP, RAR, 7Z)
 * losslessly when compression does not achieve meaningful savings.
 */

import { COMP_NONE, COMP_ZLIB } from "./constants.js";

const ALREADY_COMPRESSED_MIMES = new Set([
  "image/jpeg", "image/png", "image/webp", "image/gif",
  "video/mp4", "video/x-matroska", "video/x-msvideo", "video/quicktime", "video/webm",
  "audio/mpeg", "audio/mp3", "audio/flac", "audio/ogg",
  "application/zip", "application/vnd.rar", "application/x-7z-compressed",
  "application/gzip", "application/x-bzip2", "application/x-xz", "application/zstd",
]);

const SEMI_COMPRESSED_MIMES = new Set([
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  "audio/wav", "audio/x-wav",
]);

export function classifyContent(mimeType, head = new Uint8Array(0)) {
  if (
    (head.length >= 2 && head[0] === 0x1f && head[1] === 0x8b) ||
    (head.length >= 3 && head[0] === 0x42 && head[1] === 0x5a && head[2] === 0x68) ||
    (head.length >= 4 && head[0] === 0x28 && head[1] === 0xb5 && head[2] === 0x2f && head[3] === 0xfd)
  ) {
    return "already_compressed";
  }
  if (ALREADY_COMPRESSED_MIMES.has(mimeType)) return "already_compressed";
  if (SEMI_COMPRESSED_MIMES.has(mimeType)) return "semi_compressed";
  return "compressible";
}

export function isZlibSupported() {
  return typeof CompressionStream === "function" && typeof DecompressionStream === "function";
}

export async function zlibCompress(chunk) {
  if (!isZlibSupported()) throw new Error("Browser lacks CompressionStream('deflate') support.");
  const cs = new CompressionStream("deflate");
  const writer = cs.writable.getWriter();
  writer.write(chunk);
  writer.close();
  const ab = await new Response(cs.readable).arrayBuffer();
  return new Uint8Array(ab);
}

export async function zlibDecompress(chunk, maxLength = null) {
  if (!isZlibSupported()) throw new Error("Browser lacks DecompressionStream('deflate') support.");
  const ds = new DecompressionStream("deflate");
  const writer = ds.writable.getWriter();
  writer.write(chunk);
  writer.close();
  const ab = await new Response(ds.readable).arrayBuffer();
  const out = new Uint8Array(ab);
  if (maxLength !== null && out.length > maxLength) {
    throw new Error("Decompressed zlib chunk exceeds declared raw length.");
  }
  return out;
}

export async function compressChunk(chunk, algId) {
  if (algId === COMP_NONE || chunk.length === 0) return chunk;
  if (algId === COMP_ZLIB) return zlibCompress(chunk);
  throw new Error(`Unsupported browser compression algorithm ID: ${algId}`);
}

export async function decompressChunk(chunk, algId, maxLength) {
  if (algId === COMP_NONE) return chunk;
  if (algId === COMP_ZLIB) return zlibDecompress(chunk, maxLength);
  throw new Error(
    `Compression algorithm ID ${algId} (e.g. zstd/lzma) is not bundled in this zero-dependency static browser build. ` +
    `Decode this file offline using the Python CLI: python -m nexcode.cli decode input.nxc output`
  );
}

export async function selectCompression(sample, mimeType, originalSize, strategy = "auto") {
  const strat = String(strategy || "auto").trim().toLowerCase();
  const category = classifyContent(mimeType, sample.subarray(0, 64));
  const tested = { none: sample.length };

  if (originalSize === 0 || sample.length === 0 || strat === "none") {
    return {
      algId: COMP_NONE,
      algName: "none",
      contentCategory: category,
      reason: originalSize === 0 ? "Empty file (0 bytes)." : "Compression disabled by user.",
      candidatesTested: tested,
    };
  }

  if (!isZlibSupported()) {
    return {
      algId: COMP_NONE,
      algName: "none",
      contentCategory: category,
      reason: "Browser does not support CompressionStream('deflate'); stored losslessly raw.",
      candidatesTested: tested,
    };
  }

  if (strat !== "auto" && strat !== "zlib") {
    return {
      algId: COMP_NONE,
      algName: "none",
      contentCategory: category,
      reason: `${strat} is available in the offline Python CLI; browser uses native zlib/DEFLATE or lossless passthrough.`,
      candidatesTested: tested,
    };
  }

  const probe = await zlibCompress(sample);
  tested.zlib = probe.length;

  if (strat === "auto" && category === "already_compressed") {
    if (probe.length < Math.floor(sample.length * 0.98)) {
      return {
        algId: COMP_ZLIB,
        algName: "zlib",
        contentCategory: category,
        reason: "Already-compressed container held compressible bytes; selected DEFLATE (zlib).",
        candidatesTested: tested,
      };
    }
    return {
      algId: COMP_NONE,
      algName: "none",
      contentCategory: category,
      reason: `Already-compressed format (${mimeType}); DEFLATE yielded no meaningful reduction. Preserved losslessly.`,
      candidatesTested: tested,
    };
  }

  if (probe.length < sample.length) {
    const pct = ((1 - probe.length / sample.length) * 100).toFixed(1);
    return {
      algId: COMP_ZLIB,
      algName: "zlib",
      contentCategory: category,
      reason: `Selected DEFLATE (zlib) locally in browser (${pct}% sample reduction).`,
      candidatesTested: tested,
    };
  }

  return {
    algId: COMP_NONE,
    algName: "none",
    contentCategory: category,
    reason: "DEFLATE output was not smaller than raw sample. Preserved losslessly.",
    candidatesTested: tested,
  };
}
