// Root component — owns all application state; conditionally renders the active screen.
import { useState, useRef, useCallback } from 'react';
import { uploadDocuments, pollStatus, fetchResult } from './api.js';
import Upload from './components/Upload.jsx';
import Processing from './components/Processing.jsx';
import Results from './components/Results.jsx';
import ErrorScreen from './components/Error.jsx';

export default function App() {
  const [screen, setScreen] = useState('upload');    // "upload" | "processing" | "results" | "error"
  const [jobId, setJobId] = useState(null);
  const [progress, setProgress] = useState(0);
  const [progressLabel, setProgressLabel] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const intervalRef = useRef(null);

  const getLabel = (p) => {
    if (p <= 25) return 'Extracting skills from documents...';
    if (p <= 50) return 'Identifying skill gaps...';
    if (p <= 75) return 'Building your learning pathway...';
    return 'Finalizing your roadmap...';
  };

  const handleUpload = useCallback(async (resumeFile, jdFile) => {
    try {
      setScreen('processing');
      setProgress(0);
      setProgressLabel('Extracting skills from documents...');

      const { job_id } = await uploadDocuments(resumeFile, jdFile);
      setJobId(job_id);

      intervalRef.current = setInterval(async () => {
        try {
          const data = await pollStatus(job_id);
          const p = data.progress || 0;
          setProgress(p);
          setProgressLabel(getLabel(p));

          if (data.status === 'done' || data.status === 'completed') {
            clearInterval(intervalRef.current);
            const resultData = await fetchResult(job_id);
            setResult(resultData);
            setScreen('results');
          } else if (data.status === 'error' || data.status === 'failed') {
            clearInterval(intervalRef.current);
            setError(data.error || 'An unexpected error occurred.');
            setScreen('error');
          }
        } catch (err) {
          clearInterval(intervalRef.current);
          setError(err.message || 'Polling failed.');
          setScreen('error');
        }
      }, 2000);
    } catch (err) {
      setError(err.message || 'Upload failed.');
      setScreen('error');
    }
  }, []);

  const handleReset = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    setScreen('upload');
    setJobId(null);
    setProgress(0);
    setProgressLabel('');
    setResult(null);
    setError(null);
  }, []);

  return (
    <div style={{ minHeight: '100vh' }}>
      {/* Header */}
      <header style={headerStyle}>
        <div style={headerInnerStyle}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={logoStyle}>
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2L2 7l10 5 10-5-10-5z" />
                <path d="M2 17l10 5 10-5" />
                <path d="M2 12l10 5 10-5" />
              </svg>
            </div>
            <div>
              <h1 style={{ fontSize: '20px', fontWeight: 700, color: 'var(--color-text)' }}>
                Adaptive Onboarding Engine
              </h1>
              <p style={{ fontSize: '13px', color: 'var(--color-muted)', marginTop: '2px' }}>
                AI-powered skill gap analysis & personalized learning pathways
              </p>
            </div>
          </div>
        </div>
      </header>

      {/* Screen content */}
      <main style={{ maxWidth: '960px', margin: '0 auto', padding: '40px 20px' }}>
        {screen === 'upload' && <Upload onUpload={handleUpload} />}
        {screen === 'processing' && <Processing progress={progress} progressLabel={progressLabel} />}
        {screen === 'results' && <Results result={result} onReset={handleReset} />}
        {screen === 'error' && <ErrorScreen error={error} onReset={handleReset} />}
      </main>
    </div>
  );
}

const headerStyle = {
  background: 'var(--color-card)',
  borderBottom: '1px solid var(--color-border)',
  padding: '16px 20px',
};

const headerInnerStyle = {
  maxWidth: '960px',
  margin: '0 auto',
};

const logoStyle = {
  width: '40px',
  height: '40px',
  borderRadius: '10px',
  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  flexShrink: 0,
};
