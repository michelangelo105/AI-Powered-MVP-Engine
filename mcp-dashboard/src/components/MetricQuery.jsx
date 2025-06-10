import React, { useState, useEffect } from "react";
import { Line } from "react-chartjs-2";
import "chart.js/auto";

const MetricQueryGraph = ({ metricsData }) => {
  const [availableMetrics, setAvailableMetrics] = useState([]);
  const [selectedMetric, setSelectedMetric] = useState("");
  const [duration, setDuration] = useState("1h");
  const [metricData, setMetricData] = useState([]);

  useEffect(() => {
    if (metricsData) {
      const metricNames = Object.keys(metricsData);
      setAvailableMetrics(metricNames);
      if (!selectedMetric && metricNames.length > 0) {
        setSelectedMetric(metricNames[0]);
      }
    }
  }, [metricsData]);

  const fetchMetricData = async () => {
    try {
      const res = await fetch(
        `http://localhost:8002/query_metric?query=${encodeURIComponent(selectedMetric)}&time_range=${duration}`
      );
      const json = await res.json();
      const values = json?.data?.result?.[0]?.values || [];
      setMetricData(values);
    } catch (error) {
      console.error("Error fetching metric:", error);
    }
  };

  return (
    <div style={{ padding: "1rem", background: "#1a1a1a", borderRadius: "8px", marginTop: "1rem" }}>
      <h3 style={{ color: "#60a5fa", marginBottom: "0.5rem" }}>Metric Query & Graph</h3>

      <div style={{ display: "flex", gap: "1rem", alignItems: "center", marginBottom: "1rem" }}>
        <select
          value={selectedMetric}
          onChange={(e) => setSelectedMetric(e.target.value)}
          style={{ padding: "0.5rem" }}
        >
          {availableMetrics.map((metric) => (
            <option key={metric} value={metric}>
              {metric}
            </option>
          ))}
        </select>

        <input
          type="text"
          value={duration}
          onChange={(e) => setDuration(e.target.value)}
          placeholder="e.g. 1h, 10m"
          style={{ padding: "0.5rem" }}
        />

        <button
          onClick={fetchMetricData}
          style={{
            padding: "0.5rem 1rem",
            backgroundColor: "#60a5fa",
            color: "#fff",
            border: "none",
            borderRadius: "4px",
          }}
        >
          Fetch & Plot
        </button>
      </div>

      {metricData.length > 0 && (
        <Line
          data={{
            labels: metricData.map(([ts]) => new Date(ts * 1000).toLocaleTimeString()),
            datasets: [
              {
                label: selectedMetric,
                data: metricData.map(([, val]) => parseFloat(val)),
                borderColor: "#60a5fa",
                backgroundColor: "rgba(96, 165, 250, 0.2)",
                fill: true,
              },
            ],
          }}
        />
      )}
    </div>
  );
};

export default MetricQueryGraph;