# src/video/video_generator.py
# Generates branded videos using Runway ML API (free tier available)
# Architecture:
#   prompt_data (from prompt_builder) → generate_video() → .mp4 file on disk

import os
import time
import logging
import requests
import json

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
    Submits a video generation job to Runway ML API,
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
    api_key = os.getenv("RUNWAY_API_KEY")
    if not api_key:
        raise VideoGenerationError(
            "RUNWAY_API_KEY not set. Add it to config/.env and restart the server."
        )

    # ── Submit job ────────────────────────────────────────────────────────────
    logger.info("Submitting Runway ML generation job...")
    logger.info("Prompt (truncated): %s...", prompt_data["prompt"][:120])

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": prompt_data["prompt"],
        "model": "gen3a_turbo",  # Runway's latest model
        "aspect_ratio": prompt_data["aspect_ratio"],  # "9:16"
        "duration": prompt_data["duration"],  # 5-10 seconds
        "resolution": "720p"
    }

    try:
        response = requests.post(
            "https://api.runwayml.com/v1/generations",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        job_data = response.json()
        job_id = job_data["id"]
        logger.info("Job submitted successfully. ID: %s", job_id)
    except Exception as exc:
        raise VideoGenerationError(f"Failed to submit generation job: {exc}") from exc

    # ── Poll until done ───────────────────────────────────────────────────────
    logger.info("Waiting for Runway ML to complete generation...")
    max_wait_seconds = 300   # 5 minutes
    elapsed = 0
    poll_interval = 10

    while elapsed < max_wait_seconds:
        time.sleep(poll_interval)
        elapsed += poll_interval

        try:
            status_response = requests.get(
                f"https://api.runwayml.com/v1/generations/{job_id}",
                headers=headers,
                timeout=30
            )
            status_response.raise_for_status()
            status_data = status_response.json()
            
            if status_data["status"] == "completed":
                video_url = status_data["output"][0]
                break
            elif status_data["status"] == "failed":
                raise VideoGenerationError(f"Generation failed: {status_data.get('error', 'Unknown error')}")
                
        except Exception as exc:
            raise VideoGenerationError(f"Failed to poll job status: {exc}") from exc

        logger.info("Still generating... (%ds elapsed)", elapsed)
    else:
        raise VideoGenerationError("Video generation timed out after 5 minutes")

    # ── Download & save ───────────────────────────────────────────────────────
    try:
        logger.info("Downloading generated video...")
        video_response = requests.get(video_url, timeout=60)
        video_response.raise_for_status()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(video_response.content)

        logger.info("Video saved to: %s", output_path)
        return output_path

    except Exception as exc:
        raise VideoGenerationError(f"Failed to download or save video: {exc}") from exc


# ── Utility ───────────────────────────────────────────────────────────────────

def check_api_key() -> bool:
    """Returns True if RUNWAY_API_KEY is set in the environment."""
    return bool(os.getenv("RUNWAY_API_KEY"))
