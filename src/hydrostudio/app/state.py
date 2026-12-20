"""Thread-safe in-memory workspace state for the HydroStudio web server."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import threading
import uuid
from typing import Any

from .analytics import sanitize_json
from ..data import Basin


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AppState:
    def __init__(self, max_workers: int = 2):
        self.lock = threading.RLock()
        self.basins: dict[str, dict[str, Any]] = {}
        self.uploads: dict[str, dict[str, Any]] = {}
        self.jobs: dict[str, dict[str, Any]] = {}
        self.calibrations: dict[str, dict[str, Any]] = {}
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="hydrostudio-job")

    def set_basin(self, basin: Basin, *, source: str = "custom", label: str | None = None) -> None:
        with self.lock:
            self.basins[basin.basin_id] = {
                "basin": basin,
                "source": source,
                "label": label or basin.basin_id,
            }

    def get_basin_entry(self, basin_id: str) -> dict[str, Any]:
        with self.lock:
            entry = self.basins.get(basin_id)
            if entry is None:
                raise KeyError(f"Basin {basin_id!r} is not loaded.")
            return entry

    def delete_basin(self, basin_id: str) -> None:
        with self.lock:
            if basin_id not in self.basins:
                raise KeyError(f"Basin {basin_id!r} is not loaded.")
            del self.basins[basin_id]

    def list_basin_entries(self) -> list[dict[str, Any]]:
        with self.lock:
            return list(self.basins.values())

    def store_upload(self, filename: str, raw_bytes: bytes) -> str:
        upload_id = uuid.uuid4().hex
        with self.lock:
            # Keep only recent uploads to bound memory
            if len(self.uploads) > 20:
                oldest = next(iter(self.uploads))
                del self.uploads[oldest]
            self.uploads[upload_id] = {"filename": filename, "data": raw_bytes}
        return upload_id

    def get_upload(self, upload_id: str) -> dict[str, Any]:
        with self.lock:
            entry = self.uploads.get(upload_id)
            if entry is None:
                raise KeyError(f"Upload {upload_id!r} not found or expired.")
            return entry

    def create_job(self, job_type: str, meta: dict[str, Any] | None = None) -> str:
        job_id = uuid.uuid4().hex
        now = _now_iso()
        with self.lock:
            self.jobs[job_id] = {
                "job_id": job_id,
                "type": job_type,
                "status": "pending",
                "created_at": now,
                "updated_at": now,
                "meta": sanitize_json(meta or {}),
                "progress": [],
                "progress_pct": 0.0,
                "message": "Queued",
                "result": None,
                "error": None,
            }
        return job_id

    def update_job(self, job_id: str, **fields: Any) -> None:
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None:
                return
            for key, value in fields.items():
                job[key] = sanitize_json(value)
            job["updated_at"] = _now_iso()

    def append_progress(self, job_id: str, event: dict[str, Any], *, progress_pct: float | None = None, message: str | None = None) -> None:
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None:
                return
            job["progress"].append(sanitize_json(event))
            if len(job["progress"]) > 500:
                job["progress"] = job["progress"][-500:]
            if progress_pct is not None:
                job["progress_pct"] = float(max(0.0, min(100.0, progress_pct)))
            if message is not None:
                job["message"] = message
            job["updated_at"] = _now_iso()

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None:
                raise KeyError(f"Job {job_id!r} not found.")
            return sanitize_json(dict(job, progress=list(job["progress"])))

    def list_jobs(self) -> list[dict[str, Any]]:
        with self.lock:
            items = [
                {
                    "job_id": j["job_id"],
                    "type": j["type"],
                    "status": j["status"],
                    "created_at": j["created_at"],
                    "updated_at": j["updated_at"],
                    "meta": j["meta"],
                    "progress_pct": j["progress_pct"],
                    "message": j["message"],
                    "error": j["error"],
                }
                for j in reversed(list(self.jobs.values()))
            ]
            return sanitize_json(items[:50])
