# AI-Adaptive Onboarding Engine

End-to-end implementation of an adaptive onboarding system that:
- Parses Resume + Job Description PDFs.
- Extracts skills and estimates current and target proficiency.
- Computes role-specific skill gaps.
- Generates a personalized learning pathway with ordering logic and reasoning.
- Serves a web UI for upload, polling, and dashboard visualization.

## Project Structure

- backend
  - FastAPI APIs, job queue, and analysis engine.
- frontend
  - React + Vite application for upload and pathway visualization.

## Features Implemented

### Intelligent Parsing
- PDF text extraction using pypdf.
- Skill detection using canonical skill aliases.
- Candidate skill-level inference from context cues and years-of-experience patterns.
- Target-level inference from job-description requirement signals.

### Dynamic Mapping (Adaptive Pathway)
- Skill-gap detection based on current vs required levels.
- Priority assignment (critical/high/medium/low).
- Dependency-aware ordering using a directed acyclic graph with networkx topological sort.
- Module duration estimation based on gap magnitude.
- Optional Gemini summary generation using GEMINI_API_KEY with deterministic fallback.

### Functional Interface
- Resume/JD PDF upload form.
- Status polling workflow.
- Results dashboard with:
  - executive summary,
  - metrics,
  - skill-gap table,
  - adaptive pathway timeline.

## API Endpoints

- POST /api/upload
- GET /api/status/{job_id}
- GET /api/result/{job_id}
- GET /api/mock-result

All payloads follow the canonical schema from CONTRACTS.md.

## Local Setup

### 1) Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs on http://localhost:8000.

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on http://localhost:5173 and proxies /api to backend.

## Docker Setup

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000

## Dependency List

### Backend
- fastapi
- uvicorn
- python-multipart
- pydantic
- pypdf
- networkx
- python-dotenv
- requests

### Frontend
- react
- react-dom
- axios
- vite
- @vitejs/plugin-react

## Notes

- Place GEMINI_API_KEY in .env to enable LLM-generated summary refinement.
- If Gemini is unavailable, the system still works using deterministic heuristic summaries.
- The adaptive pathing logic is original and implemented in backend/ml_engine.py.
