# src/main.py
# FastAPI backend for Prudential Reel Engine

import logging
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config.settings import PROJECT_ROOT, settings
from src.brand.brand_config import PRUDENTIAL_BRAND
from src.prompt.prompt_builder import build_video_prompt, get_prompt_preview, validate_idea
from src.video.mock_generator import is_mock_mode
from src.video.video_generator import VideoGenerationError, check_api_key, generate_video

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

UI_DIR = PROJECT_ROOT / "src" / "ui"
SAMPLE_DIR = PROJECT_ROOT / "src" / "video" / "sample"
OUTPUT_DIR = Path(settings.output_dir)

app = FastAPI(
    title="Prudential Reel Engine",
    description=(
        "AI-powered branded short-video generator for Prudential PLC. "
        "Turns a marketing idea into a brand-compliant vertical video reel."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

if UI_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")

if SAMPLE_DIR.is_dir():
    app.mount("/sample", StaticFiles(directory=str(SAMPLE_DIR)), name="sample")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _cleanup_old_outputs(output_dir: Path, max_files: int) -> None:
    """Removes oldest generated MP4 files if count exceeds `max_files`."""
    if max_files <= 0 or not output_dir.is_dir():
        return
    files = sorted(
        (p for p in output_dir.glob("reel_*.mp4") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
    )
    excess = len(files) - max_files
    for old_file in files[: max(0, excess)]:
        try:
            old_file.unlink()
        except OSError as exc:
            logger.warning("Could not remove old output %s: %s", old_file, exc)


# ── Request / Response models ─────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    idea: str

    model_config = {
        "json_schema_extra": {
            "example": {"idea": "a family planning for their children's future"}
        }
    }


class GenerateResponse(BaseModel):
    video_url: str
    prompt_used: str
    duration: int
    status: str


class PreviewResponse(BaseModel):
    idea: str
    branded_prompt: str


class HealthResponse(BaseModel):
    status: str
    service: str
    api_key_set: bool
    mock_mode: bool
    provider: str


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def serve_ui():
    """Serves the main frontend UI."""
    index_path = UI_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend UI not found.")
    return FileResponse(str(index_path))


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health():
    """Health check — confirms the service is running and reports provider/key status."""
    return HealthResponse(
        status="ok",
        service="Prudential Reel Engine",
        api_key_set=check_api_key(),
        mock_mode=is_mock_mode(),
        provider=os.getenv("VIDEO_PROVIDER", settings.video_provider).lower(),
    )


@app.get("/brand", tags=["Brand"])
def get_brand():
    """Returns the full Prudential brand configuration as JSON."""
    return PRUDENTIAL_BRAND


@app.get("/preview", response_model=PreviewResponse, tags=["Generate"])
def preview_prompt(idea: str = Query(..., description="Your raw marketing idea")):
    """
    Returns the branded prompt that would be sent to the video AI — without making an API call.
    """
    is_valid, error = validate_idea(idea)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    return PreviewResponse(
        idea=idea,
        branded_prompt=get_prompt_preview(idea),
    )


@app.post("/generate", response_model=GenerateResponse, tags=["Generate"])
def generate_reel(request: GenerateRequest):
    """
    Core endpoint — takes a marketing idea and returns a Prudential-branded video.
    """
    is_valid, error = validate_idea(request.idea)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    prompt_data = build_video_prompt(request.idea)
    logger.info("Generating reel for idea: %s", request.idea[:80])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"reel_{uuid.uuid4().hex[:8]}.mp4"
    output_path = OUTPUT_DIR / filename

    try:
        saved_path = generate_video(prompt_data, output_path=str(output_path))
    except VideoGenerationError as exc:
        logger.error("Video generation failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    _cleanup_old_outputs(OUTPUT_DIR, settings.max_output_files)

    return GenerateResponse(
        video_url=f"/outputs/{os.path.basename(saved_path)}",
        prompt_used=prompt_data["prompt"],
        duration=prompt_data["duration"],
        status="success",
    )


@app.get("/outputs/{filename}", tags=["Media"], include_in_schema=False)
def serve_video(filename: str):
    """Serves a generated video file."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    path = OUTPUT_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Video not found.")

    return FileResponse(str(path), media_type="video/mp4")
