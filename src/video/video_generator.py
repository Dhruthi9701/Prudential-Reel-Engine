# src/video/video_generator.py
# Generates branded videos using Google's Veo model via the Gemini API.
# Docs: https://ai.google.dev/gemini-api/docs/video
#
# Architecture:
#   prompt_data (from prompt_builder) → generate_video() → .mp4 file on disk
#
# The generator is intentionally decoupled from the prompt layer.
# Swap the API (Runway, Kling, etc.) without touching prompt_builder.py.

import os
import time
import logging

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


# ── Custom exception ──────────────────────────────────────────────────────────

class VideoGenerationError(Exception):
    """Raised when video generation fails at any stage."""
    pass


# ── Main generator function ───────────────────────────────────────────────────

def generate_video(prompt_data: dict, output_path: str = "outputs/output.mp4") -> str:
    # Check mock mode first — no API needed
    from src.video.mock_generator import is_mock_mode, generate_mock_video
    if is_mock_mode():
        logger.info("[MOCK MODE] Skipping real API call.")
        return generate_mock_video(prompt_data, output_path)

    """
    Submits a video generation job to Google Veo via the Gemini API,
    polls until complete, downloads the result, and saves it to disk.

    Args:
        prompt_data: Dict from build_video_prompt() containing:
                     prompt, negative_prompt, aspect_ratio, duration, resolution
        output_path: Where to save the generated .mp4 file

    Returns:
        Path to the saved video file (same as output_path)

    Raises:
        VideoGenerationError: If any step of generation/download fails
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise VideoGenerationError(
            "GEMINI_API_KEY not set. Add it to config/.env and restart the server."
        )

    client = genai.Client(api_key=api_key)

    # ── Submit job ────────────────────────────────────────────────────────────
    logger.info("Submitting Veo generation job...")
    logger.info("Prompt (truncated): %s...", prompt_data["prompt"][:120])

    try:
        operation = client.models.generate_videos(
            model="veo-2.0-generate-001",       # Stable production model
            prompt=prompt_data["prompt"],
            config=types.GenerateVideosConfig(
                aspect_ratio=prompt_data["aspect_ratio"],   # "9:16"
                duration_seconds=prompt_data["duration"],   # 8
                number_of_videos=1,
                person_generation="allow_adult",            # Real people in brand scenes
            ),
        )
    except Exception as exc:
        raise VideoGenerationError(f"Failed to submit generation job: {exc}") from exc

    # ── Poll until done ───────────────────────────────────────────────────────
    logger.info("Waiting for Veo to complete generation...")
    max_wait_seconds = 360   # 6 minutes — Veo typically takes 2–4 min
    elapsed         = 0
    poll_interval   = 10

    while not operation.done:
        time.sleep(poll_interval)
        elapsed += poll_interval

        if elapsed >= max_wait_seconds:
            raise VideoGenerationError(
                f"Video generation timed out after {max_wait_seconds // 60} minutes. "
                "Try a simpler prompt or check your API quota."
            )

        try:
            operation = client.operations.get(operation)
        except Exception as exc:
            raise VideoGenerationError(f"Failed to poll operation status: {exc}") from exc

        logger.info("Still generating... (%ds elapsed)", elapsed)

    # ── Download & save ───────────────────────────────────────────────────────
    try:
        generated_video = operation.response.generated_videos[0]
        client.files.download(file=generated_video.video)

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        generated_video.video.save(output_path)

        logger.info("Video saved to: %s", output_path)
        return output_path

    except Exception as exc:
        raise VideoGenerationError(f"Failed to download or save video: {exc}") from exc


# ── Utility ───────────────────────────────────────────────────────────────────

def check_api_key() -> bool:
    """Returns True if GEMINI_API_KEY is set in the environment."""
    return bool(os.getenv("GEMINI_API_KEY"))
