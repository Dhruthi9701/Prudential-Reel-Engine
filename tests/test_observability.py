# tests/test_observability.py
# Tests for JSON log formatter and /metrics endpoint.

import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.main import app
from src.observability import JsonLogFormatter, MetricsRegistry


class TestObservability:
    def test_json_log_formatter_outputs_valid_json(self):
        formatter = JsonLogFormatter()
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname=__file__,
            lineno=10,
            msg="hello %s",
            args=("world",),
            exc_info=None,
        )
        parsed = json.loads(formatter.format(record))
        assert parsed["level"] == "INFO"
        assert parsed["logger"] == "test.logger"
        assert parsed["message"] == "hello world"
        assert "timestamp" in parsed

    def test_metrics_registry_snapshot(self):
        reg = MetricsRegistry()
        reg.record_request(200, 12.5)
        reg.record_request(500, 27.5)
        reg.record_job_submitted()
        reg.record_job_finished(succeeded=True)
        snap = reg.snapshot()
        assert snap["requests_total"] == 2
        assert snap["errors_total"] == 1
        assert snap["avg_latency_ms"] == 20.0
        assert snap["jobs_submitted"] == 1
        assert snap["jobs_succeeded"] == 1

    def test_metrics_endpoint_returns_snapshot(self):
        client = TestClient(app)
        res = client.get("/metrics")
        assert res.status_code == 200
        data = res.json()
        assert "uptime_seconds" in data
        assert "requests_total" in data
