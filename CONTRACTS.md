# AI-Adaptive Onboarding Engine — Contract Document

> **Version:** 1.0  
> **Date:** 2026-03-20  
> **Status:** Canonical — all three workstreams build against this document.

---

## 1. Folder Structure

```
AI-onboard-IQ/
│
├── CONTRACT.md                        # All teams   — This file. The single source of truth.
│
├── backend/
│   ├── main.py                        # Backend     — FastAPI app entry point, mounts all routes.
│   │                                  #               (ML team adds one import at integration time.)
│   ├── routes.py                      # Backend     — All API endpoint handlers.
│   ├── models.py                      # Backend     — Pydantic request/response models.
│   ├── job_store.py                   # Backend     — In-memory job store (id → status/result).
│   ├── ml_engine.py                   # ML team     — ML pipeline: PDF extraction, gap analysis,
│   │                                  #               pathway generation. Backend never touches internals.
│   ├── requirements.txt               # Backend     — Python dependencies for backend + ML.
│   └── uploads/                       # Backend     — Temp directory for uploaded PDFs.
│
├── frontend/
│   ├── index.html                     # Frontend    — Vite HTML entry point.
│   ├── package.json                   # Frontend    — npm dependencies and scripts.
│   ├── vite.config.js                 # Frontend    — Vite config (proxy to backend).
│   └── src/
│       ├── main.jsx                   # Frontend    — React root mount.
│       ├── App.jsx                    # Frontend    — Top-level component, state machine.
│       ├── App.css                    # Frontend    — All application styles.
│       ├── components/
│       │   ├── UploadForm.jsx         # Frontend    — File upload UI (resume + JD).
│       │   ├── StatusPoller.jsx       # Frontend    — Polls /api/status/{job_id}, shows progress.
│       │   ├── ResultDashboard.jsx    # Frontend    — Renders the full result payload.
│       │   ├── SkillGapTable.jsx      # Frontend    — Skill gap table component.
│       │   └── PathwayTimeline.jsx    # Frontend    — Learning pathway timeline component.
│       └── mockData.js               # Frontend    — Hardcoded mock result for day-1 dev.
│
└── README.md                          # All teams   — Setup & run instructions.
```

---

## 2. API Contract

### 2.1 `POST /api/upload`

| Field | Value |
|---|---|
| **Method + Path** | `POST /api/upload` |
| **Content-Type** | `multipart/form-data` |
| **Implements** | Backend team |
| **What it does** | Accepts a resume PDF and a job description PDF. Saves them to disk, creates a job entry with status `processing`, kicks off the ML pipeline as a background task, and immediately returns the `job_id`. |

**Request Body (multipart form fields):**

| Field | Type | Description |
|---|---|---|
| `resume` | `file` (PDF) | The candidate's resume PDF. |
| `job_description` | `file` (PDF) | The target role's job description PDF. |

**Response Body (`application/json`, HTTP 200):**

```json
{
  "job_id": "string — UUID v4",
  "status": "string — always \"processing\" on success"
}
```

| Field | Type | Description |
|---|---|---|
| `job_id` | `string` | UUID v4 identifying this analysis job. |
| `status` | `string` | Always `"processing"` immediately after upload. |

---

### 2.2 `GET /api/status/{job_id}`

| Field | Value |
|---|---|
| **Method + Path** | `GET /api/status/{job_id}` |
| **Implements** | Backend team |
| **What it does** | Returns the current processing status of a job. Frontend polls this endpoint on an interval. |

**Path Parameters:**

| Field | Type | Description |
|---|---|---|
| `job_id` | `string` | The UUID returned by `POST /api/upload`. |

**Response Body (`application/json`, HTTP 200):**

```json
{
  "job_id": "string",
  "status": "processing | completed | failed",
  "error": "string | null"
}
```

| Field | Type | Description |
|---|---|---|
| `job_id` | `string` | Echo of the requested job ID. |
| `status` | `string` | One of: `"processing"`, `"completed"`, `"failed"`. |
| `error` | `string \| null` | Error message if `status` is `"failed"`, else `null`. |

---

### 2.3 `GET /api/result/{job_id}`

