import React, { useState } from "react";
import { GraduationCap, Copy, Check, Layers, Gauge } from "lucide-react";

export default function CoachPanel({ data, onSwitchLevel }) {
  const [copied, setCopied] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>Mode B: Coach</strong> with a SQL query or plain-English question (e.g.{" "}
        <code>Explain INNER JOIN vs LEFT JOIN</code>). Switch between <strong>Beginner</strong>{" "}
        and <strong>Advanced</strong> anytime to re-ask at a different depth.
      </div>
    );
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(data.example_sql || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.55rem" }}>
          <div className="row-between" style={{ gap: "0.45rem" }}>
            <GraduationCap size={15} color="#a855f7" />
            <h3 className="card-title" style={{ margin: 0 }}>
              SQL Coach ({data.skill_level === "advanced" ? "Advanced" : "Beginner"})
            </h3>
            <span className="badge badge-info">
              Input: {data.input_kind === "sql" ? "SQL Query" : "Question"}
            </span>
          </div>

          <div className="pill-list">
            <button
              type="button"
              className={`btn ${data.skill_level === "beginner" ? "btn-primary" : ""}`}
              onClick={() => onSwitchLevel("beginner")}
            >
              Ask as Beginner
            </button>
            <button
              type="button"
              className={`btn ${data.skill_level === "advanced" ? "btn-purple" : ""}`}
              onClick={() => onSwitchLevel("advanced")}
            >
              Ask as Advanced
            </button>
          </div>
        </div>

        <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.6, color: "#f1f5f9" }}>
          {data.explanation}
        </p>
      </div>

      {data.key_takeaways?.length > 0 && (
        <div className="card">
          <h3 className="card-title">Key Takeaways</h3>
          <ul style={{ margin: 0, paddingLeft: "1.15rem", fontSize: "0.83rem", lineHeight: 1.6 }}>
            {data.key_takeaways.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {data.parsed && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <Layers size={14} color="#38bdf8" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Extracted SQL Structure (sqlglot)
              </h3>
            </div>
          </div>
          <div className="pill-list">
            <span className="badge">Tables: {data.parsed.tables?.join(", ") || "None"}</span>
            <span className="badge">Joins: {data.parsed.joins?.length || 0}</span>
            <span className="badge">CTEs: {data.parsed.ctes?.join(", ") || "None"}</span>
          </div>
        </div>
      )}

      {data.explain && (
        <div className="card">
          <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.45rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <Gauge size={14} color="#22c55e" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Advanced Live EXPLAIN Context
              </h3>
            </div>
            <span className="badge badge-info">
              Est. Rows: {data.explain.total_estimated_rows}
            </span>
          </div>
          <div className="pill-list">
            {data.explain.has_full_table_scan && (
              <span className="badge badge-danger">Full Table Scan Detected</span>
            )}
            {data.explain.has_filesort && (
              <span className="badge badge-warning">Filesort</span>
            )}
            {!data.explain.has_full_table_scan && (
              <span className="badge badge-success">Index-Backed Plan</span>
            )}
          </div>
        </div>
      )}

      {data.example_sql && (
        <div className="card">
          <div className="row-between" style={{ marginBottom: "0.5rem" }}>
            <h3 className="card-title" style={{ margin: 0 }}>
              Example SQL
            </h3>
            <button type="button" className="btn" onClick={handleCopy}>
              {copied ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <pre className="code-block">{data.example_sql}</pre>
        </div>
      )}
    </div>
  );
}
