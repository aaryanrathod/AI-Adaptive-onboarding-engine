"""API endpoints for document upload, status polling, and result retrieval."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from job_store import job_store
from ml_engine import analyze, get_mock_result
from models import JobStatusResponse, ResultResponse, UploadResponse

router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _save_pdf(file: UploadFile, prefix: str) -> str:
    extension = Path(file.filename or "").suffix.lower()
    if extension != ".pdf":
        extension = ".pdf"

    file_name = f"{prefix}_{uuid.uuid4().hex}{extension}"
    target_path = UPLOAD_DIR / file_name

    with target_path.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    return str(target_path)


def _run_analysis_job(job_id: str, resume_path: str, jd_path: str) -> None:
    try:
        result = analyze(resume_path=resume_path, jd_path=jd_path)
        job_store.set_completed(job_id=job_id, result=result)
    except Exception as exc:
        job_store.set_failed(job_id=job_id, error=str(exc))


@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    background_tasks: BackgroundTasks,
    resume: UploadFile = File(...),
    job_description: UploadFile = File(...),
) -> UploadResponse:
    if resume.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail="resume must be a PDF")

    if job_description.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail="job_description must be a PDF")

    job_id = str(uuid.uuid4())
    job_store.create_job(job_id)

    resume_path = _save_pdf(resume, "resume")
    jd_path = _save_pdf(job_description, "jd")

    background_tasks.add_task(_run_analysis_job, job_id, resume_path, jd_path)

    return UploadResponse(job_id=job_id, status="processing")


@router.get("/status/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str) -> JobStatusResponse:
    record = job_store.get_job(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse(job_id=job_id, status=record.status, error=record.error)


@router.get("/result/{job_id}", response_model=ResultResponse)
def get_job_result(job_id: str):
    record = job_store.get_job(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if record.status == "processing":
        return JSONResponse(status_code=202, content={"job_id": job_id, "status": "processing"})

    if record.status == "failed":
        return JSONResponse(
            status_code=500,
            content={"job_id": job_id, "status": "failed", "error": record.error},
        )

    if record.result is None:
        raise HTTPException(status_code=500, detail="Result payload missing")

    return ResultResponse(job_id=job_id, status="completed", result=record.result)


@router.get("/mock-result")
def get_mock_result_payload() -> dict:
    return get_mock_result()
