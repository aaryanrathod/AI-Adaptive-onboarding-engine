// Results screen — summary bar, skill gap table, and learning pathway with collapsible reasoning.
import { useState } from 'react';

export default function Results({ result, onReset }) {
  if (!result) return null;

  const totalHours = result.pathway.reduce((sum, m) => sum + m.duration_hours, 0);
  const gapsToShow = result.skill_gaps.filter((g) => g.priority !== 'none');

  return (
    <div>
      {/* Section 1 — Summary bar */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <h2 style={{ fontSize: '22px', fontWeight: 700 }}>
              {result.candidate_name}
              <span style={{ color: 'var(--color-muted)', fontWeight: 400, fontSize: '16px' }}> → </span>
              <span style={{ color: 'var(--color-primary)' }}>{result.target_role}</span>
            </h2>
          </div>
          <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
            <MetricChip label={`${result.pathway.length} modules`} icon="📚" />
            <MetricChip label={`${totalHours} hrs total`} icon="⏱️" />
            <MetricChip label={`${result.hours_saved} hrs saved`} icon="⚡" />
          </div>
        </div>
        <p style={{ color: 'var(--color-muted)', fontSize: '14px', marginTop: '14px', lineHeight: '1.7' }}>
          {result.summary}
        </p>
      </div>

      {/* Section 2 — Skill gap table */}
      <div className="card" style={{ marginBottom: '24px', padding: '0', overflow: 'hidden' }}>
        <div style={{ padding: '20px 20px 12px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 700 }}>Skill Gap Analysis</h3>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table style={tableStyle}>
            <thead>
              <tr>
                <th style={thStyle}>Skill</th>
                <th style={thStyle}>Current Level</th>
                <th style={thStyle}>Required Level</th>
                <th style={thStyle}>Gap</th>
                <th style={thStyle}>Priority</th>
              </tr>
            </thead>
            <tbody>
              {gapsToShow.map((g) => (
                <tr key={g.skill}>
                  <td style={tdStyle}>
                    <span style={{ fontWeight: 600, fontSize: '14px' }}>{g.skill}</span>
                  </td>
                  <td style={tdStyle}>
                    <LevelBar value={levelToPercent(g.have)} color="var(--color-none)" label={g.have} />
                  </td>
                  <td style={tdStyle}>
                    <LevelBar value={levelToPercent(g.need)} color="var(--color-primary)" label={g.need} />
                  </td>
                  <td style={{ ...tdStyle, textAlign: 'center' }}>
                    <span style={{ fontWeight: 700, fontSize: '13px', color: priorityColor(g.priority) }}>
                      {g.gap}
                    </span>
                  </td>
                  <td style={tdStyle}>
                    <span className="badge" style={{ background: priorityBg(g.priority), color: priorityColor(g.priority) }}>
                      {g.priority}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section 3 — Learning pathway */}
      <div style={{ marginBottom: '32px' }}>
        <h3 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '16px' }}>Learning Pathway</h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {result.pathway.map((mod) => (
            <PathwayCard key={mod.order} module={mod} />
          ))}
        </div>
      </div>

      {/* Start over */}
      <div style={{ textAlign: 'center', marginTop: '20px', paddingBottom: '40px' }}>
        <button id="start-over-button" onClick={onReset} style={resetBtnStyle}>
          Start over →
        </button>
      </div>
    </div>
  );
}

/* ── Sub-components ── */

function MetricChip({ label, icon }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '6px',
      padding: '6px 14px', borderRadius: '20px',
      background: 'var(--color-bg)', fontSize: '13px', fontWeight: 600,
    }}>
      <span>{icon}</span>
      <span>{label}</span>
    </div>
  );
}

function LevelBar({ value, color, label }) {
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
        <span style={{ fontSize: '12px', color: 'var(--color-muted)', textTransform: 'capitalize' }}>{label}</span>
      </div>
      <div style={{ height: '6px', borderRadius: '3px', background: 'var(--color-border)', width: '100px' }}>
        <div style={{ height: '100%', borderRadius: '3px', background: color, width: `${value}%`, transition: 'width 0.3s ease' }} />
      </div>
    </div>
  );
}

