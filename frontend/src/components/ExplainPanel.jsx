import React from "react";
import { AlertCircle, ListOrdered, Layers } from "lucide-react";
import ComplexityScore from "./ComplexityScore.jsx";

const SEVERITY_BADGE = {
  info: "badge-info",
  warning: "badge-warning",
  high: "badge-danger",
  critical: "badge-danger",
};

export default function ExplainPanel({ data }) {
  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>1. Explain</strong> to get a clause-by-clause breakdown, MySQL logical
        execution order, AST metadata, complexity score, and anti-pattern checks.
      </div>
    );
  }

  const { parsed, complexity, patterns, summary, clause_breakdown, logical_execution_order } = data;

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <h3 className="card-title">Executive Summary</h3>
        <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.55 }}>{summary}</p>
      </div>

      <ComplexityScore complexity={complexity} />

      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.45rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <Layers size={14} color="#38bdf8" />
            <h3 className="card-title" style={{ margin: 0 }}>
              AST Extraction
            </h3>
          </div>
          <span className={`badge ${parsed.is_read_only ? "badge-success" : "badge-warning"}`}>
            {parsed.statement_type} ({parsed.is_read_only ? "Read-Only" : "Mutating"})
          </span>
        </div>
        <div className="pill-list">
          <span className="badge">Tables: {parsed.tables.join(", ") || "None"}</span>
          <span className="badge">CTEs: {parsed.ctes.join(", ") || "None"}</span>
          <span className="badge">Joins: {parsed.joins.length}</span>
          {parsed.has_select_star && <span className="badge badge-warning">SELECT *</span>}
        </div>
      </div>

      {patterns?.length > 0 && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.5rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <AlertCircle size={14} color="#f59e0b" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Detected Anti-Patterns ({patterns.length})
              </h3>
            </div>
          </div>
          <div className="stack-sm">
            {patterns.map((p) => (
              <div
                key={p.pattern_id}
                style={{
                  background: "var(--bg-code)",
                  border: "1px solid var(--border)",
                  borderRadius: "6px",
                  padding: "0.6rem 0.75rem",
                }}
              >
                <div className="row-between" style={{ marginBottom: "0.25rem" }}>
                  <strong style={{ fontSize: "0.84rem" }}>{p.name}</strong>
                  <span className={`badge ${SEVERITY_BADGE[p.severity] || "badge-warning"}`}>
                    {p.severity}
                  </span>
                </div>
                <p style={{ margin: "0 0 0.3rem 0", fontSize: "0.8rem", color: "#cbd5e1" }}>
                  {p.description}
                </p>
                <p style={{ margin: 0, fontSize: "0.78rem", color: "#7dd3fc" }}>
                  Fix: {p.recommendation}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {clause_breakdown?.length > 0 && (
        <div className="card">
          <h3 className="card-title">Clause-by-Clause Breakdown</h3>
          <div className="stack-sm">
            {clause_breakdown.map((item, idx) => (
              <div
                key={idx}
                style={{
                  background: "var(--bg-code)",
                  border: "1px solid var(--border)",
                  borderRadius: "6px",
                  padding: "0.6rem 0.75rem",
                }}
              >
                <div className="row-between" style={{ marginBottom: "0.25rem" }}>
                  <span className="badge badge-info">{item.clause}</span>
                  <code style={{ fontFamily: "var(--font-mono)", fontSize: "0.76rem", color: "#94a3b8" }}>
                    {item.sql_snippet}
                  </code>
                </div>
                <p style={{ margin: 0, fontSize: "0.82rem", color: "#e2e8f0" }}>
                  {item.explanation}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {logical_execution_order?.length > 0 && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <ListOrdered size={14} color="#38bdf8" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Logical Evaluation Order
              </h3>
            </div>
          </div>
          <ol style={{ margin: 0, paddingLeft: "1.2rem", fontSize: "0.83rem", lineHeight: 1.65 }}>
            {logical_execution_order.map((step, idx) => (
              <li key={idx}>{step}</li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}
