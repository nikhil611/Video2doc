from pathlib import Path

import httpx

from app.config import settings
from app.services.transcription.base import TranscriptionProvider, TranscriptionResult, TranscriptSegment

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


class GroqWhisperProvider(TranscriptionProvider):
    """Calls Groq's hosted Whisper endpoint (OpenAI-compatible) over HTTP."""

    def __init__(self) -> None:
        if not settings.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.TRANSCRIPTION_MODEL

    async def transcribe(self, audio_path: Path) -> TranscriptionResult:
        async with httpx.AsyncClient(timeout=120.0) as client:
            with open(audio_path, "rb") as audio_file:
                response = await client.post(
                    GROQ_TRANSCRIPTION_URL,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files={"file": (audio_path.name, audio_file, "audio/wav")},
                    data={
                        "model": self.model,
                        "response_format": "verbose_json",
                    },
                )
        if response.status_code != 200:
            raise RuntimeError(
                f"Groq transcription failed ({response.status_code}): {response.text}"
            )

        payload = response.json()
        segments = [
            TranscriptSegment(
                start=float(seg.get("start", 0.0)),
                end=float(seg.get("end", 0.0)),
                text=str(seg.get("text", "")).strip(),
            )
            for seg in payload.get("segments", [])
        ]
        return TranscriptionResult(full_text=payload.get("text", "").strip(), segments=segments)