| Field | Value |
|---|---|
| **Method + Path** | `GET /api/result/{job_id}` |
| **Implements** | Backend team |
| **What it does** | Returns the full analysis result once the job status is `"completed"`. Returns HTTP 404 if job not found, HTTP 202 if still processing. The response body matches the canonical result JSON schema (Section 3) exactly. |

**Path Parameters:**

| Field | Type | Description |
|---|---|---|
| `job_id` | `string` | The UUID returned by `POST /api/upload`. |

**Response Body (`application/json`, HTTP 200):**

The full canonical result JSON schema defined in **Section 3** below, wrapped in a top-level object:

```json
{
  "job_id": "string",
  "status": "completed",
  "result": { ... }
}
```

| Field | Type | Description |
|---|---|---|
| `job_id` | `string` | Echo of the requested job ID. |
| `status` | `string` | Always `"completed"` for a successful result response. |
| `result` | `ResultPayload` | The full result object (see Section 3). |

**Error responses:**

| HTTP Code | Condition | Body |
|---|---|---|
| `404` | `job_id` not found | `{ "detail": "Job not found" }` |
| `202` | Job still processing | `{ "job_id": "...", "status": "processing" }` |

---

### 2.4 `GET /api/mock-result`

| Field | Value |
|---|---|
| **Method + Path** | `GET /api/mock-result` |
| **Implements** | Backend team |
| **What it does** | Returns a hardcoded fake result payload so the Frontend team can build the UI on day 1 without waiting for ML or Backend. Uses the exact canonical JSON schema. |

**Response Body (`application/json`, HTTP 200):**

The full canonical result JSON schema (Section 3) with realistic mock data. Identical in structure to the `result` field of `GET /api/result/{job_id}`.

---

## 3. Canonical Result JSON Schema

> **This is the single most important contract.** Every field the ML engine outputs must exactly match every field the Frontend reads. No deviation is permitted.

### 3.1 Schema Definition

```jsonc
{
  // ---- Top-level metadata ----
  "candidate_name":  "string  — Full name extracted from resume.",
  "target_role":     "string  — Job title extracted from job description.",
  "summary":         "string  — 2–3 sentence executive summary of the gap analysis.",
  "hours_saved":     "number  — Estimated hours saved vs. generic onboarding plan.",

  // ---- Skill Gaps ----
  "skill_gaps": [
    {
      "skill":    "string  — Canonical skill name (e.g. 'PyTorch').",
      "have":     "string  — Candidate's current level: 'none' | 'beginner' | 'intermediate' | 'advanced'.",
      "need":     "string  — Required level for target role: 'beginner' | 'intermediate' | 'advanced' | 'expert'.",
      "gap":      "string  — Gap magnitude: 'small' | 'medium' | 'large'.",
      "priority": "string  — Priority for addressing: 'critical' | 'high' | 'medium' | 'low'."
    }
  ],

  // ---- Learning Pathway ----
  "pathway": [
    {
      "order":          "integer — 1-indexed position in the learning sequence.",
      "title":          "string  — Module title (e.g. 'Deep Learning Fundamentals').",
      "duration_hours": "number  — Estimated hours to complete this module.",
      "level":          "string  — Difficulty: 'beginner' | 'intermediate' | 'advanced'.",
      "addresses":      "string  — Which skill from skill_gaps this module targets.",
      "priority":       "string  — 'critical' | 'high' | 'medium' | 'low'.",
      "reasoning":      "string  — 1–2 sentence explanation of why this module was placed here, generated by the LLM."
    }
  ]
}
```

### 3.2 Realistic Example

