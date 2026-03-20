import { useCallback, useMemo, useState } from "react";
import axios from "axios";
import UploadForm from "./components/UploadForm";
import StatusPoller from "./components/StatusPoller";
import ResultDashboard from "./components/ResultDashboard";
import mockResult from "./mockData";

function App() {
  const [jobId, setJobId] = useState("");
  const [status, setStatus] = useState("idle");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const isBusy = status === "uploading" || status === "processing";

  const fetchResult = useCallback(async (id) => {
    try {
      const { data } = await axios.get(`/api/result/${id}`);
      setResult(data.result);
      setStatus("completed");
      setError("");
    } catch (requestError) {
      if (requestError?.response?.status === 202) {
        return;
      }

      const message =
        requestError?.response?.data?.error ||
        requestError?.response?.data?.detail ||
        requestError.message ||
        "Failed to fetch result payload.";

      setStatus("failed");
      setError(message);
    }
  }, []);

  const handleUpload = useCallback(async ({ resumeFile, jobDescriptionFile }) => {
    const formData = new FormData();
    formData.append("resume", resumeFile);
    formData.append("job_description", jobDescriptionFile);

    setStatus("uploading");
    setError("");
    setResult(null);

    try {
      const { data } = await axios.post("/api/upload", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });

      setJobId(data.job_id);
      setStatus("processing");
    } catch (requestError) {
      const message =
        requestError?.response?.data?.detail ||
        requestError.message ||
        "Upload failed. Please check your files and try again.";
      setStatus("failed");
      setError(message);
    }
  }, []);

  const handleStatusUpdate = useCallback(
    async (statusPayload) => {
      if (statusPayload.status === "completed") {
        await fetchResult(statusPayload.job_id);
        return;
      }

      if (statusPayload.status === "failed") {
        setStatus("failed");
        setError(statusPayload.error || "The analysis failed on the server.");
      }
    },
    [fetchResult]
  );

  const handleLoadBackendMock = useCallback(async () => {
    setStatus("processing");
    setError("");

    try {
      const { data } = await axios.get("/api/mock-result");
      setResult(data);
      setJobId("mock-backend");
      setStatus("completed");
    } catch (requestError) {
      setStatus("failed");
      setError(
        requestError?.response?.data?.detail ||
          requestError.message ||
          "Could not load backend mock result."
      );
    }
  }, []);

  const handleLoadLocalMock = useCallback(() => {
    setResult(mockResult);
    setJobId("mock-local");
    setStatus("completed");
    setError("");
  }, []);

  const resetFlow = useCallback(() => {
    setJobId("");
    setStatus("idle");
    setResult(null);
    setError("");
  }, []);

  const statusLabel = useMemo(() => {
    if (status === "uploading") {
      return "Uploading documents";
    }
    if (status === "processing") {
      return "Analyzing skill gaps";
    }
    if (status === "completed") {
      return "Roadmap ready";
    }
    if (status === "failed") {
      return "Failed";
    }
    return "Ready";
  }, [status]);

  return (
    <div className="app-shell">
      <div className="bg-shape bg-shape-left" />
      <div className="bg-shape bg-shape-right" />

      <header className="hero-card">
        <p className="eyebrow">AI-ADAPTIVE ONBOARDING</p>
        <h1>Build a Personalized Training Path in Minutes</h1>
        <p className="hero-copy">
          Upload a resume and role description. The engine parses current capabilities,
          computes skill gaps, and maps an adaptive pathway to role readiness.
        </p>

        <div className="hero-actions">
          <button className="ghost-btn" type="button" onClick={handleLoadBackendMock}>
            Load Backend Mock
          </button>
          <button className="ghost-btn" type="button" onClick={handleLoadLocalMock}>
            Load Local Mock
          </button>
          <button className="ghost-btn" type="button" onClick={resetFlow}>
            Reset
          </button>
        </div>
      </header>

      <main className="top-grid">
        <section className="panel upload-panel">
          <h2>1. Upload Resume + Job Description</h2>
          <UploadForm onSubmit={handleUpload} isBusy={isBusy} />
        </section>

        <section className="panel status-panel">
          <h2>2. Processing Status</h2>
          <div className={`status-badge status-${status}`}>{statusLabel}</div>
          <p className="status-meta">Job ID: {jobId || "Pending"}</p>

          {status === "processing" && (
            <StatusPoller jobId={jobId} onUpdate={handleStatusUpdate} intervalMs={2500} />
          )}

          {status === "failed" && <p className="error-text">{error}</p>}

          {status === "completed" && (
            <p className="success-text">Personalized pathway generated successfully.</p>
          )}

          {(status === "idle" || status === "uploading") && (
            <p className="helper-text">
              Submit two PDF files to trigger extraction, gap analysis, and dynamic pathway generation.
            </p>
          )}
        </section>
      </main>

      {result && (
        <section className="results-wrap">
          <ResultDashboard result={result} />
        </section>
      )}
    </div>
  );
}

export default App;
