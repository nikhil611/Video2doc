import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import SessionLocal
from app.models.document import Document
from app.models.job import Job, JobStatus
from app.prompts.doc_template import (
    DOC_WRITING_SYSTEM_PROMPT,
    DOC_WRITING_USER_PROMPT_TEMPLATE,
    EXTRACTION_SYSTEM_PROMPT,
    EXTRACTION_USER_PROMPT_TEMPLATE,
)
from app.services.doc_generation import get_doc_llm_provider
from app.services.transcription import get_transcription_provider
from app.services.video_processing import extractor
from app.services.vision import get_vision_provider


def _set_status(db: Session, job: Job, status: JobStatus, error_message: str | None = None) -> None:
    job.status = status
    job.error_message = error_message
    db.commit()


def _get_or_create_document(db: Session, job_id: str) -> Document:
    document = db.query(Document).filter(Document.job_id == job_id).one_or_none()
    if document is None:
        document = Document(job_id=job_id)
        db.add(document)
        db.commit()
    return document


async def run_pipeline(job_id: str) -> None:
    """
    Runs (or resumes) the full pipeline for a job. Each step's output is persisted to the
    Document row as soon as it's produced, so calling this again after a failure skips
    already-completed steps instead of starting over.
    """
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if job is None:
            return

        document = _get_or_create_document(db, job_id)
        video_path = Path(job.video_path)

        try:
            if document.transcript is None:
                _set_status(db, job, JobStatus.TRANSCRIBING)
                audio_path = await extractor.extract_audio(video_path, job_id)
                transcript_result = await get_transcription_provider().transcribe(audio_path)
                document.transcript = transcript_result.full_text or "(no speech detected)"
                db.commit()

            if document.frame_descriptions is None:
                _set_status(db, job, JobStatus.ANALYZING_VISUALS)
                keyframes = await extractor.extract_keyframes(video_path, job_id)
                vision_provider = get_vision_provider()
                frame_descriptions = [
                    await vision_provider.describe_frame(frame.path, frame.timestamp_seconds)
                    for frame in keyframes
                ]
                document.frame_descriptions = json.dumps(
                    [
                        {"timestamp_seconds": fd.timestamp_seconds, "description": fd.description}
                        for fd in frame_descriptions
                    ]
                )
                db.commit()

            if document.structured_summary is None:
                _set_status(db, job, JobStatus.GENERATING_DOC)
                frame_descriptions_list = json.loads(document.frame_descriptions)
                frame_descriptions_text = (
                    "\n".join(
                        f"[{fd['timestamp_seconds']:.1f}s] {fd['description']}"
                        for fd in frame_descriptions_list
                    )
                    or "(no keyframes captured)"
                )
                extraction_response = await get_doc_llm_provider().complete(
                    system_prompt=EXTRACTION_SYSTEM_PROMPT,
                    user_prompt=EXTRACTION_USER_PROMPT_TEMPLATE.format(
                        transcript=document.transcript,
                        frame_descriptions=frame_descriptions_text,
                    ),
                )
                structured_summary = _parse_json_response(extraction_response)
                document.project_name = structured_summary.get("project_name")
                document.structured_summary = json.dumps(structured_summary)
                db.commit()

            if document.markdown_content is None:
                _set_status(db, job, JobStatus.GENERATING_DOC)
                structured_summary = json.loads(document.structured_summary)
                markdown_content = await get_doc_llm_provider().complete(
                    system_prompt=DOC_WRITING_SYSTEM_PROMPT,
                    user_prompt=DOC_WRITING_USER_PROMPT_TEMPLATE.format(
                        structured_summary=json.dumps(structured_summary, indent=2),
                    ),
                )
                output_path = settings.DOCS_OUTPUT_DIR / f"{job_id}.md"
                output_path.write_text(markdown_content, encoding="utf-8")
                document.markdown_content = markdown_content
                document.output_path = str(output_path)
                db.commit()

            _set_status(db, job, JobStatus.DONE)

        except Exception as exc:  # noqa: BLE001 - surfaced to the user via job.error_message
            _set_status(db, job, JobStatus.FAILED, error_message=str(exc))
        finally:
            extractor.cleanup_job_temp_files(job_id)
    finally:
        db.close()


def _parse_json_response(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Doc LLM returned invalid JSON during extraction: {raw_text[:500]}") from exc
