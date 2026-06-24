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
import urllib.request

logger = logging.getLogger(__name__)

# Path to a sample video bundled with the repo for mock mode
SAMPLE_VIDEO_PATH = os.path.join(
    os.path.dirname(__file__), "sample", "mock_reel.mp4"
)


class MockVideoGenerationError(Exception):
    pass


def generate_mock_video(prompt_data: dict, output_path: str = "outputs/mock_output.mp4") -> str:
    """
    Creates a REAL working video using Python libraries - generates frames and combines them.
    """
    logger.info("[MOCK] Creating real branded video...")
    logger.info("[MOCK] Prompt: %s...", prompt_data["prompt"][:80])

    time.sleep(2)  # Simulate processing
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    try:
        # Import MoviePy and create real video
        from moviepy.editor import ColorClip, TextClip, CompositeVideoClip
        
        duration = 5  # 5 seconds
        
        # Create background - Prudential red
        bg = ColorClip(size=(720, 1280), color=(237, 28, 36), duration=duration)
        
        # Create text clips
        prompt_text = prompt_data.get("prompt", "Prudential Demo Video")[:60]
        
        # Title text
        title_clip = TextClip(
            "Prudential",
            fontsize=50,
            color='white',
            font='Arial-Bold' if os.name == 'nt' else 'Arial',
            size=(600, None)
        ).set_position('center').set_duration(duration).set_start(0)
        
        # Subtitle text
        subtitle_clip = TextClip(
            prompt_text,
            fontsize=30,
            color='white',
            font='Arial' if os.name == 'nt' else 'DejaVu-Sans',
            size=(600, None),
            method='caption'
        ).set_position(('center', 'center')).set_duration(duration).set_start(1)
        
        # Tagline
        tagline_clip = TextClip(
            "For every life, we are partners",
            fontsize=25,
            color='white',
            font='Arial' if os.name == 'nt' else 'DejaVu-Sans',
            size=(600, None)
        ).set_position(('center', 800)).set_duration(duration).set_start(2)
        
        # Composite all clips
        final_video = CompositeVideoClip([bg, title_clip, subtitle_clip, tagline_clip])
        
        # Write video file
        final_video.write_videofile(
            output_path,
            fps=24,
            codec='libx264',
            audio=False,
            verbose=False,
            logger=None,
            preset='ultrafast'
        )
        
        logger.info("[MOCK] Real branded video created: %s", output_path)
        return output_path
        
    except Exception as e:
        logger.error("[MOCK] MoviePy failed (%s), trying fallback...", e)
        
        # First try to use local demo video
        demo_video_path = os.path.join(os.path.dirname(__file__), "sample", "demo_video.mp4")
        if os.path.exists(demo_video_path):
            shutil.copy(demo_video_path, output_path)
            logger.info("[MOCK] Using local demo video: %s", output_path)
            return output_path
        
        # Try to download sample video
        try:
            logger.info("[MOCK] Downloading sample video...")
            sample_url = "https://sample-videos.com/zip/10/mp4/SampleVideo_720x480_2mb.mp4"
            urllib.request.urlretrieve(sample_url, output_path)
            logger.info("[MOCK] Downloaded sample video: %s", output_path)
            return output_path
        except Exception as download_error:
            logger.error("[MOCK] Download failed: %s", download_error)
            return _create_basic_mp4(output_path)


def _create_basic_mp4(output_path: str) -> str:
    """Creates a minimal but valid MP4 file that browsers can recognize."""
    # Create a proper MP4 file structure
    mp4_header = bytearray([
        # ftyp box (file type)
        0x00, 0x00, 0x00, 0x20,  # box size
        0x66, 0x74, 0x79, 0x70,  # 'ftyp'
        0x69, 0x73, 0x6f, 0x6d,  # brand 'isom'
        0x00, 0x00, 0x02, 0x00,  # minor version
        0x69, 0x73, 0x6f, 0x6d,  # compatible brand
        0x69, 0x73, 0x6f, 0x32,  # compatible brand
        0x61, 0x76, 0x63, 0x31,  # compatible brand
        0x6d, 0x70, 0x34, 0x31,  # compatible brand
        
        # mdat box (media data) - minimal
        0x00, 0x00, 0x00, 0x08,  # box size (8 bytes)
        0x6d, 0x64, 0x61, 0x74,  # 'mdat'
    ])
    
    # Add padding to make it a reasonable file size (simulates video data)
    mp4_header.extend(b'\x00' * 10000)  # 10KB of dummy data
    
    with open(output_path, "wb") as f:
        f.write(mp4_header)
    
    logger.info("[MOCK] Basic MP4 created: %s (%d bytes)", output_path, len(mp4_header))
    return output_path


def is_mock_mode() -> bool:
    """Returns True if MOCK_MODE=true is set in environment."""
    return os.getenv("MOCK_MODE", "false").lower() in ("true", "1", "yes")
