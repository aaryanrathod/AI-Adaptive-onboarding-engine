# AI-Adaptive Onboarding Engine

Welcome to the **AI-Adaptive Onboarding Engine**! This project is an AI-driven adaptive learning system designed to parse a candidate's resume and a target job description, identify skill gaps, and autonomously generate a personalized training pathway. 

Built for the **ARTPARK CodeForge Hackathon 2026**.

---

## 🚀 How to Run (For Evaluators)

Follow these step-by-step instructions to load the project in Docker and run it on your local machine.

### Step 1: Prerequisites
- **Docker** and **Docker Compose** installed on your machine.
- A **Google Gemini API Key** (the free tier is sufficient for testing).

### Step 2: Clone the Repository
Open your terminal and clone the project:
```bash
git clone <your-repo-url>
cd AI-Adaptive-onboarding-engine
```

### Step 3: Set up your Environment Variables
The backend requires a Google Gemini API key to parse PDFs. 
1. Navigate to the `backend` folder.
2. Copy the `.env.example` file to create a new `.env` file:
   ```bash
   cp backend/.env.example backend/.env
   ```
3. Open `backend/.env` in any text editor and paste your API key:
   ```env
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

### Step 4: Build and Run with Docker
From the **root folder** of the project (where the `docker-compose.yml` file is located), run the following command to build the images and start the containers in detached mode:
```bash
docker compose up --build -d
```
*Note: Depending on your Docker version, the command might be `docker-compose up --build -d`.*

### Step 5: Access the Application
Once the build is complete and the containers are running:
1. Open your web browser.
2. Navigate to: **`http://localhost`**
*(Note: Be sure to use `http://`, not `https://`)*

The system is now fully operational! The React frontend is running on port 80, and the Python backend is running on port 8000.

---

## 🧠 What is happening behind the scenes?

When you run the Docker command and interact with the website, here is exactly what is happening in the system:

### 1. The Docker Architecture
When you run `docker compose up --build -d`, Docker spins up two isolated containers on a private internal network (`onboarding_network`):
* **`onboarding_backend`**: A Python FastAPI server. It mounts a temporary volume (`/tmp`) to temporarily hold your uploaded PDFs. It securely reads your `.env` file to access the Gemini API.
* **`onboarding_frontend`**: A lightweight Nginx web server serving the compiled React/Vite frontend. It listens on port 80 and serves the UI to your browser.

### 2. The User Journey & Data Flow
Here is the step-by-step process of what happens when you use the app:

**A. Upload & Orchestration**
1. You upload a Resume PDF and a Job Description PDF via the UI.
2. The React frontend sends these files to the backend (`/api/upload`).
3. The backend saves these to temporary files, creates a unique `job_id`, and immediately returns it to the frontend.
4. The backend kicks off a **background processing thread** so the main server doesn't freeze. The frontend begins polling `/api/status/{job_id}` every two seconds to update the UI progress bar.

**B. AI Parsing (Gemini 1.5 Pro)**
1. The **Parser Engine** sends the PDFs to the Gemini API. 
2. Armed with a strict prompt and the engine's canonical skill vocabulary, Gemini extracts the candidate's name, target role, and standardizes all technical skills into predefined proficiency levels (`none`, `beginner`, `intermediate`, `advanced`).

**C. The Gap Engine**
1. The system cross-references the skills the candidate *has* with the skills the job *needs*.
2. It assigns a numeric gap score: `Gap = need_level - have_level` (0-3).
3. Gaps are assigned priorities (`3 = critical`, `2 = high`, `1 = medium`).

**D. The Core: The Roadmap Engine (Adaptive Pathing & Matching)**  
This is the **technical heart of the application**. We did not rely on LLMs to generate the roadmap because LLMs hallucinate courses and ignore prerequisite ordering. Instead, we built a deterministic, algorithmic pipeline using Computer Science fundamentals:

1. **The Skill Graph & Kahn's Algorithm**  
   The engine loads a directed acyclic graph (DAG) of technical skills from `skill-graph.json` (derived from the O*NET taxonomy). It then runs a modified **Kahn's Topological Sort** combined with a Priority Queue. 
   * *Why?* To ensure the candidate never learns a dependent skill before its prerequisite (e.g., you cannot learn *PyTorch* until you've cleared the prerequisite of *Python* and *Deep Learning Theory*).
   * *How?* The algorithm calculates the "in-degree" (number of blocking prerequisites) for every skill gap. Zero in-degree skills are pushed to a queue. The queue is resolved by popping the highest priority gaps (`critical` gaps go first), assigning a course, decrementing the in-degree of all dependent skills, and looping until the entire roadmap is safely ordered.

2. **Dual-Gate Fuzzy Course Matching**  
   Once the skills are ordered, the engine must find the perfect course from the 55+ course catalog (`catalog.json`). To prevent false positives (e.g., matching "Distributed Computing" to "Quantum Computing" because they share "Computing"), we built a two-gate fuzzy matching algorithm:
   * **Gate 1 (SequenceMatcher):** Requires a `difflib` character ratio of at least 60% similarity.
   * **Gate 2 (Jaccard Overlap):** Requires a word-level overlap of at least 35%. 
   * **Scoring Matrix:** The final selected course is chosen based on a weighted score: 70% skill name match, 30% difficulty level fit (the engine calculates the candidate's exact target level: `current_level + 1`).

3. **Deterministic Reasoning & ROI Calculation**  
   Finally, the engine generates an English explanation for *why* each course was chosen. By dynamically injecting the candidate's current stats (`have_level`, `need_level`, `priority`) into rule-based templates, the engine provides clear justifications with **0% hallucination risk and zero LLM API cost**. It mathematically proves the ROI by comparing the dynamically assigned hours against the standard total catalog hours to show precisely how much training time was saved.

**E. Results Delivery**
1. The backend background thread marks the job as `done`.
2. The frontend pulls the final calculated JSON via `/api/result/{job_id}`.
3. The UI renders the Skill Gap Analysis table, the step-by-step personalized learning pathway (with AI-generated reasoning traces), and calculates the total hours of redundant training saved!

---

## 📚 Datasets & Customization

The system is highly modular and relies on JSON files rather than hardcoded logic databases:

| Dataset | File Location | Purpose |
|---|---|---|
| **Skill Graph** | `backend/skill-graph.json` | Prerequisite logic built from O*NET 29.0 taxonomy. Defines what skills block other skills. |
| **Course Catalog** | `backend/catalog.json` | Ground truth for all course matching. Contains 55 courses. To customize this for a specific company, simply replace the JSON entries! |

## 🛠️ Tech Stack summary

* **LLM**: Google Gemini 1.5 Pro (used exclusively for NLP skill extraction).
* **Adaptive Logic**: Custom Python implementation of Kahn's Algorithm + fuzzy word matching.
* **Backend**: FastAPI, Python 3.11, NetworkX, Uvicorn.
* **Frontend**: React 18, Vite, standard CSS.
* **Infrastructure**: Docker, Docker Compose, Nginx.

---

### Graceful Shutdown
When you are done evaluating the system, you can gracefully shut down the Docker containers and clean up your environment by running:
```bash
docker compose down
```
