# src/video/mock_generator.py
# Mock video generator — enables a full end-to-end demo without a Gemini API key.
#
# Enable mock mode by setting MOCK_MODE=true in config/.env
# The /generate endpoint will return a placeholder response instead of calling Veo.
#
# This is useful for:
#   - Live demos where API quota is limited
#   - CI/CD pipelines that shouldn't hit real APIs
#   - Testing the full UI flow without spending credits

import os
import time
import logging
import shutil

logger = logging.getLogger(__name__)

# Path to a sample video bundled with the repo for mock mode
SAMPLE_VIDEO_PATH = os.path.join(
    os.path.dirname(__file__), "sample", "mock_reel.mp4"
)


class MockVideoGenerationError(Exception):
    pass


def generate_mock_video(prompt_data: dict, output_path: str = "outputs/mock_output.mp4") -> str:
    """
    Simulates video generation without calling any API.
    Returns a path to a copy of the sample video after a short delay.

    Args:
        prompt_data: Same dict as the real generate_video() — unused here
        output_path: Where to save the mock video

    Returns:
        output_path

    Raises:
        MockVideoGenerationError: If the sample video is missing
    """
    logger.info("[MOCK] Simulating Veo video generation...")
    logger.info("[MOCK] Prompt would have been: %s...", prompt_data["prompt"][:80])

    # Simulate realistic generation time
    time.sleep(3)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if os.path.exists(SAMPLE_VIDEO_PATH):
        shutil.copy(SAMPLE_VIDEO_PATH, output_path)
        logger.info("[MOCK] Copied sample video to: %s", output_path)
    else:
        # Create a minimal valid placeholder file
        with open(output_path, "wb") as f:
            f.write(b"MOCK_VIDEO_PLACEHOLDER")
        logger.warning("[MOCK] Sample video not found — created placeholder at: %s", output_path)

    return output_path


def is_mock_mode() -> bool:
    """Returns True if MOCK_MODE=true is set in environment."""
    return os.getenv("MOCK_MODE", "false").lower() in ("true", "1", "yes")
