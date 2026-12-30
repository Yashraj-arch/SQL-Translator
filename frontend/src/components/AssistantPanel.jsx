import React, { useState } from "react";
import { Database, ShieldCheck, Table as TableIcon, Copy, Check } from "lucide-react";

export default function AssistantPanel({ data }) {
  const [copied, setCopied] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Enter a plain-English question (e.g.{" "}
        <code>Customers who spent over 100 last month</code>) and run{" "}
        <strong>Mode C: DB Assistant</strong>. The agent inspects your read-only schema, enforces{" "}
        <code>SELECT</code>-only + automatic <code>LIMIT</code>, retries on SQL errors, and
        returns both the generated SQL and result table.
      </div>
    );
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(data.generated_sql || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const columns = data.columns || [];
  const rows = data.rows || [];

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.45rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <Database size={15} color="#22c55e" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Plain-English Answer
            </h3>
          </div>
          <div className="pill-list">
            <span className="badge badge-success">
              <ShieldCheck size={12} /> SELECT-Only + LIMIT Enforced
            </span>
            <span className="badge badge-info">
              Rows: {data.row_count}
              {data.truncated ? " (capped)" : ""}
            </span>
            <span className="badge">
              Attempts: {data.attempts}
            </span>
          </div>
        </div>
        <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.6, color: "#f1f5f9" }}>
          {data.plain_english_answer}
        </p>
      </div>

      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.45rem" }}>
          <h3 className="card-title" style={{ margin: 0 }}>
            Generated &amp; Executed SQL (Verified)
          </h3>
          <button type="button" className="btn" onClick={handleCopy}>
            {copied ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
            {copied ? "Copied" : "Copy SQL"}
          </button>
        </div>
        <pre className="code-block">{data.generated_sql}</pre>
        {data.schema_tables?.length > 0 && (
          <div className="pill-list" style={{ marginTop: "0.55rem" }}>
            <span className="badge">Schema Tables: {data.schema_tables.join(", ")}</span>
          </div>
        )}
      </div>

      <div className="card">
        <div className="row-between" style={{ gap: "0.4rem", marginBottom: "0.5rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <TableIcon size={14} color="#38bdf8" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Result Table
            </h3>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                {columns.length === 0 ? (
                  <th>Result</th>
                ) : (
                  columns.map((col) => <th key={col}>{col}</th>)
                )}
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={Math.max(1, columns.length)} style={{ color: "#64748b" }}>
                    Query returned 0 rows.
                  </td>
                </tr>
              ) : (
                rows.map((row, rIdx) => (
                  <tr key={rIdx}>
                    {columns.map((col) => (
                      <td key={col} style={{ fontFamily: "var(--font-mono)", fontSize: "0.78rem" }}>
                        {row[col] === null || row[col] === undefined ? "NULL" : String(row[col])}
                      </td>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
