// Upload screen — two drag-and-drop file zones for Resume and Job Description PDFs.
import { useState, useRef } from 'react';

export default function Upload({ onUpload }) {
  const [resumeFile, setResumeFile] = useState(null);
  const [jdFile, setJdFile] = useState(null);
  const [validationError, setValidationError] = useState('');
  const resumeInputRef = useRef(null);
  const jdInputRef = useRef(null);

  const handleAnalyze = () => {
    if (!resumeFile || !jdFile) {
      setValidationError('Please upload both files');
      return;
    }
    setValidationError('');
    onUpload(resumeFile, jdFile);
  };

  return (
    <div style={{ textAlign: 'center' }}>
      <h2 style={{ fontSize: '28px', fontWeight: 700, marginBottom: '8px' }}>
        Upload your documents
      </h2>
      <p style={{ color: 'var(--color-muted)', fontSize: '15px', maxWidth: '520px', margin: '0 auto 36px' }}>
        Upload your resume and the job description to generate your personalized learning pathway
      </p>

      <div style={{ display: 'flex', gap: '20px', justifyContent: 'center', flexWrap: 'wrap', marginBottom: '28px' }}>
        <DropZone
          label="Resume PDF"
          file={resumeFile}
          onFile={setResumeFile}
          inputRef={resumeInputRef}
          icon={<ResumeIcon />}
        />
        <DropZone
          label="Job Description PDF"
          file={jdFile}
          onFile={setJdFile}
          inputRef={jdInputRef}
          icon={<JdIcon />}
        />
      </div>

      {validationError && (
        <p style={{ color: 'var(--color-critical)', fontSize: '13px', marginBottom: '16px' }}>
          {validationError}
        </p>
      )}

      <button
        id="analyze-button"
        onClick={handleAnalyze}
        disabled={!resumeFile || !jdFile}
        style={{
          ...buttonStyle,
          opacity: !resumeFile || !jdFile ? 0.5 : 1,
          cursor: !resumeFile || !jdFile ? 'not-allowed' : 'pointer',
        }}
      >
        Analyze →
      </button>
    </div>
  );
}

function DropZone({ label, file, onFile, inputRef, icon }) {
  const [isDragging, setIsDragging] = useState(false);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };
  const handleDragLeave = () => setIsDragging(false);
  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const f = e.dataTransfer.files[0];
    if (f && f.type === 'application/pdf') onFile(f);
  };
  const handleClick = () => inputRef.current?.click();
  const handleChange = (e) => {
    const f = e.target.files[0];
    if (f) onFile(f);
  };

  return (
    <div
      onClick={handleClick}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      style={{
        ...dropZoneStyle,
        borderColor: file
          ? 'var(--color-none)'
          : isDragging
            ? 'var(--color-primary)'
            : 'var(--color-border)',
        borderStyle: isDragging || file ? 'solid' : 'dashed',
        background: isDragging ? 'rgba(108,99,255,0.04)' : 'var(--color-card)',
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pdf"
        onChange={handleChange}
        style={{ display: 'none' }}
      />
      <div style={{ marginBottom: '12px', color: file ? 'var(--color-none)' : 'var(--color-muted)' }}>
        {icon}
      </div>
      <p style={{ fontWeight: 600, fontSize: '14px', marginBottom: '4px' }}>{label}</p>
      {file ? (
        <p style={{ color: 'var(--color-none)', fontSize: '13px', wordBreak: 'break-all' }}>
          ✓ {file.name}
        </p>
      ) : (
        <p style={{ color: 'var(--color-muted)', fontSize: '13px' }}>
          Drag & drop or click to browse
        </p>
      )}
    </div>
  );
}

/* ── SVG Icons ── */

function ResumeIcon() {
  return (
    <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
      <line x1="16" y1="17" x2="8" y2="17" />
      <polyline points="10 9 9 9 8 9" />
    </svg>
  );
}

function JdIcon() {
  return (
    <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <rect x="2" y="3" width="20" height="18" rx="2" ry="2" />
      <line x1="8" y1="7" x2="16" y2="7" />
      <line x1="8" y1="11" x2="16" y2="11" />
      <line x1="8" y1="15" x2="12" y2="15" />
    </svg>
  );
}

/* ── Styles ── */

const dropZoneStyle = {
  width: '280px',
  padding: '40px 24px',
  borderRadius: '12px',
  border: '2px dashed var(--color-border)',
  cursor: 'pointer',
  transition: 'all 0.2s ease',
  textAlign: 'center',
};

const buttonStyle = {
  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
  color: '#fff',
  border: 'none',
  padding: '12px 32px',
  borderRadius: '8px',
  fontSize: '15px',
  fontWeight: 600,
  cursor: 'pointer',
  transition: 'opacity 0.2s ease',
};
