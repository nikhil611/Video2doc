"""
ffmpeg-only video/audio processing. No frame is ever decoded into Python memory:
ffmpeg writes audio and keyframes straight to temp files, which are read and
deleted by the caller once each step (transcription / vision) consumes them.
"""
import asyncio
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.config import settings


class VideoProcessingError(RuntimeError):
    pass


@dataclass
class Keyframe:
    path: Path
    timestamp_seconds: float


def _require_binary(name: str) -> None:
    if shutil.which(name) is None:
        raise VideoProcessingError(
            f"'{name}' was not found on PATH. Install ffmpeg and make sure it's on PATH."
        )


def _run_blocking(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True)


async def _run(cmd: list[str]) -> None:
    # Runs ffmpeg in a thread rather than via asyncio.create_subprocess_exec:
    # uvicorn's --reload mode forces Windows onto SelectorEventLoop, which
    # cannot launch subprocesses at all (raises NotImplementedError).
    result = await asyncio.to_thread(_run_blocking, cmd)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr.decode(errors="ignore")[-2000:])


async def get_duration_seconds(video_path: Path) -> float:
    _require_binary("ffprobe")
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        str(video_path),
    ]
    result = await asyncio.to_thread(_run_blocking, cmd)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr.decode(errors="ignore")[-2000:])
    data = json.loads(result.stdout.decode())
    return float(data["format"]["duration"])


async def extract_audio(video_path: Path, job_id: str) -> Path:
    """Extract the audio track to a single mono 16kHz WAV file, sized for transcription APIs."""
    _require_binary("ffmpeg")
    job_temp_dir = settings.TEMP_DIR / job_id
    job_temp_dir.mkdir(parents=True, exist_ok=True)
    audio_path = job_temp_dir / "audio.wav"

    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-f", "wav",
        str(audio_path),
    ]
    await _run(cmd)
    return audio_path


async def extract_keyframes(video_path: Path, job_id: str) -> list[Keyframe]:
    """
    Extract a sparse set of keyframes: roughly one every 10-15 seconds,
    capped at settings.MAX_KEYFRAMES regardless of video length.
    """
    _require_binary("ffmpeg")
    duration = await get_duration_seconds(video_path)

    interval = 12.0  # seconds, midpoint of the 10-15s target
    frame_count = max(1, min(settings.MAX_KEYFRAMES, int(duration // interval) + 1))
    if frame_count > 1:
        interval = duration / frame_count

    job_temp_dir = settings.TEMP_DIR / job_id / "frames"
    job_temp_dir.mkdir(parents=True, exist_ok=True)

    timestamps = [min(i * interval, max(duration - 0.5, 0)) for i in range(frame_count)]

    keyframes: list[Keyframe] = []
    for index, ts in enumerate(timestamps):
        frame_path = job_temp_dir / f"frame_{index:03d}.jpg"
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", f"{ts:.3f}",
            "-i", str(video_path),
            "-frames:v", "1",
            "-q:v", "3",
            str(frame_path),
        ]
        await _run(cmd)
        if frame_path.exists():
            keyframes.append(Keyframe(path=frame_path, timestamp_seconds=ts))

    return keyframes


def cleanup_job_temp_files(job_id: str) -> None:
    job_temp_dir = settings.TEMP_DIR / job_id
    if job_temp_dir.exists():
        shutil.rmtree(job_temp_dir, ignore_errors=True)
