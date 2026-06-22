from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.document import Document
from app.models.job import Job, JobStatus
from app.pipeline.orchestrator import run_pipeline

router = APIRouter()


class DocResponse(BaseModel):
    job_id: str
    project_name: str | None = None
    markdown_content: str


class RetryResponse(BaseModel):
    job_id: str
    status: JobStatus


@router.get("/docs/{job_id}", response_model=DocResponse)
async def get_document(job_id: str, db: Session = Depends(get_db)) -> DocResponse:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status != JobStatus.DONE:
        raise HTTPException(status_code=409, detail=f"Job is not done yet (status: {job.status}).")

    document = db.query(Document).filter(Document.job_id == job_id).one_or_none()
    if document is None or document.markdown_content is None:
        raise HTTPException(status_code=404, detail="No document found for this job.")

    return DocResponse(
        job_id=job_id,
        project_name=document.project_name,
        markdown_content=document.markdown_content,
    )


@router.post("/docs/{job_id}/retry", response_model=RetryResponse)
async def retry_job(job_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> RetryResponse:
    """
    Re-runs the pipeline for a failed job. Already-completed steps (transcript, frame
    descriptions, structured summary) are cached on the Document row and skipped, so this
    only retries the step that actually failed.
    """
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status != JobStatus.FAILED:
        raise HTTPException(status_code=409, detail="Only failed jobs can be retried.")

    job.error_message = None
    job.status = JobStatus.PENDING
    db.commit()

    background_tasks.add_task(run_pipeline, job_id)

    return RetryResponse(job_id=job_id, status=job.status)