function PathwayCard({ module: mod }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="card" style={{ borderLeft: `4px solid ${priorityColor(mod.priority)}`, padding: '16px 20px' }}>
      {/* Top row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
        <span style={{ fontSize: '28px', fontWeight: 700, color: 'var(--color-border)', lineHeight: 1, minWidth: '36px' }}>
          {String(mod.order).padStart(2, '0')}
        </span>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span style={{ fontWeight: 700, fontSize: '15px' }}>{mod.title}</span>
            <span className="badge" style={{ background: levelBg(mod.level), color: levelColor(mod.level) }}>
              {mod.level}
            </span>
          </div>
          {/* Middle row */}
          <p style={{ color: 'var(--color-muted)', fontSize: '13px', marginTop: '4px' }}>
            Addresses: {mod.addresses}
          </p>
        </div>
        <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--color-muted)', whiteSpace: 'nowrap' }}>
          {mod.duration_hours} hrs
        </span>
      </div>

      {/* Bottom row — collapsible reasoning */}
      <div style={{ marginTop: '10px' }}>
        <button
          onClick={() => setExpanded(!expanded)}
          style={{
            background: 'none', border: 'none', cursor: 'pointer',
            color: 'var(--color-primary)', fontSize: '13px', fontWeight: 600,
            padding: '4px 0', display: 'flex', alignItems: 'center', gap: '4px',
          }}
        >
          Why this module? {expanded ? '▲' : '▼'}
        </button>
        {expanded && (
          <p style={{
            color: 'var(--color-muted)', fontSize: '13px', lineHeight: '1.7',
            marginTop: '8px',
            borderLeft: '2px solid var(--color-border)', paddingLeft: '12px',
          }}>
            {mod.reasoning}
          </p>
        )}
      </div>
    </div>
  );
}

/* ── Helpers ── */

function levelToPercent(level) {
  const map = { none: 0, beginner: 25, intermediate: 50, advanced: 75, expert: 100 };
  return map[level] ?? 0;
}

function priorityColor(p) {
  const map = { critical: 'var(--color-critical)', high: 'var(--color-high)', medium: 'var(--color-medium)', low: 'var(--color-none)', none: 'var(--color-none)' };
  return map[p] || 'var(--color-muted)';
}

function priorityBg(p) {
  const map = { critical: '#FFF5F5', high: '#FFFAF0', medium: '#FFFFF0', low: '#F0FFF4', none: '#F0FFF4' };
  return map[p] || '#F7FAFC';
}

function levelBg(l) {
  const map = { beginner: '#F0FFF4', intermediate: '#EBF8FF', advanced: '#FAF5FF' };
  return map[l] || '#F7FAFC';
}

function levelColor(l) {
  const map = { beginner: '#38A169', intermediate: '#3182CE', advanced: '#805AD5' };
  return map[l] || '#718096';
}

/* ── Styles ── */

const tableStyle = {
  width: '100%', borderCollapse: 'collapse', fontSize: '14px',
};

const thStyle = {
  textAlign: 'left', padding: '10px 20px', fontWeight: 600,
  fontSize: '12px', color: 'var(--color-muted)', textTransform: 'uppercase',
  letterSpacing: '0.5px', borderBottom: '1px solid var(--color-border)',
};

const tdStyle = {
  padding: '14px 20px', borderBottom: '1px solid var(--color-border)',
  verticalAlign: 'middle',
};

const resetBtnStyle = {
  background: 'none', border: '2px solid var(--color-border)',
  padding: '10px 28px', borderRadius: '8px', fontSize: '14px',
  fontWeight: 600, color: 'var(--color-text)', cursor: 'pointer',
  transition: 'border-color 0.2s ease',
};
