# src/main.py
# FastAPI backend for Prudential Reel Engine
#
# Endpoints:
#   GET  /           → serves the frontend UI
#   GET  /health     → health check (used for uptime monitoring)
#   GET  /brand      → returns full Prudential brand config as JSON
#   GET  /preview    → returns the branded prompt for a given idea (no API call)
#   POST /generate   → takes an idea, calls Veo, returns video URL
#   GET  /outputs/{filename} → serves generated video files
#
# Run with:  python scripts/run.py   (or uvicorn src.main:app --reload)

import os
import uuid
import logging

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from src.brand.brand_config import PRUDENTIAL_BRAND
from src.prompt.prompt_builder import build_video_prompt, validate_idea, get_prompt_preview
from src.video.video_generator import generate_video, VideoGenerationError, check_api_key

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

# ── App setup ─────────────────────────────────────────────────────────────────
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
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
app.mount("/static", StaticFiles(directory="src/ui"), name="static")

# Serve sample videos
app.mount("/sample", StaticFiles(directory="src/video/sample"), name="sample")

# Ensure output folder exists on startup
os.makedirs("outputs", exist_ok=True)


# ── Request / Response models ─────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    idea: str

    class Config:
        json_schema_extra = {
            "example": {"idea": "a family planning for their children's future"}
        }


class GenerateResponse(BaseModel):
    video_url:   str
    prompt_used: str
    duration:    int
    status:      str


class PreviewResponse(BaseModel):
    idea:         str
    branded_prompt: str


class HealthResponse(BaseModel):
    status:      str
    service:     str
    api_key_set: bool


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def serve_ui():
    """Serves the main frontend UI."""
    return FileResponse("src/ui/index.html")


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health():
    """Health check — confirms the service is running and whether the API key is set."""
    return HealthResponse(
        status="ok",
        service="Prudential Reel Engine",
        api_key_set=check_api_key(),
    )


@app.get("/brand", tags=["Brand"])
def get_brand():
    """Returns the full Prudential brand configuration as JSON."""
    return PRUDENTIAL_BRAND


@app.get("/preview", response_model=PreviewResponse, tags=["Generate"])
def preview_prompt(idea: str = Query(..., description="Your raw marketing idea")):
    """
    Returns the branded prompt that would be sent to Veo — without making an API call.
    Useful for testing or showing users what the brand injection does.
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

    Flow:
      1. Validate idea
      2. Inject Prudential brand context → full Veo prompt
      3. Call Google Veo via Gemini API
      4. Save video to /outputs/
      5. Return video URL + metadata
    """
    # 1. Validate
    is_valid, error = validate_idea(request.idea)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    # 2. Build branded prompt
    prompt_data = build_video_prompt(request.idea)
    logger.info("Generating reel for idea: %s", request.idea[:80])

    # 3. Generate video
    filename = f"outputs/reel_{uuid.uuid4().hex[:8]}.mp4"
    try:
        saved_path = generate_video(prompt_data, output_path=filename)
    except VideoGenerationError as exc:
        logger.error("Video generation failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    # 4. Return response
    return GenerateResponse(
        video_url=f"/{saved_path}",
        prompt_used=prompt_data["prompt"],
        duration=prompt_data["duration"],
        status="success",
    )


@app.get("/outputs/{filename}", tags=["Media"], include_in_schema=False)
def serve_video(filename: str):
    """Serves a generated video file."""
    # Sanitize filename — no path traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    path = f"outputs/{filename}"
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Video not found.")

    return FileResponse(path, media_type="video/mp4")
