"""Lightweight in-memory job progress tracker for streaming encode/decode operations."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class JobState:
    job_id: str
    kind: str  # "encode" | "decode"
    status: str = "pending"  # "pending" | "running" | "complete" | "failed" | "cancelled"
    stage: str = "initializing"
    processed_bytes: int = 0
    total_bytes: int = 0
    error: str | None = None
    result: dict[str, Any] | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)

    @property
    def percent(self) -> float:
        if self.total_bytes <= 0:
            return 100.0 if self.status == "complete" else 0.0
        return round(min(100.0, (self.processed_bytes / self.total_bytes) * 100.0), 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "kind": self.kind,
            "status": self.status,
            "stage": self.stage,
            "processed_bytes": self.processed_bytes,
            "total_bytes": self.total_bytes,
            "percent": self.percent,
            "error": self.error,
            "result": self.result,
        }


class JobRegistry:
    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()

    def create(self, kind: str, total_bytes: int = 0) -> JobState:
        job_id = uuid.uuid4().hex[:12]
        job = JobState(job_id=job_id, kind=kind, status="running", total_bytes=total_bytes)
        with self._lock:
            self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, processed: int, total: int, stage: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.processed_bytes = processed
                job.total_bytes = total
                job.stage = stage

    def complete(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.status = "complete"
                job.stage = "done"
                job.processed_bytes = job.total_bytes
                job.result = result

    def fail(self, job_id: str, error: str, cancelled: bool = False) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.status = "cancelled" if cancelled else "failed"
                job.stage = "stopped" if cancelled else "error"
                job.error = error
