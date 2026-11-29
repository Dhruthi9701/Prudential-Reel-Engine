# tests/test_api.py
# Integration tests for FastAPI endpoints using TestClient.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


class TestSystemEndpoints:
    def test_root_serves_html(self):
        res = client.get("/")
        assert res.status_code == 200
        assert "Prudential" in res.text

    def test_health_returns_status(self):
        res = client.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "api_key_set" in data
        assert "mock_mode" in data
        assert "provider" in data

    def test_brand_returns_prudential_config(self):
        res = client.get("/brand")
        assert res.status_code == 200
        data = res.json()
        assert data["colors"]["primary_red"] == "#ED1C24"
        assert data["video_format"]["aspect_ratio"] == "9:16"


class TestPreviewEndpoint:
    def test_preview_valid_idea(self):
        res = client.get("/preview", params={"idea": "a family securing their future"})
        assert res.status_code == 200
        data = res.json()
        assert "Prudential" in data["branded_prompt"]

    def test_preview_invalid_idea_returns_400(self):
        res = client.get("/preview", params={"idea": "hi"})
        assert res.status_code == 400


class TestGenerateAndMediaEndpoints:
    def test_generate_in_mock_mode(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MOCK_MODE", "true")
        sample_file = tmp_path / "out.mp4"

        def fake_generate(prompt_data, output_path):
            sample_file.write_bytes(b"fake-mp4-bytes")
            return str(sample_file)

        monkeypatch.setattr("src.main.generate_video", fake_generate)

        res = client.post("/generate", json={"idea": "a family planning their future"})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["video_url"] == f"/outputs/{sample_file.name}"
        assert data["duration"] == 8

    def test_generate_invalid_idea_returns_400(self):
        res = client.post("/generate", json={"idea": "violent action scene"})
        assert res.status_code == 400

    def test_outputs_path_traversal_rejected(self):
        res = client.get("/outputs/..%2F..%2Fetc%2Fpasswd")
        assert res.status_code in (400, 404)

    def test_outputs_missing_file_returns_404(self):
        res = client.get("/outputs/nonexistent_reel_12345.mp4")
        assert res.status_code == 404

    def test_list_and_delete_output_reel(self, monkeypatch, tmp_path):
        monkeypatch.setattr("src.main.OUTPUT_DIR", tmp_path)
        reel = tmp_path / "reel_test1234.mp4"
        reel.write_bytes(b"mp4-bytes")

        list_res = client.get("/outputs")
        assert list_res.status_code == 200
        filenames = [r["filename"] for r in list_res.json()["reels"]]
        assert "reel_test1234.mp4" in filenames

        del_res = client.delete("/outputs/reel_test1234.mp4")
        assert del_res.status_code == 200
        assert del_res.json()["status"] == "deleted"
        assert not reel.exists()
