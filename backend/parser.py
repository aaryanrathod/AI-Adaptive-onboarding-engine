import os
import json
import time
import logging
import google.generativeai as genai
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)

# Canonical skill vocabulary — extracted from catalog.json.
# Gemini MUST map extracted skills to these names so the course
# matching engine can find them. Any skill not in this list is
# still accepted, but matching quality will be lower.
CANONICAL_SKILLS = [
    "Python", "Data Structures", "OOP in Python", "Testing",
    "Pandas", "Data Cleaning", "Exploratory Data Analysis",
    "Scikit-learn", "Model Evaluation",
    "Docker", "Kubernetes", "CI/CD",
    "MLflow", "PyTorch", "Neural Networks",
    "AWS SageMaker", "Cloud Deployment",
    "SQL Basics", "Data Querying", "Advanced SQL",
    "Apache Spark", "Distributed Computing",
    "Computer Vision", "NLP Fundamentals", "Text Processing",
    "Transformers",
    "Statistics", "Data Analysis", "Hypothesis Testing", "Excel",
    "Financial Analysis", "Budgeting",
    "Business Intelligence", "Data Visualization", "Tableau",
    "Operations Management", "Process Improvement", "Quality Management", "Lean",
    "Supply Chain Management", "Logistics", "Inventory Management",
    "HR Management", "Recruitment", "Employee Relations",
    "Performance Management", "Coaching", "Leadership",
    "Project Management", "Agile",
    "Communication", "Technical Writing", "Stakeholder Management",
    "Cybersecurity", "Network Security", "Cloud Security", "Compliance", "Risk Management",
    "HTML", "CSS", "JavaScript", "Web Development", "DOM Manipulation",
    "React", "Frontend Development", "Component Design", "State Management",
    "Performance Optimization",
    "TypeScript", "Type Systems", "Static Typing",
    "Node.js", "REST APIs", "Express", "Backend Development", "API Design",
    "Microservices", "GraphQL",
    "Responsive Design", "Design Systems", "Accessibility", "Tailwind CSS",
    "Next.js", "Full Stack Development", "Server Side Rendering",
    "React Native", "Mobile Development", "Cross Platform",
    "Software Testing", "Manual Testing", "Test Cases", "QA",
    "Automated Testing", "Jest", "Cypress", "End to End Testing", "Unit Testing",
    "Performance Testing", "Load Testing",
    "Linux", "Shell Scripting", "Bash", "Command Line",
    "Terraform", "Infrastructure as Code", "Cloud Infrastructure", "DevOps",
    "SRE", "Monitoring and Observability", "Incident Management",
    "Git", "Version Control", "Collaboration", "Branching",
    "Product Management", "Product Strategy", "Roadmapping", "User Research",
    "Scrum", "Sprint Planning", "Backlog Management",
    "Product Analytics", "A/B Testing",
]

_SKILL_LIST_STR = ", ".join(CANONICAL_SKILLS)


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

    def _call_gemini(self, file_path: str, prompt: str, required_key: str = "skills") -> Optional[Dict[str, Any]]:
        with open(file_path, "rb") as f:
            pdf_bytes = f.read()

        for attempt in range(3):
            try:
                response = self.model.generate_content([
                    {"mime_type": "application/pdf", "data": pdf_bytes},
                    prompt
                ])
                parsed = self._validate_json(response.text)
                if parsed and required_key in parsed:
                    return parsed
            except Exception as e:
                logger.error(f"Attempt {attempt+1} failed: {e}")
                time.sleep(2)

        return None

 frontend
    def extract_resume(self, file_path: str, focus_skills: list = None) -> Optional[Dict[str, Any]]:
        focus_str = ""
        if focus_skills:
            focus_str = f"Specifically look for and evaluate these exact skills if applicable: {', '.join(focus_skills)}. Use these exact names."

        prompt = f"""
        Extract all technical skills and the candidate's proficiency level from this resume.
        Also extract the candidate's name.
        Levels must be EXACTLY: none, beginner, intermediate, advanced.
        {focus_str}
        Standardize skill names.
        Return ONLY JSON: {{"name": "Candidate Name", "skills": {{"Skill Name": "level"}}}}

    def extract_resume(self, file_path: str) -> Optional[Dict[str, Any]]:
        prompt = f"""
        Extract the candidate's name and all technical skills with proficiency levels from this resume.
        
        IMPORTANT: You MUST map skill names to the following canonical list whenever possible.
        Use the EXACT name from this list — do not paraphrase or abbreviate:
        {_SKILL_LIST_STR}
        
        If a skill does not match anything in the list, include it with its original name.
        
        Levels must be EXACTLY one of: none, beginner, intermediate, advanced.
        
        Return ONLY valid JSON in this format:
        {{"name": "Candidate Full Name", "skills": {{"Skill Name": "level"}}}}
 main
        """
        return self._call_gemini(file_path, prompt)

    def extract_job(self, file_path: str) -> Optional[Dict[str, Any]]:
 frontend
        prompt = """
        Extract required skills and their proficiency levels from this job description.
        Also extract the target role title.
        Levels must be EXACTLY: none, beginner, intermediate, advanced.
        Standardize skill names.
        Return ONLY JSON: {"role": "Job Title", "skills": {"Skill Name": "level"}}

        prompt = f"""
        Extract the job title/role and all required skills with proficiency levels from this job description.
        
        IMPORTANT: You MUST map skill names to the following canonical list whenever possible.
        Use the EXACT name from this list — do not paraphrase or abbreviate:
        {_SKILL_LIST_STR}
        
        If a skill does not match anything in the list, include it with its original name.
        
        Levels must be EXACTLY one of: none, beginner, intermediate, advanced.
        
        Return ONLY valid JSON in this format:
        {{"role": "Job Title", "skills": {{"Skill Name": "level"}}}}
 main
        """
        return self._call_gemini(file_path, prompt)