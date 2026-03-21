"""
ML Pipeline — orchestrates the full extraction → gap analysis → roadmap flow.

The backend calls exactly one function:
    run_pipeline(resume_path, jd_path, job_store, job_id)

This function runs in a background thread and pushes real-time progress
updates to the frontend via job_store.update_status().
"""

import os
import sys
import json
import logging

# ── Ensure the backend/ directory is on sys.path so that the existing
#    ML engine files (parser.py, gapanalyzer.py, roadmap.py) can be
#    imported by their module names, exactly as they import each other.
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from gapanalyzer import GapAnalyzer
from parser import Parser
from roadmap import generate_pathway

logger = logging.getLogger(__name__)


def run_pipeline(resume_path: str, jd_path: str, job_store, job_id: str) -> None:
    """
    Execute the full ML pipeline in a background thread.

    Steps:
        1. Extract skills from resume & JD  (GapAnalyzer calls Parser internally)
        2. Filter gaps by priority
        3. Generate the personalised learning pathway
        4. Store result and clean up temp files

    Progress values are chosen to match App.jsx's label ranges:
        0–25  → "Extracting skills from documents..."
        26–50 → "Identifying skill gaps..."
        51–75 → "Building your learning pathway..."
        76–100→ "Finalizing your roadmap..."
    """
    try:
        # ── Step 1: Extraction ──────────────────────────────────────
        job_store.update_status(job_id, "processing", 10)

        gap_analyzer = GapAnalyzer()
        gap_json_str = gap_analyzer.analyze(resume_path, jd_path)  # returns JSON string
        gap_data = json.loads(gap_json_str)

        # Handle the case where GapAnalyzer returns an error dictionary instead of a list
        if isinstance(gap_data, dict) and gap_data.get("status") == "error":
            raise RuntimeError(f"Analysis failed: {gap_data.get('message')}")

        if isinstance(gap_data, dict) and "gaps" in gap_data:
            gap_list = gap_data["gaps"]
            candidate_name = gap_data.get("candidate_name") or "Candidate"
            target_role = gap_data.get("target_role") or "Target Role"
        else:
            gap_list = gap_data if isinstance(gap_data, list) else []
            candidate_name = "Candidate"
            target_role = "Target Role"

        job_store.update_status(job_id, "processing", 25)

        # ── Step 2: Gap filtering ───────────────────────────────────
        job_store.update_status(job_id, "processing", 40)

        gap_list = [g for g in gap_list if g.get("priority") != "none"]

        job_store.update_status(job_id, "processing", 50)

        # ── Step 3: Roadmap generation ──────────────────────────────
        job_store.update_status(job_id, "processing", 60)

        result = generate_pathway(gap_list, candidate_name, target_role)

        mapped_gaps = []
        for g in gap_list:
            mapped_gaps.append({
                "skill": g.get("skill"),
                "have": g.get("have_level"),
                "need": g.get("need_level"),
                "gap": g.get("gap"),
                "priority": g.get("priority")
            })
        result["skill_gaps"] = mapped_gaps

        job_store.update_status(job_id, "processing", 75)

        # ── Step 4: Finalise ────────────────────────────────────────
        job_store.update_status(job_id, "processing", 90)

        job_store.store_result(job_id, result)  # sets status="done", progress=100

        # Clean up temp files
        for path in (resume_path, jd_path):
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError:
                logger.warning("Could not delete temp file: %s", path)

    except Exception as e:
        logger.exception("Pipeline failed for job %s", job_id)
        job_store.store_error(job_id, str(e))
