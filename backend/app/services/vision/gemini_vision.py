import base64
from pathlib import Path

import httpx

from app.config import settings
from app.services.vision.base import FrameDescription, VisionProvider

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

FRAME_PROMPT = (
    "You are looking at a single frame from a screen-recorded software demo video. "
    "In 2-3 short, plain sentences, describe what is visible: code, a UI screen, a terminal, "
    "a diagram, or something else. Mention any visible app names, languages, frameworks, or "
    "tools if you can identify them. Be concise and factual, no speculation."
)


class GeminiVisionProvider(VisionProvider):
    """Calls Google Gemini's generateContent endpoint over HTTP with an inline image."""

    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not set. Add it to your .env file.")
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.VISION_MODEL

    async def describe_frame(self, image_path: Path, timestamp_seconds: float) -> FrameDescription:
        image_bytes = image_path.read_bytes()
        image_b64 = base64.b64encode(image_bytes).decode("ascii")

        url = f"{GEMINI_BASE_URL}/{self.model}:generateContent"
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": FRAME_PROMPT},
                        {"inline_data": {"mime_type": "image/jpeg", "data": image_b64}},
                    ]
                }
            ]
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                url,
                params={"key": self.api_key},
                json=body,
            )
        if response.status_code != 200:
            raise RuntimeError(f"Gemini vision call failed ({response.status_code}): {response.text}")

        payload = response.json()
        try:
            text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError):
            text = "(no description returned)"

        return FrameDescription(timestamp_seconds=timestamp_seconds, description=text)
