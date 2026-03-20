function PathwayTimeline({ pathway }) {
  if (!pathway?.length) {
    return <p className="helper-text">No pathway steps were generated.</p>;
  }

  const ordered = [...pathway].sort((a, b) => a.order - b.order);

  return (
    <ol className="pathway-list">
      {ordered.map((module) => (
        <li key={`${module.order}-${module.title}`} className="pathway-item">
          <div className="pathway-index">{module.order}</div>
          <div className="pathway-content">
            <div className="pathway-head">
              <h4>{module.title}</h4>
              <span className={`chip chip-priority-${module.priority}`}>{module.priority}</span>
            </div>
            <p className="pathway-meta">
              {module.duration_hours}h · {module.level} · addresses {module.addresses}
            </p>
            <p>{module.reasoning}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

export default PathwayTimeline;
