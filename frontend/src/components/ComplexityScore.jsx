import React from "react";
import { Activity, ArrowRight } from "lucide-react";

const RATING_BADGE = {
  Low: "badge-success",
  Moderate: "badge-info",
  High: "badge-warning",
  Critical: "badge-danger",
};

export default function ComplexityScore({ complexity, afterComplexity = null }) {
  if (!complexity) return null;

  const pct = Math.min(100, Math.round((complexity.score / 10) * 100));
  const afterPct = afterComplexity
    ? Math.min(100, Math.round((afterComplexity.score / 10) * 100))
    : null;
  const delta = afterComplexity
    ? Number((afterComplexity.score - complexity.score).toFixed(2))
    : null;

  return (
    <div className="card">
      <div className="row-between" style={{ marginBottom: "0.55rem" }}>
        <div className="row-between" style={{ gap: "0.45rem" }}>
          <Activity size={15} color="#38bdf8" />
          <span style={{ fontWeight: 700, fontSize: "0.86rem" }}>AST Complexity Score</span>
        </div>
        <div className="pill-list">
          <span className={`badge ${RATING_BADGE[complexity.rating] || "badge-info"}`}>
            {complexity.score} / 10 ({complexity.rating})
          </span>
          {afterComplexity && (
            <>
              <ArrowRight size={14} color="#94a3b8" style={{ alignSelf: "center" }} />
              <span className={`badge ${RATING_BADGE[afterComplexity.rating] || "badge-info"}`}>
                {afterComplexity.score} / 10 ({afterComplexity.rating})
              </span>
              {delta !== null && (
                <span className={`badge ${delta <= 0 ? "badge-success" : "badge-warning"}`}>
                  {delta > 0 ? `+${delta}` : delta}
                </span>
              )}
            </>
          )}
        </div>
      </div>

      <div
        style={{
          height: "7px",
          background: "#090d14",
          borderRadius: "999px",
          overflow: "hidden",
          marginBottom: "0.65rem",
          border: "1px solid #243044",
        }}
      >
        <div
          style={{
            width: `${afterPct !== null ? afterPct : pct}%`,
            height: "100%",
            background: "linear-gradient(90deg, #22c55e, #38bdf8, #f59e0b)",
            transition: "width 0.25s ease",
          }}
        />
      </div>

      <div className="pill-list">
        <span className="badge">Joins: {complexity.join_count}</span>
        <span className="badge">Subqueries: {complexity.subquery_count}</span>
        <span className="badge">CTEs: {complexity.cte_count}</span>
        <span className="badge">Nesting Depth: {complexity.nesting_depth}</span>
        <span className="badge">Predicates: {complexity.predicate_count}</span>
        <span className="badge">Aggregates: {complexity.aggregate_count}</span>
        <span className="badge">Windows: {complexity.window_function_count}</span>
      </div>
    </div>
  );
}
