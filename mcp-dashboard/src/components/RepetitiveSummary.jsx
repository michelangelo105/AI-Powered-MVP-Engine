import React from "react";
import "./RepetitiveSummary.css";

const getMostFrequentAnomalies = (anomalies) => {
  const countMap = new Map();

  for (const a of anomalies) {
    const key = a.metric;

    if (!countMap.has(key)) {
      countMap.set(key, {
        metric: a.metric,
        count: 1,
        sampleReason: a.reason,
        sampleMitigation: a.mitigation,
      });
    } else {
      const existing = countMap.get(key);
      countMap.set(key, {
        ...existing,
        count: existing.count + 1,
      });
    }
  }

  return Array.from(countMap.values())
    .sort((a, b) => b.count - a.count)
     // top 5 repeated metrics
};

const RepetitiveSummary = ({ anomalies }) => {
  const topRepeated = getMostFrequentAnomalies(anomalies);

  return (
    <div className="repetitive-summary">
      <h2 className="summary-title">Top 5 Repetitive Anomalies</h2>
      {topRepeated.length === 0 && (
        <p className="no-data">No anomalies to display.</p>
      )}
      {topRepeated.map((item, idx) => (
        <div key={idx} className="summary-card">
          <p>
            <strong>Metric:</strong> <span className="metric">{item.metric}</span>
          </p>
          <p>
            <strong>Occurrences:</strong> <span className="count">{item.count}</span>
          </p>
          <p>
            <strong>Example Reason:</strong> <span className="reason">{item.sampleReason}</span>
          </p>
          <p>
            <strong>Example Mitigation:</strong> <span className="mitigation">{item.sampleMitigation}</span>
          </p>
        </div>
      ))}
    </div>
  );
};

export default RepetitiveSummary;
