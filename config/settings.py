# config/settings.py
# Application settings — loads from config/.env automatically.

import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = Path(__file__).resolve().parent / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


def _env_bool(key: str, default: bool = False) -> bool:
    val = os.getenv(key)
    if val is None:
        return default
    return val.strip().lower() in ("true", "1", "yes", "on")


def _env_list(key: str, default: list[str]) -> list[str]:
    val = os.getenv(key)
    if not val:
        return default
    return [item.strip() for item in val.split(",") if item.strip()]


class Settings(BaseModel):
    # Video provider: "runway" or "veo"
    video_provider: str = Field(default_factory=lambda: os.getenv("VIDEO_PROVIDER", "runway").lower())
    runway_api_key: str = Field(default_factory=lambda: os.getenv("RUNWAY_API_KEY", ""))
    gemini_api_key: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    mock_mode: bool = Field(default_factory=lambda: _env_bool("MOCK_MODE", False))

    # Server
    host: str = Field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = Field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    reload: bool = Field(default_factory=lambda: _env_bool("RELOAD", True))
    cors_origins: list[str] = Field(
        default_factory=lambda: _env_list(
            "CORS_ORIGINS",
            ["http://localhost:8000", "http://127.0.0.1:8000"],
        )
    )

    # Output storage
    output_dir: Path = Field(
        default_factory=lambda: Path(os.getenv("OUTPUT_DIR", str(PROJECT_ROOT / "outputs")))
    )
    max_output_files: int = Field(default_factory=lambda: int(os.getenv("MAX_OUTPUT_FILES", "50")))


def get_settings() -> Settings:
    """Builds a fresh Settings instance from current environment variables."""
    return Settings()


settings = Settings()
