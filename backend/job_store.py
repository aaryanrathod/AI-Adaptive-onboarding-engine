"""Thread-safe in-memory job store for analysis requests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any


@dataclass
class JobRecord:
    job_id: str
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = Lock()

    def create_job(self, job_id: str) -> None:
        with self._lock:
            self._jobs[job_id] = JobRecord(job_id=job_id, status="processing")

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                return None
            return JobRecord(
                job_id=record.job_id,
                status=record.status,
                result=record.result,
                error=record.error,
                created_at=record.created_at,
                updated_at=record.updated_at,
            )

    def set_completed(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            record = self._jobs[job_id]
            record.status = "completed"
            record.result = result
            record.error = None
            record.updated_at = datetime.now(timezone.utc).isoformat()

    def set_failed(self, job_id: str, error: str) -> None:
        with self._lock:
            record = self._jobs[job_id]
            record.status = "failed"
            record.error = error
            record.updated_at = datetime.now(timezone.utc).isoformat()


job_store = JobStore()
