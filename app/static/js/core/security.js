/**
 * Browser-side security guards: filename sanitization, magic-byte MIME sniffing,
 * metadata validation, and strict inline preview allowlist.
 * Mirror of nexcode/security.py.
 */

import { MAX_METADATA_BYTES } from "./constants.js";

const WINDOWS_RESERVED = new Set([
  "CON", "PRN", "AUX", "NUL",
  "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
  "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
]);

export const INLINE_PREVIEW_MIMES = new Set([
  "text/plain",
  "text/csv",
  "application/json",
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/gif",
  "application/pdf",
  "audio/mpeg",
  "audio/mp3",
  "audio/wav",
  "audio/x-wav",
  "audio/flac",
  "audio/ogg",
  "video/mp4",
  "video/webm",
  "video/quicktime",
]);

const BLOCKED_INLINE_EXTENSIONS = new Set([
  ".html", ".htm", ".xhtml", ".svg", ".xml", ".js", ".mjs", ".css",
  ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".py", ".jar", ".msi",
]);

const EXT_MIMES = {
  ".txt": "text/plain",
  ".csv": "text/csv",
  ".json": "application/json",
  ".pdf": "application/pdf",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".gif": "image/gif",
  ".mp4": "video/mp4",
  ".mkv": "video/x-matroska",
  ".avi": "video/x-msvideo",
  ".mov": "video/quicktime",
  ".webm": "video/webm",
  ".mp3": "audio/mpeg",
  ".wav": "audio/wav",
  ".flac": "audio/flac",
  ".zip": "application/zip",
  ".rar": "application/vnd.rar",
  ".7z": "application/x-7z-compressed",
  ".doc": "application/msword",
  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  ".exe": "application/vnd.microsoft.portable-executable",
};

export function sanitizeFilename(filename, fallback = "recovered_file") {
  if (!filename) return fallback;
  let cleaned = String(filename).replace(/[\x00-\x1f\x7f]/g, "").trim();
  cleaned = cleaned.replace(/\\/g, "/");
  cleaned = cleaned.split("/").pop().trim();
  if (!cleaned || cleaned === "." || cleaned === "..") return fallback;
  cleaned = cleaned.replace(/^[. ]+/, "");
  if (!cleaned) return fallback;
  cleaned = cleaned.replace(/[^A-Za-z0-9._()\- ]+/g, "_").replace(/_+/g, "_").replace(/^[ .]+|[ .]+$/g, "");
  if (!cleaned) return fallback;

  const dot = cleaned.lastIndexOf(".");
  let stem = dot > 0 ? cleaned.slice(0, dot) : cleaned;
  let ext = dot > 0 ? cleaned.slice(dot, dot + 24) : "";
  if (WINDOWS_RESERVED.has(stem.toUpperCase())) stem = `file_${stem}`;
  const maxStem = Math.max(1, 180 - ext.length);
  stem = stem.slice(0, maxStem).replace(/[ .]+$/g, "") || fallback;
  return `${stem}${ext}`;
}

function getExt(name) {
  const dot = String(name || "").lastIndexOf(".");
  return dot >= 0 ? String(name).slice(dot).toLowerCase() : "";
}

export function detectMimeType(filename, head = new Uint8Array(0)) {
  const starts = (arr) => head.length >= arr.length && arr.every((v, i) => head[i] === v);
  const ascii = (off, s) =>
    head.length >= off + s.length &&
    s.split("").every((ch, i) => head[off + i] === ch.charCodeAt(0));

  if (ascii(0, "%PDF-")) return "application/pdf";
  if (starts([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return "image/png";
  if (starts([0xff, 0xd8, 0xff])) return "image/jpeg";
  if (ascii(0, "RIFF") && ascii(8, "WEBP")) return "image/webp";
  if (ascii(0, "GIF87a") || ascii(0, "GIF89a")) return "image/gif";
  if (ascii(0, "fLaC")) return "audio/flac";
  if (ascii(0, "RIFF") && ascii(8, "WAVE")) return "audio/wav";
  if (ascii(0, "ID3") || (head.length >= 2 && head[0] === 0xff && [0xfb, 0xf3, 0xf2].includes(head[1]))) {
    return "audio/mpeg";
  }
  if (ascii(4, "ftyp")) return ascii(8, "qt  ") ? "video/quicktime" : "video/mp4";
  if (starts([0x1a, 0x45, 0xdf, 0xa3])) return "video/x-matroska";
  if (ascii(0, "RIFF") && ascii(8, "AVI ")) return "video/x-msvideo";
  if (starts([0x50, 0x4b, 0x03, 0x04]) || starts([0x50, 0x4b, 0x05, 0x06])) {
    return EXT_MIMES[getExt(filename)] || "application/zip";
  }
  if (starts([0x52, 0x61, 0x72, 0x21, 0x1a, 0x07])) return "application/vnd.rar";
  if (starts([0x37, 0x7a, 0xbc, 0xaf, 0x27, 0x1c])) return "application/x-7z-compressed";
  if (starts([0x4d, 0x5a])) return "application/vnd.microsoft.portable-executable";
  if (starts([0x7f, 0x45, 0x4c, 0x46])) return "application/x-elf";
  if (starts([0x1f, 0x8b])) return "application/gzip";
  if (starts([0x28, 0xb5, 0x2f, 0xfd])) return "application/zstd";

  const byExt = EXT_MIMES[getExt(filename)];
  if (byExt) return byExt;

  if (head.length > 0 && !head.includes(0)) {
    try {
      new TextDecoder("utf-8", { fatal: true }).decode(head);
      return "text/plain";
    } catch (_) {}
  }
  return "application/octet-stream";
}

export function canPreviewInline(mimeType, filename) {
  if (BLOCKED_INLINE_EXTENSIONS.has(getExt(filename))) return false;
  return INLINE_PREVIEW_MIMES.has(mimeType);
}

export function validateMetadata(meta) {
  if (!meta || typeof meta !== "object" || Array.isArray(meta)) {
    throw new Error("Container metadata must be a JSON object.");
  }
  for (const field of ["filename", "mime_type", "created_at", "mode"]) {
    if (!(field in meta)) throw new Error(`Container metadata missing field: ${field}`);
  }
  if (typeof meta.filename !== "string" || meta.filename.length > 512) {
    throw new Error("Invalid metadata filename.");
  }
  meta.filename = sanitizeFilename(meta.filename);
  if (typeof meta.mime_type !== "string" || !/^[A-Za-z0-9.+\-]+\/[A-Za-z0-9.+\-]+$/.test(meta.mime_type)) {
    throw new Error("Invalid metadata MIME type.");
  }
  if (meta.mode !== "SINGLE" && meta.mode !== "SEGMENTED") {
    throw new Error(`Invalid encoding mode: ${meta.mode}`);
  }
  if (typeof meta.created_at !== "string" || meta.created_at.length > 64) {
    throw new Error("Invalid created_at timestamp.");
  }
  if (meta.encryption !== null && meta.encryption !== undefined) {
    const enc = meta.encryption;
    if (typeof enc !== "object" || enc.alg !== "AES-256-GCM" || enc.kdf !== "scrypt") {
      throw new Error("Unsupported encryption parameters.");
    }
    if (typeof enc.salt_b64 !== "string" || typeof enc.base_nonce_b64 !== "string") {
      throw new Error("Missing encryption salt or base nonce.");
    }
  }
  const encoded = new TextEncoder().encode(JSON.stringify(meta));
  if (encoded.length > MAX_METADATA_BYTES) {
    throw new Error("Metadata exceeds maximum permitted size.");
  }
  return meta;
}
