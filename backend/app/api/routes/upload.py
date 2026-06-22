from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import get_db
from app.models.job import Job, JobStatus
from app.pipeline.orchestrator import run_pipeline
from app.services.video_processing.extractor import VideoProcessingError, get_duration_seconds

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv", ".avi"}


class UploadResponse(BaseModel):
    job_id: str
    status: JobStatus


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    db: Session = Depends(get_db),
) -> UploadResponse:
    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{extension}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    job_id = str(uuid4())
    dest_path = settings.UPLOAD_DIR / f"{job_id}{extension}"

    bytes_written = 0
    chunk_size = 1024 * 1024
    with open(dest_path, "wb") as out_file:
        while chunk := await file.read(chunk_size):
            bytes_written += len(chunk)
            if bytes_written > max_bytes:
                out_file.close()
                dest_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=400,
                    detail=f"File exceeds the {settings.MAX_UPLOAD_MB}MB limit.",
                )
            out_file.write(chunk)

    try:
        duration_seconds = await get_duration_seconds(dest_path)
    except VideoProcessingError as exc:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not read video file: {exc}") from exc

    if duration_seconds > settings.MAX_VIDEO_MINUTES * 60:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Video is too long. Max length is {settings.MAX_VIDEO_MINUTES} minutes.",
        )

    job = Job(
        id=job_id,
        status=JobStatus.PENDING,
        video_filename=file.filename or dest_path.name,
        video_path=str(dest_path),
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(run_pipeline, job_id)

    return UploadResponse(job_id=job_id, status=job.status)
