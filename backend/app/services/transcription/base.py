from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str


@dataclass
class TranscriptionResult:
    full_text: str
    segments: list[TranscriptSegment]


class TranscriptionProvider(ABC):
    """Adapter interface for turning an audio file into a timestamped transcript."""

    @abstractmethod
    async def transcribe(self, audio_path: Path) -> TranscriptionResult:
        """Transcribe the audio file at `audio_path` and return text + timestamped segments."""
        raise NotImplementedError