```json
{
  "candidate_name": "Priya Sharma",
  "target_role": "Machine Learning Engineer",
  "summary": "Priya has strong foundations in Python and SQL from her data analyst background but lacks hands-on experience with ML frameworks, deep learning, and MLOps tooling required for the ML Engineer role. A focused 47-hour pathway bridges these gaps, prioritizing PyTorch and model deployment skills.",
  "hours_saved": 34,

  "skill_gaps": [
    {
      "skill": "PyTorch",
      "have": "none",
      "need": "advanced",
      "gap": "large",
      "priority": "critical"
    },
    {
      "skill": "MLOps & Model Deployment",
      "have": "none",
      "need": "intermediate",
      "gap": "large",
      "priority": "critical"
    },
    {
      "skill": "Scikit-learn",
      "have": "beginner",
      "need": "advanced",
      "gap": "medium",
      "priority": "high"
    },
    {
      "skill": "Deep Learning Theory",
      "have": "none",
      "need": "intermediate",
      "gap": "large",
      "priority": "high"
    },
    {
      "skill": "Data Versioning (DVC)",
      "have": "none",
      "need": "intermediate",
      "gap": "medium",
      "priority": "medium"
    }
  ],

  "pathway": [
    {
      "order": 1,
      "title": "Classical ML with Scikit-learn",
      "duration_hours": 8,
      "level": "intermediate",
      "addresses": "Scikit-learn",
      "priority": "high",
      "reasoning": "Priya has basic Scikit-learn exposure from her analyst work. Solidifying this foundation first provides the supervised-learning mental model needed before moving into deep learning frameworks."
    },
    {
      "order": 2,
      "title": "Deep Learning Fundamentals",
      "duration_hours": 10,
      "level": "beginner",
      "addresses": "Deep Learning Theory",
      "priority": "high",
      "reasoning": "Understanding backpropagation, loss functions, and neural network architectures is a prerequisite for effective PyTorch usage. Placing this before PyTorch avoids treating the framework as a black box."
    },
    {
      "order": 3,
      "title": "PyTorch End-to-End",
      "duration_hours": 14,
      "level": "intermediate",
      "addresses": "PyTorch",
      "priority": "critical",
      "reasoning": "PyTorch is the team's primary framework and the largest skill gap. With deep learning theory covered, Priya can now focus on tensor operations, custom datasets, training loops, and model evaluation."
    },
    {
      "order": 4,
      "title": "ML Model Deployment with FastAPI & Docker",
      "duration_hours": 10,
      "level": "intermediate",
      "addresses": "MLOps & Model Deployment",
      "priority": "critical",
      "reasoning": "The role requires shipping models to production. This module covers containerization, serving models behind an API, and basic CI/CD — directly addressing the MLOps gap after Priya can build models."
    },
    {
      "order": 5,
      "title": "Data Versioning with DVC",
      "duration_hours": 5,
      "level": "beginner",
      "addresses": "Data Versioning (DVC)",
      "priority": "medium",
      "reasoning": "DVC is used by the team for experiment tracking. Placing this last lets Priya focus on core competencies first, and DVC is relatively quick to pick up once the ML workflow is understood."
    }
  ]
}
```

---

## 4. `ml_engine.py` Interface

> **Ownership:** The ML team owns everything inside `ml_engine.py`. The Backend team calls exactly one function and never modifies the internals.

```python
"""
ml_engine.py — ML Pipeline Interface

Owner: ML Team
Contract: The backend calls `analyze(resume_path, jd_path)` and receives
          a dict matching the canonical result JSON schema (CONTRACT.md §3).
"""

from typing import Any


def analyze(resume_path: str, jd_path: str) -> dict[str, Any]:
    """
    Run the full ML pipeline: extract text from PDFs, identify skills,
    compute skill gaps via the Claude API and NetworkX skill graph,
    and generate a personalized learning pathway with reasoning traces.

    Parameters
    ----------
    resume_path : str
        Absolute filesystem path to the uploaded resume PDF.
    jd_path : str
        Absolute filesystem path to the uploaded job description PDF.

    Returns
    -------
    dict[str, Any]
        A dictionary whose shape exactly matches the canonical result
        JSON schema defined in CONTRACT.md Section 3:
        {
            "candidate_name":  str,
            "target_role":     str,
            "summary":         str,
            "hours_saved":     int | float,
            "skill_gaps":      list[dict],   # see schema for fields
            "pathway":         list[dict],   # see schema for fields
        }

    Raises
    ------
    ValueError
        If a PDF cannot be parsed or contains no extractable text.
    RuntimeError
        If the Claude API call fails after retries.

    Notes
    -----
    - The ML team owns everything inside this function.
    - The Backend team MUST NOT modify the internals of this module.
    - At integration time, Backend imports this function in main.py:
          from ml_engine import analyze
    """
    pass
```

