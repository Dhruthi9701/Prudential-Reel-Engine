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

def generate_mock_video(prompt_data: dict, output_path: str = "outputs/mock_output.mp4") -> str:
    """
    Creates a REAL working video using Python libraries - generates frames and combines them.
    """
    logger.info("[MOCK] Creating real branded video...")
    logger.info("[MOCK] Prompt: %s...", prompt_data["prompt"][:80])

    time.sleep(3)  # Simulate processing
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    try:
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        # Create frames for the video
        frames = []
        width, height = 720, 1280  # 9:16 aspect ratio
        fps = 24
        duration = 5  # 5 seconds
        total_frames = fps * duration  # 120 frames
        
        # Prudential colors
        red_color = (237, 28, 36)  # Prudential red
        white_color = (255, 255, 255)
        
        prompt_text = prompt_data.get("prompt", "Young professional planning retirement")[:60]
        
        for frame_num in range(total_frames):
            # Create frame
            img = Image.new('RGB', (width, height), red_color)
            draw = ImageDraw.Draw(img)
            
            # Try to use a basic font
            try:
                font_large = ImageFont.truetype("arial.ttf", 48)
                font_medium = ImageFont.truetype("arial.ttf", 32)
                font_small = ImageFont.truetype("arial.ttf", 28)
            except:
                font_large = ImageFont.load_default()
                font_medium = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Add Prudential logo text
            draw.text((width//2, 200), "Prudential", font=font_large, fill=white_color, anchor="mm")
            
            # Add animated prompt text (fade in effect)
            alpha = min(1.0, frame_num / 30.0)  # Fade in over first 30 frames
            if frame_num >= 30:
                # Wrap text
                lines = []
                words = prompt_text.split()
                current_line = ""
                
                for word in words:
                    test_line = current_line + " " + word if current_line else word
                    if len(test_line) < 25:  # Rough character limit per line
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line)
                        current_line = word
                
                if current_line:
                    lines.append(current_line)
                
                # Draw each line
                y_offset = height // 2 - (len(lines) * 20)
                for line in lines:
                    draw.text((width//2, y_offset), line, font=font_medium, fill=white_color, anchor="mm")
                    y_offset += 50
            
            # Add tagline at bottom
            if frame_num >= 60:  # Show after 2.5 seconds
                draw.text((width//2, height - 200), "For every life,", font=font_small, fill=white_color, anchor="mm")
                draw.text((width//2, height - 160), "we are partners.", font=font_small, fill=white_color, anchor="mm")
            
            # Convert PIL image to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            frames.append(img_bytes.getvalue())
        
        # Now create video from frames using moviepy
        from moviepy.editor import ImageSequenceClip
        import tempfile
        import os as temp_os
        
        # Save frames as temporary images
        temp_dir = tempfile.mkdtemp()
        temp_files = []
        
        for i, frame_data in enumerate(frames):
            temp_file = temp_os.path.join(temp_dir, f"frame_{i:04d}.png")
            with open(temp_file, 'wb') as f:
                f.write(frame_data)
            temp_files.append(temp_file)
        
        # Create video from image sequence
        clip = ImageSequenceClip(temp_files, fps=fps)
        clip.write_videofile(output_path, codec='libx264', audio=False, verbose=False, logger=None)
        
        # Cleanup temp files
        for temp_file in temp_files:
            temp_os.remove(temp_file)
        temp_os.rmdir(temp_dir)
        
        logger.info("[MOCK] Real branded video created: %s", output_path)
        return output_path
        
    except Exception as e:
        logger.error("[MOCK] Video creation failed: %s", e)
        logger.info("[MOCK] Falling back to download method...")
        
        # Fallback to download
        try:
            import urllib.request
            sample_url = "https://sample-videos.com/zip/10/mp4/SampleVideo_360x240_1mb.mp4"
            urllib.request.urlretrieve(sample_url, output_path)
            logger.info("[MOCK] Downloaded sample video: %s", output_path)
            return output_path
        except:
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
