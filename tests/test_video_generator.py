# tests/test_video_generator.py
# Unit tests for video_generator and mock_generator.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.video.mock_generator import is_mock_mode
from src.video.video_generator import VideoGenerationError, check_api_key, generate_video


class TestVideoGeneratorConfig:
    def test_is_mock_mode_respects_env(self, monkeypatch):
        monkeypatch.setenv("MOCK_MODE", "true")
        assert is_mock_mode() is True
        monkeypatch.setenv("MOCK_MODE", "false")
        assert is_mock_mode() is False

    def test_check_api_key_for_providers(self, monkeypatch):
        monkeypatch.setenv("VIDEO_PROVIDER", "runway")
        monkeypatch.delenv("RUNWAY_API_KEY", raising=False)
        assert check_api_key() is False
        monkeypatch.setenv("RUNWAY_API_KEY", "test-key")
        assert check_api_key() is True

        monkeypatch.setenv("VIDEO_PROVIDER", "veo")
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        assert check_api_key() is False
        monkeypatch.setenv("GEMINI_API_KEY", "gem-key")
        assert check_api_key() is True

    def test_generate_video_raises_without_api_key(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MOCK_MODE", "false")
        monkeypatch.setenv("VIDEO_PROVIDER", "runway")
        monkeypatch.delenv("RUNWAY_API_KEY", raising=False)

        with pytest.raises(VideoGenerationError, match="RUNWAY_API_KEY"):
            generate_video({"prompt": "test prompt"}, output_path=str(tmp_path / "out.mp4"))

    def test_generate_video_raises_on_unknown_provider(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MOCK_MODE", "false")
        monkeypatch.setenv("VIDEO_PROVIDER", "unknown_provider")

        with pytest.raises(VideoGenerationError, match="Unsupported VIDEO_PROVIDER"):
            generate_video({"prompt": "test prompt"}, output_path=str(tmp_path / "out.mp4"))

    def test_generate_video_dispatches_to_mock_mode(self, monkeypatch, tmp_path):
        monkeypatch.setenv("MOCK_MODE", "true")
        out = tmp_path / "mock.mp4"
        monkeypatch.setattr(
            "src.video.video_generator.generate_mock_video",
            lambda prompt_data, output_path: output_path,
        )
        result = generate_video({"prompt": "test prompt"}, output_path=str(out))
        assert result == str(out)
