// API abstraction layer — all fetch calls live here. Components never call fetch directly.
import mockResult from './mockData.js';

const USE_MOCK = false;

/**
 * Upload resume and job description documents.
 * In mock mode: fakes a 3-second delay, returns { job_id: "mock-123" }.
 * In real mode: converts files to base64, POSTs to /api/upload.
 */
export async function uploadDocuments(resumeFile, jdFile) {
  if (USE_MOCK) {
    return new Promise((resolve) => {
      setTimeout(() => resolve({ job_id: 'mock-123' }), 3000);
    });
  }

  const toBase64 = (file) =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });

  const [resume, jd] = await Promise.all([toBase64(resumeFile), toBase64(jdFile)]);

  const res = await fetch('/api/upload', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ resume, jd }),
  });

  if (!res.ok) throw new Error('Upload failed');
  return res.json();
}

/**
 * Poll job processing status.
 * In mock mode: simulates progress incrementing by 15 each call, resolving to "done" at 100.
 * In real mode: GETs /api/status/{jobId}.
 */
let mockProgress = 0;

export async function pollStatus(jobId) {
  if (USE_MOCK) {
    mockProgress = Math.min(mockProgress + 15, 100);
    const status = mockProgress >= 100 ? 'done' : 'processing';
    return { status, progress: mockProgress };
  }

  const res = await fetch(`/api/status/${jobId}`);
  if (!res.ok) throw new Error('Status check failed');
  return res.json();
}

/**
 * Fetch the full analysis result for a completed job.
 * In mock mode: returns mockData directly.
 * In real mode: GETs /api/result/{jobId} — backend returns the raw result dict.
 */
export async function fetchResult(jobId) {
  if (USE_MOCK) {
    mockProgress = 0; // reset for next run
    return mockResult;
  }

  const res = await fetch(`/api/result/${jobId}`);
  if (!res.ok) throw new Error('Failed to fetch result');
  return res.json();
}

/**
 * Fetch hardcoded mock result from the backend.
 * Always makes a real network call — used for backend testing.
 */
export async function fetchMockResult() {
  const res = await fetch('/api/mock-result');
  if (!res.ok) throw new Error('Failed to fetch mock result');
  return res.json();
}
