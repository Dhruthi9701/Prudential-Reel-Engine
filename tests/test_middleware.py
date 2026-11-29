# tests/test_middleware.py
# Tests for request tracing headers and rate limiting.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from src.main import app
from src.middleware import SlidingWindowRateLimiter


class TestRequestTracing:
    def test_response_includes_request_id(self):
        client = TestClient(app)
        res = client.get("/health")
        assert res.status_code == 200
        assert "X-Request-ID" in res.headers
        assert len(res.headers["X-Request-ID"]) > 0

    def test_custom_request_id_is_echoed(self):
        client = TestClient(app)
        res = client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
        assert res.headers["X-Request-ID"] == "trace-abc-123"


class TestRateLimiter:
    def test_allows_within_limit_and_blocks_excess(self):
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
        limiter.check("127.0.0.1")
        limiter.check("127.0.0.1")
        with pytest.raises(HTTPException) as exc_info:
            limiter.check("127.0.0.1")
        assert exc_info.value.status_code == 429

    def test_separate_clients_are_isolated(self):
        limiter = SlidingWindowRateLimiter(max_requests=1, window_seconds=60)
        limiter.check("10.0.0.1")
        limiter.check("10.0.0.2")
