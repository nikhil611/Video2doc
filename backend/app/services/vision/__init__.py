from app.config import settings
from app.services.vision.base import VisionProvider


def get_vision_provider() -> VisionProvider:
    provider = settings.VISION_PROVIDER.lower()
    if provider == "gemini":
        from app.services.vision.gemini_vision import GeminiVisionProvider

        return GeminiVisionProvider()
    raise ValueError(f"Unknown VISION_PROVIDER: {provider}")