---

## 5. `mockData.js`

> **Usage:** Save as `frontend/src/mockData.js`. Import on day 1 to build and test the UI before the backend or ML pipeline is ready.

```javascript
// frontend/src/mockData.js
// Mock data matching CONTRACT.md §3 — Canonical Result JSON Schema.
// Owner: Frontend team (day-1 development stub).

const mockResult = {
  candidate_name: "Priya Sharma",
  target_role: "Machine Learning Engineer",
  summary:
    "Priya has strong foundations in Python and SQL from her data analyst background but lacks hands-on experience with ML frameworks, deep learning, and MLOps tooling required for the ML Engineer role. A focused 47-hour pathway bridges these gaps, prioritizing PyTorch and model deployment skills.",
  hours_saved: 34,

  skill_gaps: [
    {
      skill: "PyTorch",
      have: "none",
      need: "advanced",
      gap: "large",
      priority: "critical",
    },
    {
      skill: "MLOps & Model Deployment",
      have: "none",
      need: "intermediate",
      gap: "large",
      priority: "critical",
    },
    {
      skill: "Scikit-learn",
      have: "beginner",
      need: "advanced",
      gap: "medium",
      priority: "high",
    },
    {
      skill: "Deep Learning Theory",
      have: "none",
      need: "intermediate",
      gap: "large",
      priority: "high",
    },
    {
      skill: "Data Versioning (DVC)",
      have: "none",
      need: "intermediate",
      gap: "medium",
      priority: "medium",
    },
  ],

  pathway: [
    {
      order: 1,
      title: "Classical ML with Scikit-learn",
      duration_hours: 8,
      level: "intermediate",
      addresses: "Scikit-learn",
      priority: "high",
      reasoning:
        "Priya has basic Scikit-learn exposure from her analyst work. Solidifying this foundation first provides the supervised-learning mental model needed before moving into deep learning frameworks.",
    },
    {
      order: 2,
      title: "Deep Learning Fundamentals",
      duration_hours: 10,
      level: "beginner",
      addresses: "Deep Learning Theory",
      priority: "high",
      reasoning:
        "Understanding backpropagation, loss functions, and neural network architectures is a prerequisite for effective PyTorch usage. Placing this before PyTorch avoids treating the framework as a black box.",
    },
    {
      order: 3,
      title: "PyTorch End-to-End",
      duration_hours: 14,
      level: "intermediate",
      addresses: "PyTorch",
      priority: "critical",
      reasoning:
        "PyTorch is the team's primary framework and the largest skill gap. With deep learning theory covered, Priya can now focus on tensor operations, custom datasets, training loops, and model evaluation.",
    },
    {
      order: 4,
      title: "ML Model Deployment with FastAPI & Docker",
      duration_hours: 10,
      level: "intermediate",
      addresses: "MLOps & Model Deployment",
      priority: "critical",
      reasoning:
        "The role requires shipping models to production. This module covers containerization, serving models behind an API, and basic CI/CD — directly addressing the MLOps gap after Priya can build models.",
    },
    {
      order: 5,
      title: "Data Versioning with DVC",
      duration_hours: 5,
      level: "beginner",
      addresses: "Data Versioning (DVC)",
      priority: "medium",
      reasoning:
        "DVC is used by the team for experiment tracking. Placing this last lets Priya focus on core competencies first, and DVC is relatively quick to pick up once the ML workflow is understood.",
    },
  ],
};

export default mockResult;
```

---

## 6. Pydantic Models (`models.py`)

> **Usage:** Save as `backend/models.py`. These models enforce the canonical schema at the API boundary.

