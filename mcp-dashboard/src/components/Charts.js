import React from "react";
import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend);

const Charts = ({ name, values }) => {
  const labels = values.map(v =>
    typeof v.timestamp === "string"
      ? new Date(v.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      : v.timestamp
  );

  const dataValues = values.map(v => parseFloat(v.value));

  const lineData = {
    labels,
    datasets: [
      {
        label: name,
        data: dataValues,
        fill: false,
        borderColor: "#3b82f6",
        backgroundColor: "#60a5fa",
        tension: 0.3,
        pointRadius: 0,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      x: {
        ticks: {
          color: "#94a3b8",
          maxRotation: 0,
          autoSkip: true,
        },
        grid: {
          color: "#334155",
        },
      },
      y: {
        ticks: {
          color: "#94a3b8",
          callback: (value) => value.toFixed(1), // Shorter Y values
        },
        grid: {
          color: "#334155",
        },
      },
    },
    plugins: {
      legend: {
        labels: {
          color: "#cbd5e1",
        },
      },
    },
  };

  return (
    <div style={{ height: "200px", width: "100%" }}>
      <Line data={lineData} options={options} />
    </div>
  );
};

export default Charts;
