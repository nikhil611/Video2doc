from app.config import settings
from app.services.transcription.base import TranscriptionProvider


def get_transcription_provider() -> TranscriptionProvider:
    provider = settings.TRANSCRIPTION_PROVIDER.lower()
    if provider == "groq":
        from app.services.transcription.groq_whisper import GroqWhisperProvider

        return GroqWhisperProvider()
    raise ValueError(f"Unknown TRANSCRIPTION_PROVIDER: {provider}")
