import { useState, useEffect } from "react";
import axios from "axios";

const useMCPData = () => {
  const [data, setData] = useState({
    metrics: {},
    anomalies: [],
    prioritized: [],
  });
  const [geminiExplanation, setGeminiExplanation] = useState(null); // <-- new state

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [hosts, setHosts] = useState([]);
  const [selectedHost, setSelectedHost] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError(null);
      try {
        const [
          metricsRes,
          anomaliesRes,
          prioritizedRes,
          geminiRes,                    // <-- fetch gemini_analysis too
        ] = await Promise.all([
          axios.get("http://localhost:8002/metrics"),
          axios.get("http://localhost:8002/anomalies"),
          axios.get("http://localhost:8002/prioritized"),
          axios.get("http://localhost:8002/gemini_analysis"), // <-- new fetch
        ]);

        // normalize metrics timestamps as before
        const normalizedMetrics = {};
        Object.entries(metricsRes.data).forEach(([metricName, metricData]) => {
          normalizedMetrics[metricName] = {
            ...metricData,
            values: metricData.values?.map((val) => ({
              ...val,
              timestamp:
                typeof val.timestamp === "number"
                  ? new Date(val.timestamp * 1000)
                  : val.timestamp,
            })),
          };
        });

        // extract unique hosts (instance label) from metrics as before
        const hostSet = new Set();
        Object.values(normalizedMetrics).forEach((metric) => {
          metric.values?.forEach((val) => {
            if (val.labels?.instance) {
              hostSet.add(val.labels.instance);
            }
          });
        });
        const hostsArray = [...hostSet];

        // flatten anomalies and normalize timestamps as before
        const rawAnomalies = anomaliesRes.data?.error_logs || [];
        const flattenedAnomalies = rawAnomalies.flatMap(
          (item) => item.error_logs || []
        );

        const normalizedAnomalies = flattenedAnomalies
          .map((anom) => ({
            ...anom,
            timestamp:
              typeof anom.timestamp === "number"
                ? new Date(anom.timestamp * 1000)
                : new Date(anom.timestamp),
          }))
          .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());

        // normalize prioritized anomalies timestamps as before
        const normalizedPrioritized = (prioritizedRes.data || []).map((item) => ({
          ...item,
          timestamps: item.timestamps
            ? item.timestamps.map((ts) =>
                typeof ts === "number" ? new Date(ts * 1000).toLocaleString() : ts
              )
            : [],
        }));

        // extract explanation string only from gemini_analysis response
        const explanation =
          geminiRes.data && geminiRes.data.explanation
            ? geminiRes.data.explanation
            : null;

        setData({
          metrics: normalizedMetrics,
          anomalies: normalizedAnomalies,
          prioritized: normalizedPrioritized,
        });

        setGeminiExplanation(explanation); // <-- set explanation string

        setHosts(hostsArray);
        setSelectedHost(hostsArray[0] || null);
      } catch (err) {
        setError("Failed to fetch data from MCP API");
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const getFilteredMetricsByHost = () => {
    if (!selectedHost) return {};

    const filtered = {};
    Object.entries(data.metrics).forEach(([name, metric]) => {
      const filteredValues = metric.values?.filter(
        (val) => val.labels?.instance === selectedHost
      );
      if (filteredValues.length > 0) {
        filtered[name] = { ...metric, values: filteredValues };
      }
    });
    return filtered;
  };

  return {
    data,
    loading,
    error,
    hosts,
    selectedHost,
    setSelectedHost,
    getFilteredMetricsByHost,
    geminiExplanation,  // <-- return this from the hook
  };
};

export default useMCPData;
