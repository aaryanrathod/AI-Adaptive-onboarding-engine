import PathwayTimeline from "./PathwayTimeline";
import SkillGapTable from "./SkillGapTable";

function ResultDashboard({ result }) {
  const totalHours = result.pathway.reduce((sum, item) => sum + Number(item.duration_hours || 0), 0);
  const criticalCount = result.skill_gaps.filter((item) => item.priority === "critical").length;

  return (
    <div className="panel result-panel">
      <div className="result-header">
        <div>
          <p className="eyebrow">Candidate Analysis</p>
          <h2>{result.candidate_name}</h2>
          <p className="subtitle">Target role: {result.target_role}</p>
        </div>
      </div>

      <p className="summary-copy">{result.summary}</p>

      <div className="metric-grid">
        <article className="metric-card">
          <h3>{result.hours_saved}</h3>
          <p>Estimated hours saved</p>
        </article>
        <article className="metric-card">
          <h3>{totalHours.toFixed(1)}</h3>
          <p>Total pathway hours</p>
        </article>
        <article className="metric-card">
          <h3>{criticalCount}</h3>
          <p>Critical gaps detected</p>
        </article>
      </div>

      <section className="result-section">
        <h3>Skill Gap Matrix</h3>
        <SkillGapTable skillGaps={result.skill_gaps} />
      </section>

      <section className="result-section">
        <h3>Adaptive Learning Pathway</h3>
        <PathwayTimeline pathway={result.pathway} />
      </section>
    </div>
  );
}

export default ResultDashboard;
