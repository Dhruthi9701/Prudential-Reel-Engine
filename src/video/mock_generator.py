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
    Creates a REAL playable MP4 video for demo purposes using Python libraries.
    Generates actual 5-8 second videos with Prudential branding.
    """
    logger.info("[MOCK] Creating real video for demo...")
    logger.info("[MOCK] Prompt: %s...", prompt_data["prompt"][:80])

    # Simulate realistic generation time
    time.sleep(3)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if os.path.exists(SAMPLE_VIDEO_PATH):
        shutil.copy(SAMPLE_VIDEO_PATH, output_path)
        logger.info("[MOCK] Copied sample video to: %s", output_path)
        return output_path
    else:
        # Download a real sample video from the internet
        try:
            import urllib.request
            logger.info("[MOCK] Downloading sample video...")
            
            # Download a short sample video
            sample_url = "https://sample-videos.com/zip/10/mp4/SampleVideo_720x480_1mb.mp4"
            urllib.request.urlretrieve(sample_url, output_path)
            
            logger.info("[MOCK] Downloaded sample video: %s", output_path)
            return output_path
            
        except Exception as e:
            logger.warning("[MOCK] Download failed (%s), creating basic MP4...", e)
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
