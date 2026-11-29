# src/video/video_generator.py
# Generates branded videos via Runway ML or Google Veo, or local mock mode.

import logging
import os
import time

import httpx

from src.video.mock_generator import (
    MockVideoGenerationError,
    generate_mock_video,
    is_mock_mode,
)

logger = logging.getLogger(__name__)

_RUNWAY_RATIOS = {
    "9:16": "720:1280",
    "16:9": "1280:720",
    "1:1": "960:960",
}


class VideoGenerationError(Exception):
    """Raised when video generation fails at any stage."""


def _get_provider() -> str:
    return os.getenv("VIDEO_PROVIDER", "runway").strip().lower()


def _download_with_retry(url: str, output_path: str, max_attempts: int = 3) -> None:
    """Streams a remote video to `output_path` atomically with exponential backoff."""
    tmp_path = f"{output_path}.part"
    last_exc: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            with httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0), follow_redirects=True) as client:
                with client.stream("GET", url) as resp:
                    resp.raise_for_status()
                    with open(tmp_path, "wb") as f:
                        for chunk in resp.iter_bytes(chunk_size=65536):
                            f.write(chunk)
            os.replace(tmp_path, output_path)
            return
        except (httpx.HTTPError, OSError) as exc:
            last_exc = exc
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            if attempt < max_attempts:
                backoff = 2 ** (attempt - 1)
                logger.warning("Download attempt %d/%d failed (%s); retrying in %ds...", attempt, max_attempts, exc, backoff)
                time.sleep(backoff)

    raise VideoGenerationError(f"Failed to download generated video after {max_attempts} attempts: {last_exc}")


def _generate_with_runway(prompt_data: dict, output_path: str, api_key: str) -> str:
    try:
        from runwayml import RunwayML
    except ImportError as exc:
        raise VideoGenerationError(
            "runwayml package is not installed. Run `pip install runwayml` or enable MOCK_MODE=true."
        ) from exc

    ratio = _RUNWAY_RATIOS.get(prompt_data.get("aspect_ratio", "9:16"), "720:1280")
    duration = int(prompt_data.get("duration", 8))
    duration = 10 if duration >= 10 else 5

    try:
        client = RunwayML(api_key=api_key)
        task = client.text_to_video.create(
            model="veo3.1",
            prompt_text=prompt_data["prompt"][:1000],
            ratio=ratio,
            duration=duration,
        )
        task_id = task.id
        logger.info("Submitted Runway ML task: %s", task_id)

        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            status = client.tasks.retrieve(task_id)
            if status.status == "SUCCEEDED":
                video_url = status.output[0]
                _download_with_retry(video_url, output_path)
                logger.info("Runway ML video saved to %s", output_path)
                return output_path
            if status.status in ("FAILED", "CANCELLED"):
                raise VideoGenerationError(f"Runway ML task {task_id} {status.status}: {getattr(status, 'failure', '')}")
            time.sleep(5)

        raise VideoGenerationError(f"Runway ML task {task_id} timed out after 300s.")
    except VideoGenerationError:
        raise
    except Exception as exc:
        raise VideoGenerationError(f"Runway ML generation failed: {exc}") from exc


def _generate_with_veo(prompt_data: dict, output_path: str, api_key: str) -> str:
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise VideoGenerationError(
            "google-genai package is not installed. Run `pip install google-genai` or enable MOCK_MODE=true."
        ) from exc

    try:
        client = genai.Client(api_key=api_key)
        operation = client.models.generate_videos(
            model="veo-2.0-generate-001",
            prompt=prompt_data["prompt"],
            config=types.GenerateVideosConfig(
                aspect_ratio=prompt_data.get("aspect_ratio", "9:16"),
                negative_prompt=prompt_data.get("negative_prompt"),
                duration_seconds=int(prompt_data.get("duration", 8)),
            ),
        )
        logger.info("Submitted Google Veo operation: %s", getattr(operation, "name", "unknown"))

        deadline = time.monotonic() + 300
        while not operation.done:
            if time.monotonic() >= deadline:
                raise VideoGenerationError("Google Veo generation timed out after 300s.")
            time.sleep(5)
            operation = client.operations.get(operation)

        generated = operation.response.generated_videos[0]
        client.files.download(file=generated.video)
        generated.video.save(output_path)
        logger.info("Google Veo video saved to %s", output_path)
        return output_path
    except VideoGenerationError:
        raise
    except Exception as exc:
        raise VideoGenerationError(f"Google Veo generation failed: {exc}") from exc


def generate_video(prompt_data: dict, output_path: str = "outputs/output.mp4") -> str:
    """
    Generates a branded video into `output_path` using mock mode or the configured
    video provider (`runway` or `veo`).
    """
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    if is_mock_mode():
        logger.info("[MOCK MODE] Skipping external video API call.")
        try:
            return generate_mock_video(prompt_data, output_path)
        except MockVideoGenerationError as exc:
            raise VideoGenerationError(str(exc)) from exc

    provider = _get_provider()
    if provider == "veo":
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise VideoGenerationError(
                "GEMINI_API_KEY not set. Add it to config/.env or set MOCK_MODE=true."
            )
        return _generate_with_veo(prompt_data, output_path, api_key)

    if provider == "runway":
        api_key = os.getenv("RUNWAY_API_KEY", "").strip()
        if not api_key:
            raise VideoGenerationError(
                "RUNWAY_API_KEY not set. Add it to config/.env or set MOCK_MODE=true."
            )
        return _generate_with_runway(prompt_data, output_path, api_key)

    raise VideoGenerationError(
        f"Unsupported VIDEO_PROVIDER '{provider}'. Expected 'runway' or 'veo'."
    )


def check_api_key() -> bool:
    """Returns True if the active video provider's API key is configured."""
    provider = _get_provider()
    if provider == "veo":
        return bool(os.getenv("GEMINI_API_KEY", "").strip())
    return bool(os.getenv("RUNWAY_API_KEY", "").strip())
