import React from "react";
import { Pie } from "react-chartjs-2";
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(ArcElement, Tooltip, Legend);

const PieChart = ({ data }) => {
  const options = {
    plugins: {
      legend: {
        position: "bottom",
        labels: {
          color: "#ddd",
          font: { size: 14 },
        },
      },
      tooltip: {
        enabled: true,
        backgroundColor: "#1e40af",
        titleColor: "#fbbf24",
        bodyColor: "#f3f4f6",
      },
    },
  };

  return <Pie data={data} options={options} />;
};

export default PieChart;
