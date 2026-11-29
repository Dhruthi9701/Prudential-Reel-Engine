# src/observability.py
# Lightweight structured logging formatter and in-memory request/job metrics.

import json
import logging
import threading
import time
from datetime import datetime, timezone


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line JSON for production log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


class MetricsRegistry:
    """Thread-safe counters and latency tracking exposed via GET /metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = time.time()
        self._requests_total = 0
        self._errors_total = 0
        self._jobs_submitted = 0
        self._jobs_succeeded = 0
        self._jobs_failed = 0
        self._total_latency_ms = 0.0

    def record_request(self, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self._requests_total += 1
            self._total_latency_ms += latency_ms
            if status_code >= 500:
                self._errors_total += 1

    def record_job_submitted(self) -> None:
        with self._lock:
            self._jobs_submitted += 1

    def record_job_finished(self, succeeded: bool) -> None:
        with self._lock:
            if succeeded:
                self._jobs_succeeded += 1
            else:
                self._jobs_failed += 1

    def snapshot(self) -> dict:
        with self._lock:
            avg_latency = (
                round(self._total_latency_ms / self._requests_total, 2)
                if self._requests_total > 0
                else 0.0
            )
            return {
                "uptime_seconds": round(time.time() - self._started_at, 1),
                "requests_total": self._requests_total,
                "errors_total": self._errors_total,
                "avg_latency_ms": avg_latency,
                "jobs_submitted": self._jobs_submitted,
                "jobs_succeeded": self._jobs_succeeded,
                "jobs_failed": self._jobs_failed,
            }


metrics = MetricsRegistry()
