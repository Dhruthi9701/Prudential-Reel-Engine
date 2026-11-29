# src/video/mock_generator.py
# Mock video generator — enables a full end-to-end demo without an external API key.
#
# Enable mock mode by setting MOCK_MODE=true in config/.env

import logging
import os
import shutil
import time
from pathlib import Path

logger = logging.getLogger(__name__)

SAMPLE_VIDEO_PATH = Path(__file__).resolve().parent / "sample" / "Sample.mp4"


class MockVideoGenerationError(Exception):
    """Raised when mock video generation fails and no fallback is available."""


def _render_moviepy_video(prompt_data: dict, output_path: str) -> None:
    """Renders a simple Prudential-branded vertical video using MoviePy v1 or v2."""
    is_v2 = False
    try:
        from moviepy import ColorClip, CompositeVideoClip, TextClip
        is_v2 = True
    except ImportError:
        from moviepy.editor import ColorClip, CompositeVideoClip, TextClip

    duration = min(int(prompt_data.get("duration", 5)), 8)
    prompt_text = prompt_data.get("prompt", "Prudential Demo Video")[:80]
    font_name = "Arial" if os.name == "nt" else "DejaVu-Sans"

    clips = []
    final_video = None
    try:
        if is_v2:
            bg = ColorClip(size=(720, 1280), color=(237, 28, 36), duration=duration)
            title = (
                TextClip(text="Prudential", font_size=50, color="white", font=font_name, size=(600, None))
                .with_position(("center", 360))
                .with_duration(duration)
            )
            subtitle = (
                TextClip(text=prompt_text, font_size=28, color="white", font=font_name, size=(600, None), method="caption")
                .with_position("center")
                .with_duration(duration)
                .with_start(0.5)
            )
            tagline = (
                TextClip(text="For every life, we are partners", font_size=24, color="white", font=font_name, size=(600, None))
                .with_position(("center", 860))
                .with_duration(duration)
                .with_start(1.0)
            )
            clips = [bg, title, subtitle, tagline]
            final_video = CompositeVideoClip(clips)
            final_video.write_videofile(output_path, fps=24, codec="libx264", audio=False, logger=None, preset="ultrafast")
        else:
            bg = ColorClip(size=(720, 1280), color=(237, 28, 36), duration=duration)
            title = (
                TextClip("Prudential", fontsize=50, color="white", font=font_name, size=(600, None))
                .set_position(("center", 360))
                .set_duration(duration)
            )
            subtitle = (
                TextClip(prompt_text, fontsize=28, color="white", font=font_name, size=(600, None), method="caption")
                .set_position("center")
                .set_duration(duration)
                .set_start(0.5)
            )
            tagline = (
                TextClip("For every life, we are partners", fontsize=24, color="white", font=font_name, size=(600, None))
                .set_position(("center", 860))
                .set_duration(duration)
                .set_start(1.0)
            )
            clips = [bg, title, subtitle, tagline]
            final_video = CompositeVideoClip(clips)
            final_video.write_videofile(output_path, fps=24, codec="libx264", audio=False, verbose=False, logger=None, preset="ultrafast")
    finally:
        if final_video is not None:
            final_video.close()
        for clip in clips:
            clip.close()


def generate_mock_video(prompt_data: dict, output_path: str = "outputs/mock_output.mp4") -> str:
    """
    Creates a mock branded video in `output_path` using MoviePy, falling back
    to the bundled sample video if MoviePy/ImageMagick is unavailable.
    """
    logger.info("[MOCK] Creating branded demo video...")
    logger.info("[MOCK] Prompt: %s...", prompt_data.get("prompt", "")[:80])

    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    try:
        _render_moviepy_video(prompt_data, output_path)
        logger.info("[MOCK] Rendered video with MoviePy: %s", output_path)
        return output_path
    except Exception as exc:
        logger.warning("[MOCK] MoviePy unavailable or failed (%s); checking bundled sample.", exc)

    if SAMPLE_VIDEO_PATH.exists():
        time.sleep(0.5)
        shutil.copy2(SAMPLE_VIDEO_PATH, output_path)
        logger.info("[MOCK] Copied bundled sample video to: %s", output_path)
        return output_path

    raise MockVideoGenerationError(
        "Mock video generation failed: MoviePy could not render and no bundled Sample.mp4 was found."
    )


def is_mock_mode() -> bool:
    """Returns True if MOCK_MODE=true is set in the environment."""
    return os.getenv("MOCK_MODE", "false").strip().lower() in ("true", "1", "yes", "on")
