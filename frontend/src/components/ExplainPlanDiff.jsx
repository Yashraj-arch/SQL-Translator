import React from "react";
import { CheckCircle2, AlertTriangle, Gauge } from "lucide-react";

function PlanTable({ title, summary }) {
  if (!summary) return null;
  const rows = summary.rows || [];

  return (
    <div className="card">
      <div className="row-between" style={{ marginBottom: "0.55rem" }}>
        <span style={{ fontWeight: 700, fontSize: "0.84rem" }}>{title}</span>
        <div className="pill-list">
          <span className="badge badge-info">Dialect: {summary.dialect}</span>
          <span className="badge">Est. Rows: {summary.total_estimated_rows}</span>
          {summary.has_full_table_scan && (
            <span className="badge badge-danger">Full Scan</span>
          )}
          {summary.has_filesort && <span className="badge badge-warning">Filesort</span>}
          {summary.has_temporary_table && (
            <span className="badge badge-warning">Temp Table</span>
          )}
        </div>
      </div>

      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Table</th>
              <th>Type</th>
              <th>Key</th>
              <th>Est. Rows</th>
              <th>Extra / Detail</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ color: "#64748b" }}>
                  No plan rows returned.
                </td>
              </tr>
            ) : (
              rows.map((row, idx) => (
                <tr key={idx}>
                  <td>{row.table || "—"}</td>
                  <td>
                    <span
                      className={`badge ${
                        row.access_type === "ALL" || row.access_type === "SCAN"
                          ? "badge-danger"
                          : "badge-success"
                      }`}
                    >
                      {row.access_type || "—"}
                    </span>
                  </td>
                  <td>{row.key || "NULL"}</td>
                  <td>{row.rows ?? "—"}</td>
                  <td style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem" }}>
                    {row.extra || "—"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function ExplainPlanDiff({
  explainBefore,
  explainAfter,
  rowReductionPct,
  verifiedValid,
  verificationAttempts,
  resultDiff,
}) {
  return (
    <div className="stack-sm">
      <div className="card">
        <div className="row-between">
          <div className="row-between" style={{ gap: "0.45rem" }}>
            <Gauge size={15} color="#38bdf8" />
            <span style={{ fontWeight: 700, fontSize: "0.86rem" }}>
              Execution Plan &amp; Verification Proof
            </span>
          </div>
          <div className="pill-list">
            <span className={`badge ${verifiedValid ? "badge-success" : "badge-danger"}`}>
              {verifiedValid ? (
                <>
                  <CheckCircle2 size={12} /> Verified ({verificationAttempts} attempt
                  {verificationAttempts === 1 ? "" : "s"})
                </>
              ) : (
                <>
                  <AlertTriangle size={12} /> Unverified
                </>
              )}
            </span>

            {rowReductionPct !== null && rowReductionPct !== undefined && (
              <span className={`badge ${rowReductionPct >= 0 ? "badge-success" : "badge-warning"}`}>
                Row Reduction: {rowReductionPct}%
              </span>
            )}

            {resultDiff?.checked && (
              <span
                className={`badge ${
                  resultDiff.is_equivalent ? "badge-success" : "badge-danger"
                }`}
              >
                {resultDiff.is_equivalent ? "Result Set Equivalent" : "Result Mismatch"}
              </span>
            )}
          </div>
        </div>

        {resultDiff?.checked && resultDiff?.notes && (
          <p style={{ margin: "0.5rem 0 0 0", fontSize: "0.8rem", color: "#94a3b8" }}>
            {resultDiff.notes} (Original rows: {resultDiff.original_row_count ?? "—"}, Rewritten
            rows: {resultDiff.rewritten_row_count ?? "—"})
          </p>
        )}
      </div>

      <PlanTable title="Before (Original EXPLAIN)" summary={explainBefore} />
      {explainAfter && <PlanTable title="After (Rewritten EXPLAIN)" summary={explainAfter} />}
    </div>
  );
}
