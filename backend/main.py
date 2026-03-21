"""
Adaptive Onboarding Engine — FastAPI backend.

Connects the React frontend to the ML pipeline via a simple
REST API with background job processing.
"""

import os
import sys
import base64
import tempfile
import threading
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── Ensure backend/ is on sys.path for ML engine imports ────────────
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from job_store import job_store
from ml_engine import run_pipeline

logger = logging.getLogger(__name__)

# ── FastAPI app ─────────────────────────────────────────────────────

app = FastAPI(title="Adaptive Onboarding Engine API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / response models ──────────────────────────────────────

class UploadRequest(BaseModel):
    resume: str  # base64-encoded PDF
    jd: str      # base64-encoded PDF


# ── Endpoints ───────────────────────────────────────────────────────

@app.post("/api/upload")
def upload_documents(payload: UploadRequest):
    """
    Accept base64-encoded resume and JD, save to temp files,
    launch the ML pipeline in a background thread.
    """
    if not payload.resume or not payload.jd:
        raise HTTPException(status_code=400, detail="Both resume and jd are required")

    job_id = job_store.create_job()

    # Write decoded PDFs to temp files
    tmp_dir = tempfile.gettempdir()
    resume_path = os.path.join(tmp_dir, f"{job_id}_resume.pdf")
    jd_path = os.path.join(tmp_dir, f"{job_id}_jd.pdf")

    try:
        with open(resume_path, "wb") as f:
            f.write(base64.b64decode(payload.resume))
        with open(jd_path, "wb") as f:
            f.write(base64.b64decode(payload.jd))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid base64 data: {str(e)}")

    # Launch pipeline in a real thread (not asyncio) — ML workloads are blocking
    thread = threading.Thread(
        target=run_pipeline,
        args=(resume_path, jd_path, job_store, job_id),
        daemon=True,
    )
    thread.start()

    return {"job_id": job_id}


@app.get("/api/status/{job_id}")
def get_status(job_id: str):
    """Poll job processing status."""
    try:
        job = job_store.get_job(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
    }


@app.get("/api/result/{job_id}")
def get_result(job_id: str):
    """Fetch the full analysis result for a completed job."""
    try:
        job = job_store.get_job(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    if job["status"] == "error":
        raise HTTPException(status_code=500, detail=job["error"])

    if job["status"] != "done":
        raise HTTPException(status_code=400, detail="Result not ready")

    # Return the raw result dict directly — not nested, not wrapped
    return job["result"]


@app.get("/api/mock-result")
def get_mock_result():
    """
    Return a hardcoded realistic result dict matching generate_pathway's
    return schema. Used for frontend development — returns instantly.
    """
    return {
        "candidate_name": "Priya Sharma",
        "target_role": "Machine Learning Engineer",
        "summary": (
            "Priya's personalized pathway for the Machine Learning Engineer role "
            "focuses on 6 targeted modules covering critical gaps in PyTorch, Docker, MLflow. "
            "Based on demonstrated existing skills, 42 hours of redundant training "
            "have been eliminated — a 47% reduction from the standard 89-hour curriculum."
        ),
        "hours_saved": 42,
        "assigned_hours": 47,
        "skill_gaps": [
            {
                "skill": "PyTorch",
                "have": "none",
                "need": "advanced",
                "gap": "large",
                "priority": "critical",
            },
            {
                "skill": "MLOps & Model Deployment",
                "have": "none",
                "need": "intermediate",
                "gap": "large",
                "priority": "critical",
            },
            {
                "skill": "Scikit-learn",
                "have": "beginner",
                "need": "advanced",
                "gap": "medium",
                "priority": "high",
            },
            {
                "skill": "Deep Learning Theory",
                "have": "none",
                "need": "intermediate",
                "gap": "large",
                "priority": "high",
            },
            {
                "skill": "Data Versioning (DVC)",
                "have": "none",
                "need": "intermediate",
                "gap": "medium",
                "priority": "medium",
            },
        ],
        "pathway": [
            {
                "order": 1,
                "course_id": "ML201",
                "title": "Classical ML with Scikit-learn",
                "duration_hours": 8,
                "level": "intermediate",
                "addresses": "Scikit-learn",
                "priority": "high",
                "reasoning": (
                    "Candidate has beginner-level experience in Scikit-learn, "
                    "while the role requires advanced experience. This intermediate "
                    "course directly addresses a high-priority gap identified for this role."
                ),
            },
            {
                "order": 2,
                "course_id": "DL101",
                "title": "Deep Learning Fundamentals",
                "duration_hours": 10,
                "level": "beginner",
                "addresses": "Deep Learning Theory",
                "priority": "critical",
                "reasoning": (
                    "Candidate has no prior experience in Deep Learning Theory, "
                    "while the role requires intermediate-level experience. This beginner "
                    "course directly addresses a critical gap that must be addressed "
                    "before other role responsibilities."
                ),
            },
            {
                "order": 3,
                "course_id": "PT301",
                "title": "PyTorch End-to-End",
                "duration_hours": 14,
                "level": "intermediate",
                "addresses": "PyTorch",
                "priority": "critical",
                "reasoning": (
                    "Candidate has no prior experience in PyTorch, while the role "
                    "requires advanced experience. This intermediate course directly "
                    "addresses a critical gap that must be addressed before other "
                    "role responsibilities."
                ),
            },
            {
                "order": 4,
                "course_id": "DOC201",
                "title": "Containerization with Docker",
                "duration_hours": 6,
                "level": "beginner",
                "addresses": "Docker",
                "priority": "critical",
                "reasoning": (
                    "Candidate has no prior experience in Docker, while the role "
                    "requires intermediate-level experience. This beginner course "
                    "directly addresses a critical gap that must be addressed "
                    "before other role responsibilities."
                ),
            },
            {
                "order": 5,
                "course_id": "MLF201",
                "title": "Experiment Tracking with MLflow",
                "duration_hours": 5,
                "level": "beginner",
                "addresses": "MLflow",
                "priority": "critical",
                "reasoning": (
                    "Candidate has no prior experience in MLflow, while the role "
                    "requires intermediate-level experience. This beginner course "
                    "directly addresses a critical gap that must be addressed "
                    "before other role responsibilities."
                ),
            },
            {
                "order": 6,
                "course_id": "SPK201",
                "title": "Scalable Data Processing with Apache Spark",
                "duration_hours": 4,
                "level": "intermediate",
                "addresses": "Apache Spark",
                "priority": "medium",
                "reasoning": (
                    "Candidate has beginner-level experience in Apache Spark, "
                    "while the role requires intermediate-level experience. This "
                    "intermediate course directly addresses a supporting skill that "
                    "strengthens overall role readiness."
                ),
            },
        ],
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


# === HOW TO RUN ===
# 1. Install dependencies: pip install fastapi uvicorn python-multipart pdfplumber networkx google-generativeai python-dotenv
# 2. Set environment variable: export GOOGLE_API_KEY=your_key_here
# 3. Start server: uvicorn main:app --reload --port 8000
# 4. Frontend connects at http://localhost:5173 (run: npm run dev)
