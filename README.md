# AI-Adaptive Onboarding Engine

The **AI-Adaptive Onboarding Engine** automatically extracts candidate skills from a resume, compares them against required skills from a job description, and dynamically generates a personalized, sequenced learning pathway that prioritizes bridging critical skill gaps.

By intelligently assigning courses that are exactly one level above the candidate’s baseline, the engine accelerates onboarding and completely eliminates redundant training.

---

## 🌟 Key Features

### Context-Aware Skill Extraction
Instead of evaluating a resume blindly in a vacuum, the backend first parses the exact skill requirements from the Job Description. It then dynamically injects those requirements—along with a canonical vocabulary—into the resume evaluation prompt (`focus_skills`). This guarantees zero-shot alignment, ensuring the LLM matches terminologies perfectly without needing slow embedding models.

### Adaptive DAG Pathing Algorithm
Training modules are modeled as a **Directed Acyclic Graph (DAG)**. 
- **Kahn's Topological Sort:** Ensures candidates learn prerequisites before advanced topics.
- **Priority Queueing:** Sorts critical unblocked gaps ahead of medium/low gaps.
- **Level-Aware Matching:** Uses fuzzy string matching (`difflib`) to locate catalog courses perfectly targeted to bridge the numerical gap between the candidate's existing baseline and the required competency.

### Non-Hallucinated Deterministic Reasoning
Every assigned learning module generates a fully deterministic, rule-based reasoning trace. Instead of relying on the LLM to write explanations (which introduces hallucination risk), the engine directly explains its mathematical logic (e.g., *"Candidate has beginner-level experience in Scikit-learn, while the role requires advanced..."*).

---

## 🛠️ Technology Stack
Every tool in this stack was chosen for precision, speed, and zero latency overhead.

- **Frontend:** React.js + Vanilla CSS (Minimal component library, completely responsive)
- **Backend:** Python + FastAPI (Async REST architecture)
- **Document Parsing:** `pdfplumber` (Fast, robust PDF extraction)
- **LLM Engine:** Google Gemini 2.5 Flash (Targeted JSON generation)
- **Graph Algorithm Toolkit:** NetworkX (DAG processing)
- **Catalog Dataset:** Structured O*NET 28.0 canonical vocabulary

---

## 🚀 How It Works

1. **Document Upload:** The user uploads a Resume and Job Description (PDFs).
2. **Extraction:** The backend `Parser` translates unstructured files into structured JSON utilizing Gemini 2.5.
3. **Gap Analysis:** A numerical gap matrix (`Need - Have`) is computed.
4. **Pathway Generation:** The gap list is sorted via Kahn's algorithm, cross-referenced with `catalog.json`, and mapped to `skill-graph.json` prerequisites.
5. **UI Rendering:** The React frontend visualizes the personalized pathway alongside exact "Hours Saved" metrics.

---

## 💻 Getting Started (Local Development)

### 1. Backend Setup
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a Virtual Environment:
   ```bash
   python -m venv env
   source env/Scripts/activate  # On Windows Git Bash
   ```
3. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your Environment Variables:
   Add your Gemini API key to `.env` or export it into your terminal session.
   ```bash
   export GOOGLE_API_KEY="your_actual_gemini_api_key_here"
   ```
5. Start the FastAPI server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

### 2. Frontend Setup
1. Open a new terminal and navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
4. Open the link provided by Vite (typically `http://localhost:5173`) in your browser to test the engine end-to-end!
