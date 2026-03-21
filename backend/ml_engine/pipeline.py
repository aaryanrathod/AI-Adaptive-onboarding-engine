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

# Map numeric gap values (from GapAnalyzer) to frontend display labels
GAP_LABELS = {0: "none", 1: "small", 2: "medium", 3: "large"}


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

        # Extract candidate name and target role FIRST (before GapAnalyzer
        # uses its own Parser calls which may clean up temp files).
        parser = Parser()
        candidate_name = "Candidate"
        target_role = "Target Role"

        try:
            resume_data = parser.extract_resume(resume_path)
            if resume_data and isinstance(resume_data, dict):
                candidate_name = resume_data.get("name", "Candidate") or "Candidate"
                print(f"[pipeline] Extracted candidate name: {candidate_name}")
                print(f"[pipeline] Resume skills: {list(resume_data.get('skills', {}).keys())}")
        except Exception as e:
            print(f"[pipeline] Could not extract candidate name: {e}")

        try:
            jd_data = parser.extract_job(jd_path)
            if jd_data and isinstance(jd_data, dict):
                target_role = jd_data.get("role", "Target Role") or "Target Role"
                print(f"[pipeline] Extracted target role: {target_role}")
                print(f"[pipeline] JD skills: {list(jd_data.get('skills', {}).keys())}")
        except Exception as e:
            print(f"[pipeline] Could not extract target role: {e}")

        job_store.update_status(job_id, "processing", 25)

        # ── Step 2: Gap analysis ────────────────────────────────────
        job_store.update_status(job_id, "processing", 40)

        gap_analyzer = GapAnalyzer()
frontend
        gap_json_str = gap_analyzer.analyze(resume_path, jd_path)  # returns JSON string
        gap_data = json.loads(gap_json_str)

        gap_json_str = gap_analyzer.analyze(resume_path, jd_path)
        gap_list = json.loads(gap_json_str)
 main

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

        print(f"[pipeline] Raw gap list ({len(gap_list)} skills):")
        for g in gap_list:
            print(f"  {g.get('skill'):<30} have={g.get('have_level'):<14} need={g.get('need_level'):<14} gap={g.get('gap')} priority={g.get('priority')}")

        gap_list = [g for g in gap_list if g.get("priority") != "none"]
        print(f"[pipeline] After filtering: {len(gap_list)} actionable gaps")

        job_store.update_status(job_id, "processing", 50)

        # ── Step 3: Roadmap generation ──────────────────────────────
        job_store.update_status(job_id, "processing", 60)

        result = generate_pathway(gap_list, candidate_name, target_role)

        print(f"[pipeline] Pathway generated: {len(result.get('pathway', []))} modules")
        if result.get("domain_mismatch"):
            print("[pipeline] WARNING: domain_mismatch=True — no courses matched!")

        # Build skill_gaps for the frontend with human-readable gap labels
        mapped_gaps = []
        for g in gap_list:
            raw_gap = g.get("gap", 0)
            mapped_gaps.append({
                "skill": g.get("skill"),
                "have": g.get("have_level"),
                "need": g.get("need_level"),
                "gap": GAP_LABELS.get(raw_gap, str(raw_gap)),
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
