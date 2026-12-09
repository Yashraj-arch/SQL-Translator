import React from "react";
import { Database, AlertTriangle, Wrench } from "lucide-react";
import ComplexityScore from "./ComplexityScore.jsx";
import ExplainPlanDiff from "./ExplainPlanDiff.jsx";

export default function DiagnosePanel({ data }) {
  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>2. Diagnose (Live EXPLAIN)</strong> to introspect real schema/indexes from
        your connected database and analyze live <code>EXPLAIN</code> bottlenecks.
      </div>
    );
  }

  const tables = data.schema_context?.tables || {};

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <h3 className="card-title">Live Execution Diagnosis</h3>
        <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.55 }}>{data.diagnosis_summary}</p>
      </div>

      <ComplexityScore complexity={data.complexity} />

      {data.bottlenecks?.length > 0 && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <AlertTriangle size={14} color="#ef4444" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Bottlenecks
              </h3>
            </div>
          </div>
          <ul style={{ margin: 0, paddingLeft: "1.15rem", fontSize: "0.83rem", lineHeight: 1.6 }}>
            {data.bottlenecks.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {data.index_recommendations?.length > 0 && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <Wrench size={14} color="#22c55e" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Recommended Indexes
              </h3>
            </div>
          </div>
          <div className="stack-sm">
            {data.index_recommendations.map((rec, idx) => (
              <pre key={idx} className="code-block">
                {rec}
              </pre>
            ))}
          </div>
        </div>
      )}

      <ExplainPlanDiff
        explainBefore={data.explain}
        explainAfter={null}
        rowReductionPct={null}
        verifiedValid={true}
        verificationAttempts={1}
        resultDiff={null}
      />

      {Object.keys(tables).length > 0 && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <Database size={14} color="#38bdf8" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Introspected Live Schema
              </h3>
            </div>
          </div>
          <div className="stack-sm">
            {Object.entries(tables).map(([tableName, info]) => (
              <div
                key={tableName}
                style={{
                  background: "var(--bg-code)",
                  border: "1px solid var(--border)",
                  borderRadius: "6px",
                  padding: "0.6rem 0.75rem",
                }}
              >
                <div className="row-between" style={{ marginBottom: "0.35rem" }}>
                  <strong style={{ fontSize: "0.84rem" }}>{tableName}</strong>
                  <span className="badge">
                    Indexes: {info.indexes?.length || 0} | PK:{" "}
                    {info.primary_key?.join(", ") || "None"}
                  </span>
                </div>
                <div className="pill-list">
                  {(info.columns || []).map((col) => (
                    <span key={col.name} className="badge">
                      {col.name}: {col.type}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
