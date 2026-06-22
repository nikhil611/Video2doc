"""
The ONLY module allowed to read os.environ / .env directly.
Every other module imports `settings` from here.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR.parent / ".env")


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


class Settings:
    # Transcription
    TRANSCRIPTION_PROVIDER: str = os.environ.get("TRANSCRIPTION_PROVIDER", "groq")
    TRANSCRIPTION_MODEL: str = os.environ.get("TRANSCRIPTION_MODEL", "whisper-large-v3-turbo")
    GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")

    # Vision
    VISION_PROVIDER: str = os.environ.get("VISION_PROVIDER", "gemini")
    VISION_MODEL: str = os.environ.get("VISION_MODEL", "gemini-2.0-flash")
    GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "")

    # Doc generation LLM
    DOC_LLM_PROVIDER: str = os.environ.get("DOC_LLM_PROVIDER", "groq")
    DOC_LLM_MODEL: str = os.environ.get("DOC_LLM_MODEL", "llama-3.3-70b-versatile")
    DOC_LLM_FALLBACK_MODEL: str = os.environ.get("DOC_LLM_FALLBACK_MODEL", "gpt-oss-120b")

    # Database
    DATABASE_URL: str = os.environ.get("DATABASE_URL", "sqlite:///./video2docs.db")

    # Limits
    MAX_UPLOAD_MB: int = int(os.environ.get("MAX_UPLOAD_MB", "300"))
    MAX_VIDEO_MINUTES: int = int(os.environ.get("MAX_VIDEO_MINUTES", "10"))
    MAX_KEYFRAMES: int = int(os.environ.get("MAX_KEYFRAMES", "12"))

    # Storage paths
    UPLOAD_DIR: Path = _resolve_path(os.environ.get("UPLOAD_DIR", "../storage/uploads"))
    TEMP_DIR: Path = _resolve_path(os.environ.get("TEMP_DIR", "../storage/temp"))
    DOCS_OUTPUT_DIR: Path = _resolve_path(os.environ.get("DOCS_OUTPUT_DIR", "../docs_output"))

    # CORS
    FRONTEND_ORIGIN: str = os.environ.get("FRONTEND_ORIGIN", "http://localhost:3000")


settings = Settings()
