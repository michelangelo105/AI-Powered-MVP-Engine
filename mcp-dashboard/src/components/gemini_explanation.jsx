import React from "react";
import useMCPData from "./useMCPData";

const MyComponent = () => {
  const { geminiExplanation, loading, error } = useMCPData();

  if (loading) return <p>Loading...</p>;
  if (error) return <p>Error: {error}</p>;

  return (
    <div>
      <h2>Gemini Analysis Explanation</h2>
      <p>{geminiExplanation || "No explanation available."}</p>
    </div>
  );
};

export default MyComponent;
