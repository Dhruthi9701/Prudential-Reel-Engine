#!/usr/bin/env python3
# scripts/run.py
# One-command server startup. Run from the project root:
#   python scripts/run.py

import os
import sys
import subprocess

# Must be run from project root so imports resolve correctly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

# Load .env before starting
from dotenv import load_dotenv
load_dotenv(os.path.join(ROOT, "config", ".env"))

import uvicorn

from config.settings import settings

if __name__ == "__main__":
    print("=" * 55)
    print("  Prudential Reel Engine — starting server")
    print(f"  http://{settings.host}:{settings.port}")
    print(f"  API docs: http://{settings.host}:{settings.port}/api/docs")
    print("=" * 55)

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level="info",
    )
