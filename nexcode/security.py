"""Security utilities: filename sanitization, path traversal guards, metadata & MIME checks."""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from typing import Any

from .constants import MAX_METADATA_BYTES

# Windows reserved device stems (case-insensitive)
_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

# Safe characters retained in sanitized filenames
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._()\- ]+")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")

# Safe MIME types allowed for inline browser preview (never HTML/SVG/JS/executables!)
INLINE_PREVIEW_MIMES = {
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
}

TEXT_PREVIEW_MIMES = {"text/plain", "text/csv", "application/json"}

# Dangerous extensions that must NEVER be previewed inline regardless of declared MIME
BLOCKED_INLINE_EXTENSIONS = {
    ".html", ".htm", ".xhtml", ".svg", ".xml", ".js", ".mjs", ".css",
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".py", ".jar", ".msi",
}


class SecurityError(ValueError):
    """Raised when input violates security constraints."""


def sanitize_filename(filename: str | None, fallback: str = "recovered_file") -> str:
    """Return a safe single-component filename free of traversal and control chars."""
    if not filename:
        return fallback

    # Strip null bytes and control characters
    cleaned = _CTRL_RE.sub("", filename).strip()
    # Replace Windows separators and keep only basename
    cleaned = cleaned.replace("\\", "/")
    cleaned = cleaned.split("/")[-1].strip()

    # Reject dot-only names
    if cleaned in {"", ".", ".."}:
        return fallback

    # Remove leading dots/spaces to prevent hidden dotfiles
    cleaned = cleaned.lstrip(". ")
    if not cleaned:
        return fallback

    # Keep safe characters; collapse repeats
    cleaned = _SAFE_NAME_RE.sub("_", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned).strip(" .")
    if not cleaned:
        return fallback

    # Split stem and extension safely
    p = Path(cleaned)
    stem = p.stem or fallback
    suffix = p.suffix[:24] if p.suffix else ""

    if stem.upper() in _WINDOWS_RESERVED:
        stem = f"file_{stem}"

    # Cap total length to stay safe on all filesystems
    max_stem = max(1, 180 - len(suffix))
    stem = stem[:max_stem].rstrip(" .")
    if not stem:
        stem = fallback

    return f"{stem}{suffix}"


def safe_join(base_dir: Path, *parts: str) -> Path:
    """Join paths under base_dir and guarantee the resolved path stays inside base_dir."""
    base_resolved = base_dir.resolve()
    candidate = base_resolved.joinpath(*parts).resolve()
    if candidate != base_resolved and not candidate.is_relative_to(base_resolved):
        raise SecurityError(f"Path traversal blocked: {parts!r}")
    return candidate


def detect_mime_type(filename: str, head_bytes: bytes = b"") -> str:
    """Best-effort MIME detection using magic bytes first, then filename extension.

    Encoding never depends on MIME type — all files are treated as arbitrary binary.
    """
    if head_bytes.startswith(b"%PDF-"):
        return "application/pdf"
    if head_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(head_bytes) >= 12 and head_bytes[:4] == b"RIFF" and head_bytes[8:12] == b"WEBP":
        return "image/webp"
    if head_bytes.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if head_bytes.startswith(b"fLaC"):
        return "audio/flac"
    if len(head_bytes) >= 12 and head_bytes[:4] == b"RIFF" and head_bytes[8:12] == b"WAVE":
        return "audio/wav"
    if head_bytes.startswith(b"ID3") or head_bytes[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if len(head_bytes) >= 12 and head_bytes[4:8] == b"ftyp":
        brand = head_bytes[8:12]
        if brand in (b"qt  ",):
            return "video/quicktime"
        return "video/mp4"
    if head_bytes.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/x-matroska"
    if len(head_bytes) >= 12 and head_bytes[:4] == b"RIFF" and head_bytes[8:12] == b"AVI ":
        return "video/x-msvideo"
    if head_bytes.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        guessed, _ = mimetypes.guess_type(filename)
        if guessed:
            return guessed
        return "application/zip"
    if head_bytes.startswith(b"Rar!\x1a\x07"):
        return "application/vnd.rar"
    if head_bytes.startswith(b"7z\xbc\xaf\x27\x1c"):
        return "application/x-7z-compressed"
    if head_bytes.startswith(b"MZ"):
        return "application/vnd.microsoft.portable-executable"
    if head_bytes.startswith(b"\x7fELF"):
        return "application/x-elf"

    guessed, _ = mimetypes.guess_type(filename)
    if guessed:
        return guessed

    # Light text heuristic on sample bytes
    if head_bytes and b"\x00" not in head_bytes:
        try:
            head_bytes.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError:
            pass

    return "application/octet-stream"


def can_preview_inline(mime_type: str, filename: str) -> bool:
    """Return True only when the file type is safe to render inline in a browser."""
    ext = Path(filename).suffix.lower()
    if ext in BLOCKED_INLINE_EXTENSIONS:
        return False
    return mime_type in INLINE_PREVIEW_MIMES


def validate_metadata(meta: dict[str, Any]) -> dict[str, Any]:
    """Validate decoded container metadata strictly before trusting any field."""
    if not isinstance(meta, dict):
        raise SecurityError("Container metadata must be a JSON object.")

    required = {"filename", "mime_type", "created_at", "mode"}
    missing = required - set(meta.keys())
    if missing:
        raise SecurityError(f"Container metadata missing fields: {sorted(missing)}")

    # Validate raw fields
    raw_name = meta.get("filename")
    if not isinstance(raw_name, str) or len(raw_name) > 512:
        raise SecurityError("Invalid metadata filename.")
    meta["filename"] = sanitize_filename(raw_name)

    mime = meta.get("mime_type")
    if not isinstance(mime, str) or len(mime) > 128 or not re.match(r"^[A-Za-z0-9.+\-]+/[A-Za-z0-9.+\-]+$", mime):
        raise SecurityError("Invalid metadata MIME type.")

    mode = meta.get("mode")
    if mode not in {"SINGLE", "SEGMENTED"}:
        raise SecurityError(f"Invalid encoding mode: {mode!r}")

    created_at = meta.get("created_at")
    if not isinstance(created_at, str) or len(created_at) > 64:
        raise SecurityError("Invalid created_at timestamp.")

    # Bound optional encryption object
    enc = meta.get("encryption")
    if enc is not None:
        if not isinstance(enc, dict):
            raise SecurityError("Invalid encryption descriptor.")
        if enc.get("alg") != "AES-256-GCM" or enc.get("kdf") != "scrypt":
            raise SecurityError("Unsupported encryption parameters.")
        for key in ("salt_b64", "base_nonce_b64"):
            val = enc.get(key)
            if not isinstance(val, str) or len(val) > 128:
                raise SecurityError(f"Invalid encryption field: {key}")

    # Bound metadata total size sanity
    import json
    encoded = json.dumps(meta, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_METADATA_BYTES:
        raise SecurityError("Metadata exceeds maximum permitted size.")

    return meta


def validate_code_id(code_id: str) -> str:
    """Validate canonical NEXCODE ID format (NXC-UUID)."""
    if not isinstance(code_id, str) or not re.match(
        r"^NXC-[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}$",
        code_id.upper(),
    ):
        raise SecurityError(f"Invalid NEXCODE ID: {code_id!r}")
    return code_id.upper()
