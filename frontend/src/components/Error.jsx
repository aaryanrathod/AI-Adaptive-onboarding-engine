// Error screen — displays an error message with a retry button.

export default function ErrorScreen({ error, onReset }) {
  return (
    <div style={containerStyle}>
      {/* Red X icon */}
      <div style={iconWrapStyle}>
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
          <line x1="18" y1="6" x2="6" y2="18" />
          <line x1="6" y1="6" x2="18" y2="18" />
        </svg>
      </div>

      <h2 style={{ fontSize: '22px', fontWeight: 700, marginBottom: '8px' }}>
        Something went wrong
      </h2>
      <p style={{ color: 'var(--color-muted)', fontSize: '14px', maxWidth: '400px', lineHeight: '1.7', marginBottom: '28px' }}>
        {error || 'An unexpected error occurred. Please try again.'}
      </p>
      <button id="try-again-button" onClick={onReset} style={buttonStyle}>
        Try again →
      </button>
    </div>
  );
}

const containerStyle = {
  textAlign: 'center',
  maxWidth: '480px',
  margin: '80px auto 0',
};

const iconWrapStyle = {
  width: '64px',
  height: '64px',
  borderRadius: '50%',
  background: 'var(--color-critical)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  margin: '0 auto 24px',
};

const buttonStyle = {
  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
  color: '#fff',
  border: 'none',
  padding: '12px 28px',
  borderRadius: '8px',
  fontSize: '15px',
  fontWeight: 600,
  cursor: 'pointer',
};
