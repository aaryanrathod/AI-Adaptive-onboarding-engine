"""
ml_engine.py - ML pipeline interface.

Owner: ML Team
Contract: backend calls analyze(resume_path, jd_path) and receives a dict matching
CONTRACTS.md section 3.
"""

from __future__ import annotations

import copy
import os
import re
from dataclasses import dataclass
from typing import Any

import networkx as nx
import requests
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()

RESUME_LEVEL_ORDER = {
    "none": 0,
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}

NEED_LEVEL_ORDER = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
    "expert": 4,
}

PRIORITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}

GAP_ORDER = {
    "large": 0,
    "medium": 1,
    "small": 2,
}

DURATION_MULTIPLIER = {
    "small": 0.65,
    "medium": 1.0,
    "large": 1.35,
}


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    aliases: tuple[str, ...]
    module_title: str
    base_hours: float
    default_need: str
    prereqs: tuple[str, ...]


SKILL_DEFINITIONS: tuple[SkillDefinition, ...] = (
    SkillDefinition(
        name="Python",
        aliases=("python",),
        module_title="Production Python Foundations",
        base_hours=6,
        default_need="advanced",
        prereqs=(),
    ),
    SkillDefinition(
        name="SQL",
        aliases=("sql", "postgres", "mysql", "query optimization"),
        module_title="Applied SQL for ML Workflows",
        base_hours=5,
        default_need="intermediate",
        prereqs=(),
    ),
    SkillDefinition(
        name="Scikit-learn",
        aliases=("scikit-learn", "sklearn"),
        module_title="Classical ML with Scikit-learn",
        base_hours=8,
        default_need="advanced",
        prereqs=("Python", "SQL"),
    ),
    SkillDefinition(
        name="Deep Learning Theory",
        aliases=("deep learning", "neural networks", "backpropagation", "cnn", "rnn", "transformer"),
        module_title="Deep Learning Fundamentals",
        base_hours=10,
        default_need="intermediate",
        prereqs=("Scikit-learn",),
    ),
    SkillDefinition(
        name="PyTorch",
        aliases=("pytorch", "torch"),
        module_title="PyTorch End-to-End",
        base_hours=14,
        default_need="advanced",
        prereqs=("Deep Learning Theory",),
    ),
    SkillDefinition(
        name="TensorFlow",
        aliases=("tensorflow", "keras"),
        module_title="TensorFlow for Applied Deep Learning",
        base_hours=12,
        default_need="intermediate",
        prereqs=("Deep Learning Theory",),
    ),
    SkillDefinition(
        name="MLOps & Model Deployment",
        aliases=(
            "mlops",
            "model deployment",
            "model serving",
            "inference",
            "monitoring",
            "ml pipeline",
        ),
        module_title="ML Model Deployment with FastAPI and Docker",
        base_hours=10,
        default_need="intermediate",
        prereqs=("PyTorch", "FastAPI", "Docker"),
    ),
    SkillDefinition(
        name="FastAPI",
        aliases=("fastapi", "rest api", "api development"),
        module_title="FastAPI for ML Services",
        base_hours=6,
        default_need="intermediate",
        prereqs=("Python",),
    ),
    SkillDefinition(
        name="Docker",
        aliases=("docker", "containerization", "containers"),
        module_title="Containerization with Docker",
        base_hours=5,
        default_need="intermediate",
        prereqs=(),
    ),
    SkillDefinition(
        name="Data Versioning (DVC)",
        aliases=("dvc", "data versioning", "experiment tracking"),
        module_title="Data Versioning with DVC",
        base_hours=5,
        default_need="intermediate",
        prereqs=("Git",),
    ),
    SkillDefinition(
        name="Git",
        aliases=("git", "version control", "github", "gitlab"),
        module_title="Version Control for Collaborative ML",
        base_hours=4,
        default_need="intermediate",
        prereqs=(),
    ),
)

SKILLS_BY_NAME = {skill.name: skill for skill in SKILL_DEFINITIONS}

