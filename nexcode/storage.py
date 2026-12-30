"""Storage architecture for NEXCODE: Local Mode library + optional Cloud Mode adapter.

Local Mode stores complete self-contained `.nxc` containers and visual artifacts on disk
under `data/library/` with zero external server dependency, enabling full offline decoding.
Cloud Mode is strictly optional, disabled by default, and defined behind a clean adapter
interface so encrypted `.nxc` containers can be backed up to a remote endpoint when configured.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .constants import DEFAULT_VISUAL_PROFILE
from .security import safe_join, validate_code_id


@dataclass
class LibraryEntry:
    code_id: str
    filename: str
    mime_type: str
    original_size: int
    container_size: int
    original_sha256: str
    container_sha256: str
    chunk_count: int
    compressed: bool
    encrypted: bool
    ecc_enabled: bool
    mode: str
    visual_profile: str
    total_tiles: int
    tiles_generated: bool
    created_at: str
    visual_note: str | None = None
    cloud_synced: bool = False


class CloudStorageAdapter(ABC):
    """Optional interface for storing encrypted self-contained `.nxc` containers remotely."""

    @abstractmethod
    def is_configured(self) -> bool:
        ...

    @abstractmethod
    def upload_container(self, code_id: str, nxc_path: Path, encrypted: bool) -> dict[str, Any]:
        ...

    @abstractmethod
    def status(self) -> dict[str, Any]:
        ...


class DisabledCloudAdapter(CloudStorageAdapter):
    """Default offline-only adapter (Local Mode)."""

    def is_configured(self) -> bool:
        return False

    def upload_container(self, code_id: str, nxc_path: Path, encrypted: bool) -> dict[str, Any]:
        raise RuntimeError(
            "Cloud Mode is disabled. NEXCODE is running in offline Local Mode. "
            "Enable Cloud Mode and configure an endpoint in Settings to sync encrypted containers."
        )

    def status(self) -> dict[str, Any]:
        return {
            "enabled": False,
            "mode": "local",
            "message": "Local offline storage active. No external server dependencies.",
        }


class LocalSettings:
    """Thread-safe JSON settings persisted under `data/settings.json`."""

    DEFAULTS: dict[str, Any] = {
        "storage_mode": "local",          # "local" or "cloud"
        "cloud_endpoint": "",
        "cloud_require_encryption": True,
        "default_visual_profile": DEFAULT_VISUAL_PROFILE,
        "default_compress": True,
        "default_enable_ecc": False,
        "default_chunk_size": 256 * 1024,
        "max_visual_tiles": 256,
        "include_caption": True,
    }

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write(dict(self.DEFAULTS))

    def _write(self, data: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            try:
                stored = json.loads(self.path.read_text(encoding="utf-8"))
                merged = dict(self.DEFAULTS)
                merged.update({k: v for k, v in stored.items() if k in self.DEFAULTS})
                return merged
            except Exception:
                return dict(self.DEFAULTS)

    def update(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = dict(self.DEFAULTS)
            if self.path.exists():
                try:
                    current.update(json.loads(self.path.read_text(encoding="utf-8")))
                except Exception:
                    pass
            allowed_profiles = {"compact", "standard", "dense", "ultra"}
            for key, val in patch.items():
                if key not in self.DEFAULTS:
                    continue
                if key == "storage_mode" and val not in {"local", "cloud"}:
                    raise ValueError("storage_mode must be 'local' or 'cloud'.")
                if key == "default_visual_profile" and val not in allowed_profiles:
                    raise ValueError(f"Invalid visual profile: {val!r}")
                if key == "default_chunk_size":
                    val = int(val)
                    if not (4096 <= val <= 4 * 1024 * 1024):
                        raise ValueError("default_chunk_size must be between 4096 and 4194304 bytes.")
                if key == "max_visual_tiles":
                    val = int(val)
                    if not (1 <= val <= 1024):
                        raise ValueError("max_visual_tiles must be between 1 and 1024.")
                if key == "cloud_endpoint":
                    val = str(val).strip()[:512]
                    if val and not (val.startswith("https://") or val.startswith("http://localhost")):
                        raise ValueError("Cloud endpoint must use https:// (or http://localhost for testing).")
                current[key] = val
            self._write(current)
            return current


class LocalLibraryStore:
    """Thread-safe local filesystem library storing self-contained `.nxc` artifacts."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.codes_dir = self.base_dir / "library"
        self.recovered_dir = self.base_dir / "recovered"
        self.temp_dir = self.base_dir / "tmp"
        self.index_path = self.base_dir / "index.json"
        self.settings = LocalSettings(self.base_dir / "settings.json")
        self.cloud_adapter: CloudStorageAdapter = DisabledCloudAdapter()
        self._lock = threading.Lock()

        for d in (self.codes_dir, self.recovered_dir, self.temp_dir):
            d.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self._save_index({})

    def _load_index(self) -> dict[str, dict[str, Any]]:
        try:
            return json.loads(self.index_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save_index(self, data: dict[str, dict[str, Any]]) -> None:
        tmp = self.index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.index_path)

    def code_dir(self, code_id: str) -> Path:
        valid_id = validate_code_id(code_id)
        return safe_join(self.codes_dir, valid_id)

    def nxc_path(self, code_id: str) -> Path:
        return safe_join(self.code_dir(code_id), "container.nxc")

    def visual_dir(self, code_id: str) -> Path:
        return safe_join(self.code_dir(code_id), "visual")

    def add_entry(self, entry: LibraryEntry) -> LibraryEntry:
        with self._lock:
            index = self._load_index()
            index[entry.code_id] = asdict(entry)
            self._save_index(index)
            return entry

    def get_entry(self, code_id: str) -> dict[str, Any] | None:
        valid_id = validate_code_id(code_id)
        with self._lock:
            return self._load_index().get(valid_id)

    def list_entries(self) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._load_index().values())
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def delete_entry(self, code_id: str) -> bool:
        valid_id = validate_code_id(code_id)
        with self._lock:
            index = self._load_index()
            if valid_id not in index:
                return False
            del index[valid_id]
            self._save_index(index)
        target = safe_join(self.codes_dir, valid_id)
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        return True

    def stats(self) -> dict[str, Any]:
        entries = self.list_entries()
        total_orig = sum(e.get("original_size", 0) for e in entries)
        total_nxc = sum(e.get("container_size", 0) for e in entries)
        return {
            "total_codes": len(entries),
            "total_original_bytes": total_orig,
            "total_container_bytes": total_nxc,
            "encrypted_codes": sum(1 for e in entries if e.get("encrypted")),
            "single_mode_codes": sum(1 for e in entries if e.get("mode") == "SINGLE"),
            "segmented_mode_codes": sum(1 for e in entries if e.get("mode") == "SEGMENTED"),
            "storage_mode": self.settings.get_all()["storage_mode"],
            "cloud_status": self.cloud_adapter.status(),
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
