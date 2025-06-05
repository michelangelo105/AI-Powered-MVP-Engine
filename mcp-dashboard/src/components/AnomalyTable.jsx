import React, { useState, useMemo } from "react";
import "./AnomalyTable.css";

const SEVERITY_CLASSES = {
  critical: "badge-critical",
  warning: "badge-warning",
  info: "badge-info",
  default: "badge-default",
};

const getSeverityClass = (reason = "") => {
  const key = reason.toLowerCase();
  if (key.includes("critical")) return SEVERITY_CLASSES.critical;
  if (key.includes("warn")) return SEVERITY_CLASSES.warning;
  if (key.includes("info")) return SEVERITY_CLASSES.info;
  return SEVERITY_CLASSES.default;
};

const downloadCSV = (rows) => {
  const headers = ["Timestamp", "Metric", "Reason", "Mitigation"];
  const csv = [
    headers.join(","),
    ...rows.map((row) =>
      [
        new Date(row.timestamp).toLocaleString(),
        row.metric,
        row.reason,
        row.mitigation,
      ]
        .map((cell) => `"${cell?.replace(/"/g, '""')}"`)
        .join(",")
    ),
  ].join("\n");

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.setAttribute("download", "anomalies_page.csv");
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};

const AnomalyTable = ({ anomalies }) => {
  const ITEMS_PER_PAGE = 25;
  const [currentPage, setCurrentPage] = useState(1);
  const [sortConfig, setSortConfig] = useState({ key: "timestamp", direction: "desc" });
  const [filterMetric, setFilterMetric] = useState("All");
  const [filterSeverity, setFilterSeverity] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");

  const handleSort = (key) => {
    setSortConfig((prev) => ({
      key,
      direction: prev.key === key && prev.direction === "asc" ? "desc" : "asc",
    }));
  };

  const filteredAnomalies = useMemo(() => {
    return anomalies
      .filter((anom) => {
        if (filterMetric !== "All" && anom.metric !== filterMetric) return false;
        if (
          filterSeverity !== "All" &&
          !anom.reason?.toLowerCase().includes(filterSeverity.toLowerCase())
        )
          return false;
        if (searchQuery) {
          const q = searchQuery.toLowerCase();
          return (
            anom.metric?.toLowerCase().includes(q) ||
            anom.reason?.toLowerCase().includes(q) ||
            anom.mitigation?.toLowerCase().includes(q)
          );
        }
        return true;
      })
      .sort((a, b) => {
        const valA =
          sortConfig.key === "timestamp"
            ? new Date(a.timestamp)
            : a[sortConfig.key]?.toString().toLowerCase();
        const valB =
          sortConfig.key === "timestamp"
            ? new Date(b.timestamp)
            : b[sortConfig.key]?.toString().toLowerCase();

        if (valA < valB) return sortConfig.direction === "asc" ? -1 : 1;
        if (valA > valB) return sortConfig.direction === "asc" ? 1 : -1;
        return 0;
      });
  }, [anomalies, filterMetric, filterSeverity, searchQuery, sortConfig]);

  const paginated = filteredAnomalies.slice(
    (currentPage - 1) * ITEMS_PER_PAGE,
    currentPage * ITEMS_PER_PAGE
  );

  const metrics = [...new Set(anomalies.map((a) => a.metric))];
  const totalPages = Math.ceil(filteredAnomalies.length / ITEMS_PER_PAGE);

  return (
    <div className="anomaly-table-container">
      {/* Filters + Search */}
      <div className="filters-container">
        <div className="filter-group">
          <select value={filterMetric} onChange={(e) => setFilterMetric(e.target.value)}>
            <option>All</option>
            {metrics.map((metric) => (
              <option key={metric}>{metric}</option>
            ))}
          </select>

          <select value={filterSeverity} onChange={(e) => setFilterSeverity(e.target.value)}>
            <option>All</option>
            <option>Critical</option>
            <option>Warning</option>
            <option>Info</option>
          </select>

          <input
            type="text"
            placeholder="Search..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <button onClick={() => downloadCSV(paginated)} className="export-button">
          Export CSV
        </button>
      </div>

      {/* Table */}
      <div className="table-wrapper">
        <table className="anomaly-table">
          <thead>
            <tr>
              <th className="sortable" onClick={() => handleSort("timestamp")}>
                Timestamp {sortConfig.key === "timestamp" && (sortConfig.direction === "asc" ? "↑" : "↓")}
              </th>
              <th className="sortable" onClick={() => handleSort("metric")}>
                Metric {sortConfig.key === "metric" && (sortConfig.direction === "asc" ? "↑" : "↓")}
              </th>
              <th>Reason</th>
              <th>Mitigation</th>
            </tr>
          </thead>
          <tbody>
            {paginated.map((anom, idx) => (
              <tr key={idx}>
                <td>{new Date(anom.timestamp).toLocaleString()}</td>
                <td>{anom.metric}</td>
                <td>
                  <span className={`badge ${getSeverityClass(anom.reason)}`}>{anom.reason}</span>
                </td>
                <td>{anom.mitigation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="pagination-footer">
        <button
          disabled={currentPage === 1}
          onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
          className="page-button"
        >
          Previous
        </button>
        <span className="page-info">
          Page {currentPage} of {totalPages}
        </span>
        <button
          disabled={currentPage === totalPages}
          onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
          className="page-button"
        >
          Next
        </button>
      </div>
    </div>
  );
};

export default AnomalyTable;