ROLE_TEMPLATES: dict[str, list[tuple[str, str]]] = {
    "machine learning engineer": [
        ("Python", "advanced"),
        ("SQL", "intermediate"),
        ("Scikit-learn", "advanced"),
        ("Deep Learning Theory", "intermediate"),
        ("PyTorch", "advanced"),
        ("MLOps & Model Deployment", "intermediate"),
        ("Docker", "intermediate"),
        ("Data Versioning (DVC)", "intermediate"),
    ],
    "data scientist": [
        ("Python", "advanced"),
        ("SQL", "advanced"),
        ("Scikit-learn", "advanced"),
        ("Deep Learning Theory", "intermediate"),
        ("TensorFlow", "intermediate"),
        ("Git", "intermediate"),
    ],
    "data analyst": [
        ("SQL", "advanced"),
        ("Python", "intermediate"),
        ("Scikit-learn", "intermediate"),
        ("Git", "beginner"),
    ],
    "backend engineer": [
        ("Python", "advanced"),
        ("FastAPI", "advanced"),
        ("Docker", "intermediate"),
        ("Git", "intermediate"),
        ("MLOps & Model Deployment", "beginner"),
    ],
}

MOCK_RESULT: dict[str, Any] = {
    "candidate_name": "Priya Sharma",
    "target_role": "Machine Learning Engineer",
    "summary": (
        "Priya has strong foundations in Python and SQL from her data analyst background "
        "but lacks hands-on experience with ML frameworks, deep learning, and MLOps tooling "
        "required for the ML Engineer role. A focused 47-hour pathway bridges these gaps, "
        "prioritizing PyTorch and model deployment skills."
    ),
    "hours_saved": 34,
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
            "title": "Classical ML with Scikit-learn",
            "duration_hours": 8,
            "level": "intermediate",
            "addresses": "Scikit-learn",
            "priority": "high",
            "reasoning": (
                "Priya has basic Scikit-learn exposure from her analyst work. Solidifying this "
                "foundation first provides the supervised-learning mental model needed before "
                "moving into deep learning frameworks."
            ),
        },
        {
            "order": 2,
            "title": "Deep Learning Fundamentals",
            "duration_hours": 10,
            "level": "beginner",
            "addresses": "Deep Learning Theory",
            "priority": "high",
            "reasoning": (
                "Understanding backpropagation, loss functions, and neural network architectures "
                "is a prerequisite for effective PyTorch usage. Placing this before PyTorch avoids "
                "treating the framework as a black box."
            ),
        },
        {
            "order": 3,
            "title": "PyTorch End-to-End",
            "duration_hours": 14,
            "level": "intermediate",
            "addresses": "PyTorch",
            "priority": "critical",
            "reasoning": (
                "PyTorch is the team's primary framework and the largest skill gap. With deep "
                "learning theory covered, Priya can now focus on tensor operations, custom datasets, "
                "training loops, and model evaluation."
            ),
        },
        {
            "order": 4,
            "title": "ML Model Deployment with FastAPI and Docker",
            "duration_hours": 10,
            "level": "intermediate",
            "addresses": "MLOps & Model Deployment",
            "priority": "critical",
            "reasoning": (
                "The role requires shipping models to production. This module covers containerization, "
                "serving models behind an API, and basic CI/CD to directly address the MLOps gap."
            ),
        },
        {
            "order": 5,
            "title": "Data Versioning with DVC",
            "duration_hours": 5,
            "level": "beginner",
            "addresses": "Data Versioning (DVC)",
            "priority": "medium",
            "reasoning": (
                "DVC is used by many teams for experiment tracking. Placing this later keeps focus "
                "on core competency gaps first while still creating a production-ready workflow."
            ),
        },
    ],
}


def analyze(resume_path: str, jd_path: str) -> dict[str, Any]:
    """
    Run the full ML pipeline and return a dict matching CONTRACTS.md section 3.
    """

    resume_text = _extract_pdf_text(resume_path)
    jd_text = _extract_pdf_text(jd_path)

    candidate_name = _extract_candidate_name(resume_text)
    target_role = _extract_target_role(jd_text)

    required_skills = _derive_required_skills(jd_text, target_role)
    candidate_levels = {
        skill_name: _infer_resume_level(SKILLS_BY_NAME[skill_name], resume_text)
        for skill_name in required_skills
    }

    skill_gaps = _build_skill_gaps(required_skills, candidate_levels)
    pathway = _build_pathway(skill_gaps)

    total_pathway_hours = sum(float(module["duration_hours"]) for module in pathway)
    hours_saved = round(max(0.0, 80.0 - total_pathway_hours), 1)

    summary = _generate_summary(
        candidate_name=candidate_name,
        target_role=target_role,
        skill_gaps=skill_gaps,
        pathway=pathway,
    )

    return {
        "candidate_name": candidate_name,
        "target_role": target_role,
        "summary": summary,
        "hours_saved": hours_saved,
        "skill_gaps": skill_gaps,
        "pathway": pathway,
    }


