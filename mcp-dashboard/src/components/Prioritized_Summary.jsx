import React from "react";
import "./Prioritized_Summary.css";

// Utility to parse and clean mitigation data
const parseMitigation = (mitigationText) => {
  if (!mitigationText) return [];

  let text = "";
  if (Array.isArray(mitigationText)) {
    text = mitigationText.join("\n\n");
  } else if (typeof mitigationText === "string") {
    text = mitigationText;
  } else {
    text = JSON.stringify(mitigationText);
  }

  // Normalize stars and line breaks
  text = text.replace(/\*\*/g, ""); // Remove all ** symbols

  // Split each block by "Mitigation X:"
  const mitigationBlocks = text.split(/(?=Mitigation \d+:)/);

  return mitigationBlocks.map((block) => {
    const [titleLine, ...rest] = block.split(/(?:Step 1:|1\.)/i);

    const title = titleLine.trim();
    const stepsText = rest.join(" ").trim();

    const steps = stepsText
      .split(/(?:Step \d+:|\d\.)/g) // handle "Step 2:" or "2."
      .map((step) => step.trim())
      .filter((step) => step !== "");

    return { title, steps };
  });
};

const PrioritizedSummary = ({ prioritized }) => {
  if (!prioritized || prioritized.length === 0) {
    return <p className="no-data-text">No prioritized anomalies.</p>;
  }

  return (
    <div className="prioritized-summary">
      <h2 className="summary-title">📊 Prioritized Anomalies</h2>
      {prioritized.map((item, idx) => (
        <div key={idx} className="prioritized-card">
          <div className="priority-badge">{item.priority_rank}</div>
          <div className="card-content">
            <p><strong>Metric:</strong> {item.metric}</p>
            <p><strong>Reason:</strong> {item.reason}</p>
            <p><strong>Justification:</strong> {item.justification}</p>

            <div className="mitigation-section">
              <strong className="mitigation-label">Mitigation Strategies</strong>
              {parseMitigation(item.mitigation).map((mitigation, mIndex) => (
                <div key={mIndex} className="mitigation-block">
                  <p className="mitigation-title">{mitigation.title}</p>
                  <ol className="mitigation-steps">
                    {mitigation.steps.map((step, sIndex) => (
                      <li key={sIndex}>{step}</li>
                    ))}
                  </ol>
                </div>
              ))}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

export default PrioritizedSummary;
