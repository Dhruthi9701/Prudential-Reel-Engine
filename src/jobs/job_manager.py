# src/jobs/job_manager.py
# Thread-pool-backed async job manager with optional SQLite persistence.

import logging
import os
import sqlite3
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from config.settings import settings
from src.observability import metrics

logger = logging.getLogger(__name__)


@dataclass
class JobRecord:
    job_id: str
    idea: str
    status: str = "queued"  # queued | running | succeeded | failed
    video_url: str | None = None
    prompt_used: str | None = None
    duration: int | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


class JobManager:
    """Manages bounded concurrent video generation jobs with SQLite persistence."""

    def __init__(
        self,
        max_workers: int = 2,
        max_history: int = 200,
        db_path: Path | None = None,
    ) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="reel-job")
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._max_history = max_history
        self._db_path = Path(db_path) if db_path is not None else None
        if self._db_path is not None:
            self._init_db()

    def _connect(self) -> sqlite3.Connection:
        assert self._db_path is not None
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(str(self._db_path), timeout=10.0)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    idea TEXT NOT NULL,
                    status TEXT NOT NULL,
                    video_url TEXT,
                    prompt_used TEXT,
                    duration INTEGER,
                    error TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def _persist(self, record: JobRecord) -> None:
        if self._db_path is None:
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (job_id, idea, status, video_url, prompt_used, duration, error, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status = excluded.status,
                    video_url = excluded.video_url,
                    error = excluded.error,
                    updated_at = excluded.updated_at
                """,
                (
                    record.job_id,
                    record.idea,
                    record.status,
                    record.video_url,
                    record.prompt_used,
                    record.duration,
                    record.error,
                    record.created_at,
                    record.updated_at,
                ),
            )
            conn.commit()

    def submit(
        self,
        idea: str,
        prompt_data: dict,
        output_dir: Path,
        generator_fn: Callable[[dict, str], str],
        on_complete: Callable[[], None] | None = None,
    ) -> JobRecord:
        job_id = uuid.uuid4().hex[:12]
        record = JobRecord(
            job_id=job_id,
            idea=idea,
            prompt_used=prompt_data.get("prompt"),
            duration=prompt_data.get("duration"),
        )
        with self._lock:
            self._prune_locked()
            self._jobs[job_id] = record
            self._persist(record)

        metrics.record_job_submitted()
        output_path = output_dir / f"reel_{job_id[:8]}.mp4"
        self._executor.submit(
            self._run_job,
            job_id,
            prompt_data,
            str(output_path),
            generator_fn,
            on_complete,
        )
        return record

    def _run_job(
        self,
        job_id: str,
        prompt_data: dict,
        output_path: str,
        generator_fn: Callable[[dict, str], str],
        on_complete: Callable[[], None] | None,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "running"
            job.updated_at = time.time()
            self._persist(job)

        try:
            saved_path = generator_fn(prompt_data, output_path)
            if on_complete is not None:
                on_complete()
            with self._lock:
                job = self._jobs[job_id]
                job.status = "succeeded"
                job.video_url = f"/outputs/{os.path.basename(saved_path)}"
                job.updated_at = time.time()
                self._persist(job)
            metrics.record_job_finished(succeeded=True)
        except Exception as exc:
            logger.error("Job %s failed: %s", job_id, exc)
            with self._lock:
                job = self._jobs[job_id]
                job.status = "failed"
                job.error = str(exc)
                job.updated_at = time.time()
                self._persist(job)
            metrics.record_job_finished(succeeded=False)

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            cached = self._jobs.get(job_id)
            if cached is not None:
                return cached
        if self._db_path is None:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT job_id, idea, status, video_url, prompt_used, duration, error, created_at, updated_at FROM jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        if row is None:
            return None
        return JobRecord(*row)

    def _prune_locked(self) -> None:
        if len(self._jobs) < self._max_history:
            return
        finished = sorted(
            (j for j in self._jobs.values() if j.status in ("succeeded", "failed")),
            key=lambda j: j.updated_at,
        )
        to_remove = len(self._jobs) - self._max_history + 1
        for job in finished[: max(0, to_remove)]:
            self._jobs.pop(job.job_id, None)


job_manager = JobManager(
    max_workers=int(os.getenv("MAX_CONCURRENT_JOBS", "2")),
    db_path=Path(settings.output_dir) / "jobs.db",
)
