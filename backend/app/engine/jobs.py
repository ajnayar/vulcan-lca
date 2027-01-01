"""Async background job runner with Server-Sent Events (SSE) progress streaming."""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Optional


@dataclass
class JobState:
    id: str
    kind: str
    status: str = "PENDING"  # PENDING | RUNNING | COMPLETED | FAILED
    progress: float = 0.0
    message: str = "Queued"
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    events: list[dict[str, Any]] = field(default_factory=list)


class BackgroundJobManager:
    """Runs heavy LCA computations (Monte Carlo, large imports) off the event loop with SSE progress."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()

    def submit(self, kind: str, fn: Callable[[Callable[[float, str], None]], Any]) -> JobState:
        job_id = f"job-{uuid.uuid4().hex[:10]}"
        job = JobState(id=job_id, kind=kind, status="RUNNING", progress=0.0, message="Starting...")
        with self._lock:
            self._jobs[job_id] = job

        def _progress(pct: float, msg: str) -> None:
            with self._lock:
                job.progress = round(min(100.0, max(0.0, pct)), 1)
                job.message = msg
                job.events.append({"status": job.status, "progress": job.progress, "message": msg})

        def _worker() -> None:
            try:
                res = fn(_progress)
                with self._lock:
                    job.result = res
                    job.progress = 100.0
                    job.status = "COMPLETED"
                    job.message = "Completed"
                    job.events.append({"status": "COMPLETED", "progress": 100.0, "message": "Completed"})
            except Exception as exc:
                with self._lock:
                    job.status = "FAILED"
                    job.error = str(exc)
                    job.message = f"Failed: {exc}"
                    job.events.append({"status": "FAILED", "progress": job.progress, "message": str(exc)})

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return job

    def get(self, job_id: str) -> Optional[JobState]:
        with self._lock:
            return self._jobs.get(job_id)

    async def stream_sse(self, job_id: str):
        """Async generator yielding SSE-formatted progress frames until job completes or fails."""
        sent = 0
        while True:
            job = self.get(job_id)
            if not job:
                yield f"data: {json.dumps({'status': 'NOT_FOUND', 'message': 'Job not found'})}\n\n"
                return
            with self._lock:
                new_events = list(job.events[sent:])
                sent += len(new_events)
                status = job.status
            for ev in new_events:
                yield f"data: {json.dumps(ev)}\n\n"
            if status in ("COMPLETED", "FAILED"):
                return
            await asyncio.sleep(0.1)


GLOBAL_JOB_MANAGER = BackgroundJobManager()
