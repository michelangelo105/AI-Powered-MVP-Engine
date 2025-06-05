import React from "react";
import "./Prioritized_Summary.css";

const PrioritizedSummary = ({ prioritized }) => {
  if (!prioritized || prioritized.length === 0) {
    return <p className="no-data-text">No prioritized anomalies.</p>;
  }

  return (
    <div className="prioritized-summary">
      <h2 className="summary-title">Prioritized Anomalies</h2>
      {prioritized.map((item, idx) => (
        <div key={idx} className="prioritized-card">
          <div className="priority-badge">{item.priority_rank}</div>
          <div className="card-content">
            <p>
              <strong>Metric:</strong> <span>{item.metric}</span>
            </p>
            <p>
              <strong>Reason:</strong> <span>{item.reason}</span>
            </p>
            <p>
              <strong>Justification:</strong> <span>{item.justification}</span>
            </p>
            <p>
              <strong>Mitigation:</strong> <span>{item.mitigation}</span>
            </p>
          </div>
        </div>
      ))}
    </div>
  );
};

export default PrioritizedSummary;
