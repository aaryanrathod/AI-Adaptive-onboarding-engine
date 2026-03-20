// Processing screen — progress bar with animated pipeline step indicators.

export default function Processing({ progress, progressLabel }) {
  const steps = [
    { label: 'Parsing documents', threshold: 25 },
    { label: 'Mapping skill gaps', threshold: 50 },
    { label: 'Building pathway', threshold: 75 },
  ];

  return (
    <div style={{ textAlign: 'center', maxWidth: '520px', margin: '60px auto 0' }}>
      <div style={pulseIconStyle}>
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--color-primary)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 6v6l4 2" />
        </svg>
      </div>

      <h2 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>
        Analyzing your profile...
      </h2>
      <p style={{ color: 'var(--color-muted)', fontSize: '14px', marginBottom: '32px' }}>
        {progressLabel}
      </p>

      {/* Progress bar */}
      <div style={trackStyle}>
        <div
          className="progress-fill"
          style={{
            ...fillStyle,
            width: `${progress}%`,
          }}
        />
      </div>
      <p style={{ fontSize: '13px', color: 'var(--color-muted)', marginTop: '8px', marginBottom: '40px' }}>
        {progress}% complete
      </p>

      {/* Step indicators */}
      <div style={{ display: 'flex', justifyContent: 'center', gap: '40px' }}>
        {steps.map((step, i) => {
          const prevThreshold = i === 0 ? 0 : steps[i - 1].threshold;
          let status; // 'done' | 'active' | 'pending'
          if (progress > step.threshold) status = 'done';
          else if (progress > prevThreshold) status = 'active';
          else status = 'pending';

          return (
            <div key={step.label} style={{ textAlign: 'center', width: '100px' }}>
              <div style={{ marginBottom: '8px', display: 'flex', justifyContent: 'center' }}>
                {status === 'done' && <Checkmark />}
                {status === 'active' && <Spinner />}
                {status === 'pending' && <Dot />}
              </div>
              <p style={{
                fontSize: '12px',
                fontWeight: 600,
                color: status === 'pending' ? 'var(--color-muted)' : 'var(--color-text)',
              }}>
                {step.label}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Checkmark() {
  return (
    <div style={{
      width: '28px', height: '28px', borderRadius: '50%',
      background: 'var(--color-none)', display: 'flex',
      alignItems: 'center', justifyContent: 'center',
    }}>
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="20 6 9 17 4 12" />
      </svg>
    </div>
  );
}

function Spinner() {
  return (
    <div style={{
      width: '28px', height: '28px', borderRadius: '50%',
      border: '3px solid var(--color-border)',
      borderTopColor: 'var(--color-primary)',
      animation: 'spin 0.8s linear infinite',
    }} />
  );
}

function Dot() {
  return (
    <div style={{
      width: '28px', height: '28px', borderRadius: '50%',
      background: 'var(--color-border)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--color-muted)' }} />
    </div>
  );
}

const pulseIconStyle = {
  width: '64px', height: '64px', borderRadius: '50%',
  background: 'rgba(108,99,255,0.08)',
  display: 'flex', alignItems: 'center', justifyContent: 'center',
  margin: '0 auto 24px',
};

const trackStyle = {
  height: '8px', borderRadius: '4px',
  background: 'var(--color-border)',
  overflow: 'hidden',
};

const fillStyle = {
  height: '100%', borderRadius: '4px',
  background: 'linear-gradient(90deg, var(--color-primary), var(--color-primary-light))',
};
