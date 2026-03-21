import os
import json
import time
import logging
import google.generativeai as genai
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)


class Parser:
    def __init__(self):
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise EnvironmentError("Missing GOOGLE_API_KEY environment variable.")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.5-flash")

    def _validate_json(self, raw_text: str) -> Optional[Dict[str, Any]]:
        if not raw_text:
            return None
        try:
            clean_text = raw_text.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("```")[1]
                if clean_text.startswith("json"):
                    clean_text = clean_text[4:]
            return json.loads(clean_text)
        except Exception as e:
            logger.error(f"JSON validation failed: {e}")
            return None

    def _call_gemini(self, file_path: str, prompt: str) -> Optional[Dict[str, Any]]:
        with open(file_path, "rb") as f:
            pdf_bytes = f.read()

        for attempt in range(3):
            try:
                response = self.model.generate_content([
                    {"mime_type": "application/pdf", "data": pdf_bytes},
                    prompt
                ])
                parsed = self._validate_json(response.text)
                if parsed and "skills" in parsed:
                    return parsed
            except Exception as e:
                logger.error(f"Attempt {attempt+1} failed: {e}")
                time.sleep(2)

        return None

    def extract_resume(self, file_path: str) -> Optional[Dict[str, Any]]:
        prompt = """
        Extract all technical skills and the candidate's proficiency level from this resume.
        Levels must be EXACTLY: none, beginner, intermediate, advanced.
        Standardize skill names.
        Return ONLY JSON: {"skills": {"Skill Name": "level"}}
        """
        return self._call_gemini(file_path, prompt)

    def extract_job(self, file_path: str) -> Optional[Dict[str, Any]]:
        prompt = """
        Extract required skills and their proficiency levels from this job description.
        Levels must be EXACTLY: none, beginner, intermediate, advanced.
        Standardize skill names.
        Return ONLY JSON: {"skills": {"Skill Name": "level"}}
        """
        return self._call_gemini(file_path, prompt)