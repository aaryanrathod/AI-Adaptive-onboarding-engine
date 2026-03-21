"""
Thread-safe in-memory job store.

The background ML pipeline thread writes progress/results while the
FastAPI HTTP thread reads — every access is guarded by a threading.Lock()
to prevent race conditions.

No database, no Redis — just a dict behind a lock.
"""

import uuid
import threading
from typing import Optional


class JobStore:
    """In-memory store for pipeline job state."""

    def __init__(self):
        self._jobs: dict = {}
        self._lock = threading.Lock()

    # ── Create ──────────────────────────────────────────────────────

    def create_job(self) -> str:
        """Create a new job with a unique ID and return the ID."""
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = {
                "status": "pending",
                "progress": 0,
                "result": None,
                "error": None,
            }
        return job_id

    # ── Update ──────────────────────────────────────────────────────

    def update_status(self, job_id: str, status: str, progress: int) -> None:
        """Update status and progress for a job."""
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(f"Job {job_id} not found")
            self._jobs[job_id]["status"] = status
            self._jobs[job_id]["progress"] = progress

    def store_result(self, job_id: str, result: dict) -> None:
        """Store the pipeline result and mark the job as done."""
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(f"Job {job_id} not found")
            self._jobs[job_id]["result"] = result
            self._jobs[job_id]["status"] = "done"
            self._jobs[job_id]["progress"] = 100

    def store_error(self, job_id: str, error_message: str) -> None:
        """Store an error message and mark the job as failed."""
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(f"Job {job_id} not found")
            self._jobs[job_id]["error"] = error_message
            self._jobs[job_id]["status"] = "error"

    # ── Read ────────────────────────────────────────────────────────

    def get_job(self, job_id: str) -> dict:
        """Return the full job record. Raises KeyError if not found."""
        with self._lock:
            if job_id not in self._jobs:
                raise KeyError(f"Job {job_id} not found")
            return dict(self._jobs[job_id])  # shallow copy for safety


# Module-level singleton — imported by main.py
job_store = JobStore()