def get_mock_result() -> dict[str, Any]:
    """Return a deep copy of the canonical mock payload."""

    return copy.deepcopy(MOCK_RESULT)


def _extract_pdf_text(file_path: str) -> str:
    try:
        reader = PdfReader(file_path)
    except Exception as exc:  # pragma: no cover - parser-level exceptions are library-defined
        raise ValueError(f"Could not parse PDF at {file_path}: {exc}") from exc

    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")

    text = "\n".join(pages).strip()
    if not text:
        raise ValueError(f"PDF has no extractable text: {file_path}")
    return text


def _extract_candidate_name(resume_text: str) -> str:
    ignored_headers = {
        "resume",
        "curriculum vitae",
        "contact",
        "skills",
        "education",
        "experience",
        "summary",
        "profile",
    }

    first_lines = [line.strip() for line in resume_text.splitlines()[:14] if line.strip()]
    for line in first_lines:
        cleaned = re.sub(r"[^A-Za-z .'-]", "", line).strip()
        if not cleaned:
            continue

        lowered = cleaned.lower()
        if lowered in ignored_headers:
            continue

        words = cleaned.split()
        if 2 <= len(words) <= 4 and all(word[0].isupper() for word in words if word):
            return " ".join(words)

    return "Candidate"


def _extract_target_role(jd_text: str) -> str:
    patterns = [
        r"(?:job\s*title|position|role)\s*[:\-]\s*([^\n\r]{3,80})",
        r"hiring\s+for\s+([^\n\r]{3,80})",
    ]

    jd_lower = jd_text.lower()
    for pattern in patterns:
        match = re.search(pattern, jd_lower, flags=re.IGNORECASE)
        if match:
            raw = match.group(1)
            return _smart_title(raw)

    title_candidates = []
    for line in jd_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if len(stripped) > 90:
            continue
        lowered = stripped.lower()
        if any(keyword in lowered for keyword in ("engineer", "scientist", "analyst", "developer", "manager")):
            title_candidates.append(stripped)

    if title_candidates:
        return _smart_title(title_candidates[0])

    return "Target Role"


