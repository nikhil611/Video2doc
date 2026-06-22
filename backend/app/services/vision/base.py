from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FrameDescription:
    timestamp_seconds: float
    description: str


class VisionProvider(ABC):
    """Adapter interface for describing a single video keyframe image."""

    @abstractmethod
    async def describe_frame(self, image_path: Path, timestamp_seconds: float) -> FrameDescription:
        """Return a short plain-text description of what's visible in the frame."""
        raise NotImplementedError