```python
"""
backend/models.py — Pydantic request/response models.

Owner: Backend team.
All models match CONTRACT.md §3 exactly.
"""

from pydantic import BaseModel


# ──────────────────────────────────────────────
#  Sub-models (match canonical schema §3)
# ──────────────────────────────────────────────

class SkillGap(BaseModel):
    """One row in the skill-gap analysis."""
    skill: str        # Canonical skill name, e.g. "PyTorch"
    have: str         # Candidate's current level: none | beginner | intermediate | advanced
    need: str         # Required level: beginner | intermediate | advanced | expert
    gap: str          # Gap magnitude: small | medium | large
    priority: str     # Priority: critical | high | medium | low


class PathwayModule(BaseModel):
    """One module in the learning pathway."""
    order: int             # 1-indexed position in the sequence
    title: str             # Module title
    duration_hours: float  # Estimated hours to complete
    level: str             # Difficulty: beginner | intermediate | advanced
    addresses: str         # Which skill from skill_gaps this targets
    priority: str          # critical | high | medium | low
    reasoning: str         # LLM-generated explanation of placement


# ──────────────────────────────────────────────
#  Result payload (the canonical schema)
# ──────────────────────────────────────────────

class ResultPayload(BaseModel):
    """Full ML pipeline output — the canonical result schema."""
    candidate_name: str              # Full name from resume
    target_role: str                 # Job title from JD
    summary: str                     # 2–3 sentence executive summary
    hours_saved: float               # Estimated hours saved vs. generic plan
    skill_gaps: list[SkillGap]       # Skill gap analysis rows
    pathway: list[PathwayModule]     # Ordered learning pathway modules


# ──────────────────────────────────────────────
#  API response models
# ──────────────────────────────────────────────

class UploadResponse(BaseModel):
    """Response from POST /api/upload."""
    job_id: str     # UUID v4
    status: str     # Always "processing" on success


class JobStatusResponse(BaseModel):
    """Response from GET /api/status/{job_id}."""
    job_id: str             # Echo of requested job ID
    status: str             # processing | completed | failed
    error: str | None = None  # Error message if failed, else null


class ResultResponse(BaseModel):
    """Response from GET /api/result/{job_id}."""
    job_id: str              # Echo of requested job ID
    status: str              # Always "completed"
    result: ResultPayload    # The full canonical result
```

---

## 7. Integration Checklist

Run these 10 checks at integration time. Every item is binary pass/fail. Target: **all green in under 15 minutes**.

| # | Check | How to verify | Pass / Fail |
|---|---|---|---|
| 1 | **Backend starts** | `cd backend && uvicorn main:app --reload` exits cleanly, logs "Application startup complete". | ☐ |
| 2 | **Mock endpoint works** | `curl http://localhost:8000/api/mock-result` returns valid JSON matching the canonical schema. | ☐ |
| 3 | **Upload returns job_id** | `curl -X POST -F resume=@test.pdf -F job_description=@test_jd.pdf http://localhost:8000/api/upload` returns `{ "job_id": "...", "status": "processing" }`. | ☐ |
| 4 | **Status endpoint polls** | `curl http://localhost:8000/api/status/{job_id}` returns `"processing"` then eventually `"completed"`. | ☐ |
| 5 | **Result endpoint returns full payload** | `curl http://localhost:8000/api/result/{job_id}` returns JSON. Verify all top-level keys: `candidate_name`, `target_role`, `summary`, `hours_saved`, `skill_gaps`, `pathway`. | ☐ |
| 6 | **skill_gaps shape** | Every object in `skill_gaps` has exactly 5 keys: `skill`, `have`, `need`, `gap`, `priority`. No extra, no missing. | ☐ |
| 7 | **pathway shape** | Every object in `pathway` has exactly 7 keys: `order`, `title`, `duration_hours`, `level`, `addresses`, `priority`, `reasoning`. No extra, no missing. | ☐ |
| 8 | **Frontend renders real data** | Change frontend API base URL from mock to `http://localhost:8000`. Upload PDFs. Dashboard renders with no console errors. | ☐ |
| 9 | **Field-name match** | Compare the JSON keys returned by the real `/api/result` response against the keys in `mockData.js`. They are identical sets. | ☐ |
| 10 | **Error handling** | `GET /api/result/{random-uuid}` returns HTTP 404. `GET /api/status/{random-uuid}` returns HTTP 404. No server crash. | ☐ |

---

*End of contract document.*
