import os
import json
import logging
import pdfplumber
from typing import Dict, Any, List

from parser import Parser

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)


class GapAnalyzer:
    LEVEL_MAP = {"none": 0, "beginner": 1, "intermediate": 2, "advanced": 3}
    PRIORITY_MAP = {3: "critical", 2: "high", 1: "medium", 0: "none"}

    def __init__(self):
        self.parser = Parser()

    def _validate_pdf(self, path: str):
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} not found")

        if not path.lower().endswith(".pdf"):
            raise TypeError(f"{path} is not a PDF")

        if os.path.getsize(path) == 0:
            raise ValueError(f"{path} is empty")

        try:
            with pdfplumber.open(path) as pdf:
                if len(pdf.pages) == 0:
                    raise ValueError(f"{path} has no pages")
        except Exception as e:
            raise ValueError(f"{path} is corrupted: {str(e)}")

    def _compute_gap(self, resume: Dict[str, Any], job: Dict[str, Any]) -> List[Dict[str, Any]]:
        gap_list = []

        resume_skills = {
            k.lower(): str(v).lower()
            for k, v in resume.get("skills", {}).items()
        }

        for skill, need_level_raw in job.get("skills", {}).items():
            need = str(need_level_raw).lower()
            have = resume_skills.get(skill.lower(), "none")

            n_val = self.LEVEL_MAP.get(need, 0)
            h_val = self.LEVEL_MAP.get(have, 0)

            gap = max(0, min(3, n_val - h_val))
            priority = self.PRIORITY_MAP.get(gap, "none")

            gap_list.append({
                "skill": skill,
                "have_level": have if have in self.LEVEL_MAP else "none",
                "need_level": need,
                "gap": gap,
                "priority": priority
            })

        return gap_list

    def analyze(self, resume_path: str, jd_path: str) -> str:
        try:
            self._validate_pdf(resume_path)
            self._validate_pdf(jd_path)

            job_data = self.parser.extract_job(jd_path)
            if not job_data:
                raise RuntimeError("Failed to extract job data")

            job_skills = list(job_data.get("skills", {}).keys())

            resume_data = self.parser.extract_resume(resume_path, focus_skills=job_skills)
            if not resume_data:
                raise RuntimeError("Failed to extract resume data")

            gap = self._compute_gap(resume_data, job_data)
            return json.dumps({
                "candidate_name": resume_data.get("name", "Candidate"),
                "target_role": job_data.get("role", "Target Role"),
                "gaps": gap
            }, indent=4)

        except Exception as e:
            logger.error(f"Error: {e}")
            return json.dumps({"status": "error", "message": str(e)}, indent=4)