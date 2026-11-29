# src/jobs/job_manager.py
# Thread-pool-backed async job manager for long-running video generation tasks.

import logging
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from config.settings import settings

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
    """Manages bounded concurrent video generation jobs and their status."""

    def __init__(self, max_workers: int = 2, max_history: int = 200) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="reel-job")
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._max_history = max_history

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

        try:
            saved_path = generator_fn(prompt_data, output_path)
            if on_complete is not None:
                on_complete()
            with self._lock:
                job = self._jobs[job_id]
                job.status = "succeeded"
                job.video_url = f"/outputs/{os.path.basename(saved_path)}"
                job.updated_at = time.time()
        except Exception as exc:
            logger.error("Job %s failed: %s", job_id, exc)
            with self._lock:
                job = self._jobs[job_id]
                job.status = "failed"
                job.error = str(exc)
                job.updated_at = time.time()

    def get(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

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


job_manager = JobManager(max_workers=int(os.getenv("MAX_CONCURRENT_JOBS", "2")))
