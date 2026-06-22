from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.job import Job, JobStatus

router = APIRouter()


class StatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    error_message: str | None = None


@router.get("/status/{job_id}", response_model=StatusResponse)
async def get_status(job_id: str, db: Session = Depends(get_db)) -> StatusResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return StatusResponse(job_id=job.id, status=job.status, error_message=job.error_message)
