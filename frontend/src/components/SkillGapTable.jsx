function SkillGapTable({ skillGaps }) {
  if (!skillGaps?.length) {
    return <p className="helper-text">No skill gaps found for this candidate and role.</p>;
  }

  return (
    <div className="table-wrap">
      <table className="skill-table">
        <thead>
          <tr>
            <th>Skill</th>
            <th>Have</th>
            <th>Need</th>
            <th>Gap</th>
            <th>Priority</th>
          </tr>
        </thead>
        <tbody>
          {skillGaps.map((item) => (
            <tr key={item.skill}>
              <td>{item.skill}</td>
              <td>{item.have}</td>
              <td>{item.need}</td>
              <td>
                <span className={`chip chip-gap-${item.gap}`}>{item.gap}</span>
              </td>
              <td>
                <span className={`chip chip-priority-${item.priority}`}>{item.priority}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default SkillGapTable;