def _smart_title(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip(" .:-")
    words = cleaned.split()
    return " ".join(word.capitalize() if word.islower() else word for word in words)


def _count_mentions(text: str, aliases: tuple[str, ...]) -> int:
    lowered = text.lower()
    total = 0
    for alias in aliases:
        total += len(re.findall(rf"\b{re.escape(alias.lower())}\b", lowered))
    return total


def _collect_context_windows(text: str, aliases: tuple[str, ...], radius: int = 90) -> list[str]:
    lowered = text.lower()
    windows: list[str] = []
    for alias in aliases:
        for match in re.finditer(rf"\b{re.escape(alias.lower())}\b", lowered):
            start = max(0, match.start() - radius)
            end = min(len(lowered), match.end() + radius)
            windows.append(lowered[start:end])
    return windows


def _infer_resume_level(skill: SkillDefinition, resume_text: str) -> str:
    windows = _collect_context_windows(resume_text, skill.aliases)
    if not windows:
        return "none"

    advanced_terms = (
        "expert",
        "advanced",
        "architect",
        "lead",
        "senior",
        "owner",
    )
    intermediate_terms = (
        "proficient",
        "hands-on",
        "implemented",
        "deployed",
        "production",
        "built",
    )
    beginner_terms = (
        "basic",
        "familiar",
        "intro",
        "foundation",
        "exposure",
        "course",
    )

    years = _max_years_in_windows(windows)
    score = 0
    score += 3 * _term_hits(windows, advanced_terms)
    score += 2 * _term_hits(windows, intermediate_terms)
    score += _term_hits(windows, beginner_terms)

    if years >= 5 or score >= 6:
        return "advanced"
    if years >= 2 or score >= 3:
        return "intermediate"
    return "beginner"


def _infer_required_level(skill: SkillDefinition, jd_text: str) -> str:
    windows = _collect_context_windows(jd_text, skill.aliases)
    if not windows:
        return skill.default_need

    expert_terms = (
        "expert",
        "principal",
        "deep expertise",
        "subject matter expert",
    )
    advanced_terms = (
        "advanced",
        "strong",
        "must have",
        "required",
        "production",
    )
    intermediate_terms = (
        "intermediate",
        "working knowledge",
        "hands-on",
        "good understanding",
        "preferred",
    )

    years = _max_years_in_windows(windows)
    expert_hits = _term_hits(windows, expert_terms)
    advanced_hits = _term_hits(windows, advanced_terms)
    intermediate_hits = _term_hits(windows, intermediate_terms)

    inferred = "beginner"
    if expert_hits > 0 or years >= 7:
        inferred = "expert"
    elif advanced_hits > 0 or years >= 4:
        inferred = "advanced"
    elif intermediate_hits > 0 or years >= 2:
        inferred = "intermediate"

    if NEED_LEVEL_ORDER[inferred] < NEED_LEVEL_ORDER[skill.default_need]:
        return skill.default_need
    return inferred


def _term_hits(windows: list[str], terms: tuple[str, ...]) -> int:
    hits = 0
    for window in windows:
        for term in terms:
            if term in window:
                hits += 1
    return hits


def _max_years_in_windows(windows: list[str]) -> int:
    max_years = 0
    for window in windows:
        for token in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", window):
            try:
                max_years = max(max_years, int(token))
            except ValueError:
                continue
    return max_years


def _derive_required_skills(jd_text: str, target_role: str) -> dict[str, str]:
    mention_scores: list[tuple[str, int]] = []
    for skill in SKILL_DEFINITIONS:
        count = _count_mentions(jd_text, skill.aliases)
        if count > 0:
            mention_scores.append((skill.name, count))

    required: dict[str, str] = {}
    mention_scores.sort(key=lambda item: item[1], reverse=True)
    for skill_name, _ in mention_scores[:10]:
        skill = SKILLS_BY_NAME[skill_name]
        required[skill_name] = _infer_required_level(skill, jd_text)

    role_key = _match_role_template(target_role)
    if role_key:
        for skill_name, needed in ROLE_TEMPLATES[role_key]:
            required.setdefault(skill_name, needed)

    if not required:
        for skill_name, needed in ROLE_TEMPLATES["machine learning engineer"]:
            required[skill_name] = needed

    return required


def _match_role_template(target_role: str) -> str | None:
    lowered = target_role.lower()
    for template_name in ROLE_TEMPLATES:
        if template_name in lowered:
            return template_name
    return None


def _build_skill_gaps(required_skills: dict[str, str], candidate_levels: dict[str, str]) -> list[dict[str, str]]:
    gaps: list[dict[str, str]] = []

    for skill_name, need in required_skills.items():
        have = candidate_levels.get(skill_name, "none")
        delta = NEED_LEVEL_ORDER[need] - RESUME_LEVEL_ORDER[have]
        if delta <= 0:
            continue

        if delta >= 3:
            gap = "large"
            priority = "critical"
        elif delta == 2:
            gap = "medium"
            priority = "high"
        else:
            gap = "small"
            priority = "high" if need in ("advanced", "expert") else "medium"

        gaps.append(
            {
                "skill": skill_name,
                "have": have,
                "need": need,
                "gap": gap,
                "priority": priority,
            }
        )

    if not gaps:
        for skill_name, need in list(required_skills.items())[:3]:
            have = candidate_levels.get(skill_name, "intermediate")
            if RESUME_LEVEL_ORDER[have] > 0:
                continue
            gaps.append(
                {
                    "skill": skill_name,
                    "have": have,
                    "need": need,
                    "gap": "small",
                    "priority": "low",
                }
            )

    gaps.sort(
        key=lambda item: (
            PRIORITY_ORDER[item["priority"]],
            GAP_ORDER[item["gap"]],
            item["skill"],
        )
    )
    return gaps


def _build_pathway(skill_gaps: list[dict[str, str]]) -> list[dict[str, Any]]:
    if not skill_gaps:
        return []

    by_skill = {item["skill"]: item for item in skill_gaps}
    graph = nx.DiGraph()

    for skill_name in by_skill:
        graph.add_node(skill_name)

    for skill_name in by_skill:
        skill_definition = SKILLS_BY_NAME.get(skill_name)
        if not skill_definition:
            continue
        for prereq in skill_definition.prereqs:
            if prereq in by_skill:
                graph.add_edge(prereq, skill_name)

    if nx.is_directed_acyclic_graph(graph):
        ordered_skills = list(
            nx.lexicographical_topological_sort(
                graph,
                key=lambda item: (
                    PRIORITY_ORDER[by_skill[item]["priority"]],
                    GAP_ORDER[by_skill[item]["gap"]],
                    item,
                ),
            )
        )
    else:
        ordered_skills = sorted(
            by_skill,
            key=lambda item: (
                PRIORITY_ORDER[by_skill[item]["priority"]],
                GAP_ORDER[by_skill[item]["gap"]],
                item,
            ),
        )

    pathway: list[dict[str, Any]] = []
    for index, skill_name in enumerate(ordered_skills, start=1):
        gap_item = by_skill[skill_name]
        definition = SKILLS_BY_NAME.get(skill_name)
        base_hours = definition.base_hours if definition else 6.0
        duration_hours = round(base_hours * DURATION_MULTIPLIER[gap_item["gap"]], 1)

        pathway.append(
            {
                "order": index,
                "title": definition.module_title if definition else f"{skill_name} Intensive",
                "duration_hours": duration_hours,
                "level": _pathway_level_from_need(gap_item["need"]),
                "addresses": skill_name,
                "priority": gap_item["priority"],
                "reasoning": _build_reasoning(index, skill_name, ordered_skills, gap_item["priority"]),
            }
        )

    return pathway


def _pathway_level_from_need(need_level: str) -> str:
    if need_level == "expert":
        return "advanced"
    return need_level


def _build_reasoning(index: int, skill_name: str, ordered_skills: list[str], priority: str) -> str:
    if index == 1:
        return (
            f"This module starts the pathway because {skill_name} is a {priority}-priority gap "
            "and unlocks the remaining roadmap."
        )

    previous = ordered_skills[index - 2]
    return (
        f"Placed after {previous} to build on prerequisite knowledge while closing the {priority}-priority "
        f"gap in {skill_name}."
    )


def _generate_summary(
    candidate_name: str,
    target_role: str,
    skill_gaps: list[dict[str, str]],
    pathway: list[dict[str, Any]],
) -> str:
    total_hours = sum(float(item["duration_hours"]) for item in pathway)
    top_gaps = ", ".join(item["skill"] for item in skill_gaps[:3]) or "role-specific competencies"

    prompt = (
        "Write a concise, plain-text executive summary in 2-3 sentences. "
        "No markdown and no bullet points.\n"
        f"Candidate: {candidate_name}\n"
        f"Target role: {target_role}\n"
        f"Top skill gaps: {top_gaps}\n"
        f"Estimated pathway hours: {round(total_hours, 1)}"
    )

    llm_summary = _call_gemini(prompt)
    if llm_summary:
        compact = re.sub(r"\s+", " ", llm_summary).strip()
        if compact:
            return compact

    if not skill_gaps:
        return (
            f"{candidate_name} already matches most of the required capabilities for {target_role}. "
            "The generated pathway focuses on sharpening role-specific execution and production readiness."
        )

    return (
        f"{candidate_name} shows strong potential for {target_role} but has clear gaps in {top_gaps}. "
        f"The adaptive roadmap prioritizes high-impact skills first and completes the upskilling plan "
        f"in approximately {round(total_hours, 1)} hours."
    )


def _call_gemini(prompt: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/gemini-2.0-flash:generateContent?key={api_key}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 220,
        },
    }

    try:
        response = requests.post(url, json=payload, timeout=20)
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return None

        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            return None

        text = parts[0].get("text", "").strip()
        return text or None
    except Exception:
        return None
