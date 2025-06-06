import React, { useState, useEffect } from "react";
import useMCPData from "../hooks/useMCPdata";
import Charts from "../components/Charts";
import AnomalyTable from "../components/AnomalyTable";
import RepetitiveSummary from "../components/RepetitiveSummary";
// import PieChart from "../components/PieChart"; // Remove this import
import "./dashboard.css";
import PrioritizedSummary from "../components/Prioritized_Summary";

const Dashboard = () => {
  const { data, loading, error, geminiExplanation } = useMCPData(); // <-- get geminiExplanation here
  const [selectedHost, setSelectedHost] = useState(null);
  const [hosts, setHosts] = useState([]);
  const [activeTab, setActiveTab] = useState("metrics");

  useEffect(() => {
    if (!data.metrics) return;
    const hostSet = new Set();
    Object.values(data.metrics).forEach((metric) => {
      metric.values?.forEach((val) => {
        if (val.labels?.instance) hostSet.add(val.labels.instance);
      });
    });
    const hostArray = Array.from(hostSet);
    setHosts(hostArray);
    if (!selectedHost && hostArray.length > 0) {
      setSelectedHost(hostArray[0]);
    }
  }, [data.metrics, selectedHost]);

  const filteredMetrics = {};
  if (selectedHost) {
    Object.entries(data.metrics || {}).forEach(([metricName, metricData]) => {
      const filteredValues = metricData.values?.filter(
        (val) => val.labels?.instance === selectedHost
      );
      if (filteredValues?.length > 0) {
        filteredMetrics[metricName] = { ...metricData, values: filteredValues };
      }
    });
  }

  const filteredAnomalies = selectedHost
    ? data.anomalies.filter(
        (a) => a.target === selectedHost || a.host === selectedHost
      )
    : data.anomalies;

    const hostLabels = {
  "localhost:8000": "API 1",
  "localhost:8001": "API 2",
};

  

  return (
    <div className="dashboard-layout">
      {/* Left Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <h2 className="sidebar-title">AI-Powered dashboard</h2>
        </div>

        

        {/* Host selector */}
        <div className="host-filter">
          <label className="host-label" htmlFor="host-select">
            Select Host:
          </label>
          <select
  id="host-select"
  value={selectedHost || ""}
  onChange={(e) => setSelectedHost(e.target.value)}
  className="host-select"
>
  <option value="" disabled>Select a Host</option>
  {hosts.map((host) => (
    <option key={host} value={host}>
      {hostLabels[host] || host}
    </option>
  ))}
</select>

        </div>

        {/* Tabs */}
  <nav className="sidebar-tabs" aria-label="Dashboard tabs">
    {["metrics", "anomalies", "repetitive", "prioritized"].map((tab) => {
      const tabLabels = {
        metrics: "Metrics Dashboard",
        anomalies: "Detected Anomalies",
        repetitive: "Repetitive Patterns",
        prioritized: "Prioritized Alerts",
      };

      return (
        <button
          key={tab}
          className={`tab-button ${activeTab === tab ? "active" : ""}`}
          onClick={() => setActiveTab(tab)}
        >
          {tabLabels[tab]}
        </button>
      );
    })}
  </nav>


        {/* Replace Pie chart summary with Gemini explanation */}
        <div className="sidebar-gemini-explanation" style={{ padding: "1rem", color: "#ddd", fontSize: "0.9rem", lineHeight: 1.4, backgroundColor: "#121212", borderRadius: "6px", marginTop: "1rem", height: "160px", overflowY: "auto" }}>
          <h3 className="explanation-title" style={{ marginBottom: "0.5rem", color: "#60a5fa" }}>
            AI Analysis
          </h3>
          <p>{geminiExplanation || "Loading Gemini analysis..."}</p>
        </div>

        <footer className="sidebar-footer">© 2025 MCP Suite</footer>
      </aside>

      {/* Main content area */}
      <main className="main-content">
        {loading && <p className="loading-text">Loading...</p>}
        {error && <p className="error-text">Error: {error}</p>}

        {!loading && !error && (
          <>
            {activeTab === "metrics" && (
              <section className="metrics-grid">
                {Object.entries(filteredMetrics).length > 0 ? (
                  Object.entries(filteredMetrics).map(([metricName, metricData]) => (
                    <div key={metricName} className="chart-card">
                      <h3 className="chart-title">{metricData.name}</h3>
                      <Charts name={metricData.name} values={metricData.values} />
                    </div>
                  ))
                ) : (
                  <p className="no-data-text">No metrics found for selected host.</p>
                )}
              </section>
            )}

            {activeTab === "anomalies" && (
              <section>
                <AnomalyTable anomalies={filteredAnomalies} />
              </section>
            )}

            {activeTab === "repetitive" && (
              <section>
                <RepetitiveSummary anomalies={filteredAnomalies} />
              </section>
            )}

            {activeTab === "prioritized" && (
              <section>
                <PrioritizedSummary prioritized={data.prioritized} />
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
};

export default Dashboard;
