# tests/test_jobs.py
# Tests for async JobManager and /jobs endpoints.

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.jobs.job_manager import JobManager
from src.main import app, rate_limiter


class TestJobManager:
    def test_submit_and_complete_job(self, tmp_path):
        manager = JobManager(max_workers=1)

        def fake_gen(prompt_data, output_path):
            with open(output_path, "wb") as f:
                f.write(b"mp4-data")
            return output_path

        job = manager.submit(
            idea="a family saving for education",
            prompt_data={"prompt": "test", "duration": 8},
            output_dir=tmp_path,
            generator_fn=fake_gen,
        )
        assert job.status in ("queued", "running", "succeeded")

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            current = manager.get(job.job_id)
            if current and current.status == "succeeded":
                break
            time.sleep(0.05)

        final = manager.get(job.job_id)
        assert final is not None
        assert final.status == "succeeded"
        assert final.video_url == f"/outputs/reel_{job.job_id[:8]}.mp4"

    def test_failed_job_records_error(self, tmp_path):
        manager = JobManager(max_workers=1)

        def failing_gen(prompt_data, output_path):
            raise RuntimeError("boom")

        job = manager.submit(
            idea="a family saving for education",
            prompt_data={"prompt": "test", "duration": 8},
            output_dir=tmp_path,
            generator_fn=failing_gen,
        )

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            current = manager.get(job.job_id)
            if current and current.status == "failed":
                break
            time.sleep(0.05)

        final = manager.get(job.job_id)
        assert final is not None
        assert final.status == "failed"
        assert "boom" in (final.error or "")

    def test_sqlite_persistence_survives_new_manager_instance(self, tmp_path):
        db_file = tmp_path / "jobs.db"
        manager1 = JobManager(max_workers=1, db_path=db_file)

        def fake_gen(prompt_data, output_path):
            with open(output_path, "wb") as f:
                f.write(b"mp4-data")
            return output_path

        job = manager1.submit(
            idea="a family saving for education",
            prompt_data={"prompt": "test", "duration": 8},
            output_dir=tmp_path,
            generator_fn=fake_gen,
        )

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            current = manager1.get(job.job_id)
            if current and current.status == "succeeded":
                break
            time.sleep(0.05)

        manager2 = JobManager(max_workers=1, db_path=db_file)
        loaded = manager2.get(job.job_id)
        assert loaded is not None
        assert loaded.status == "succeeded"
        assert loaded.idea == "a family saving for education"


class TestJobEndpoints:
    def test_post_and_poll_job(self, monkeypatch, tmp_path):
        rate_limiter.reset()
        client = TestClient(app)

        def fake_gen(prompt_data, output_path):
            with open(output_path, "wb") as f:
                f.write(b"mp4-data")
            return output_path

        monkeypatch.setattr("src.main.generate_video", fake_gen)

        res = client.post("/jobs", json={"idea": "a family planning their future"})
        assert res.status_code == 202
        job_id = res.json()["job_id"]

        deadline = time.monotonic() + 3.0
        polled = None
        while time.monotonic() < deadline:
            r = client.get(f"/jobs/{job_id}")
            assert r.status_code == 200
            polled = r.json()
            if polled["status"] in ("succeeded", "failed"):
                break
            time.sleep(0.05)

        assert polled is not None
        assert polled["status"] == "succeeded"
        assert polled["video_url"].startswith("/outputs/")

    def test_unknown_job_returns_404(self):
        client = TestClient(app)
        res = client.get("/jobs/nonexistent123")
        assert res.status_code == 404
