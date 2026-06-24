# config/settings.py
# Application settings — loads from config/.env automatically.
# Uses pydantic-settings for type-safe env var handling.

from pydantic_settings import BaseSettings
from pathlib import Path

ENV_FILE = Path(__file__).parent / ".env"


class Settings(BaseSettings):
    # Gemini / Veo API
    gemini_api_key: str = ""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True              # Set to False in production

    # Output storage
    output_dir: str = "outputs"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = False       # GEMINI_API_KEY and gemini_api_key both work


settings = Settings()
