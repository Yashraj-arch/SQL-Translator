import React, { useState } from "react";
import { Copy, Check, Sparkles } from "lucide-react";
import ComplexityScore from "./ComplexityScore.jsx";
import ExplainPlanDiff from "./ExplainPlanDiff.jsx";

export default function OptimizePanel({ data }) {
  const [copied, setCopied] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>3. Rewrite &amp; Verify</strong> to generate an optimized SQL rewrite, compare
        before/after <code>EXPLAIN</code> metrics, and verify result-set safety.
      </div>
    );
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(data.rewritten_sql || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.5rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <Sparkles size={15} color="#38bdf8" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Optimized SQL Rewrite
            </h3>
          </div>
          <button type="button" className="btn" onClick={handleCopy}>
            {copied ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
            {copied ? "Copied" : "Copy SQL"}
          </button>
        </div>

        <pre className="code-block">{data.rewritten_sql}</pre>

        {data.rationale && (
          <p style={{ margin: "0.6rem 0 0 0", fontSize: "0.84rem", color: "#cbd5e1" }}>
            {data.rationale}
          </p>
        )}

        {data.changes_made?.length > 0 && (
          <ul
            style={{
              margin: "0.5rem 0 0 0",
              paddingLeft: "1.15rem",
              fontSize: "0.8rem",
              color: "#7dd3fc",
            }}
          >
            {data.changes_made.map((change, idx) => (
              <li key={idx}>{change}</li>
            ))}
          </ul>
        )}
      </div>

      <ComplexityScore
        complexity={data.complexity_before}
        afterComplexity={data.complexity_after}
      />

      <ExplainPlanDiff
        explainBefore={data.explain_before}
        explainAfter={data.explain_after}
        rowReductionPct={data.estimated_row_reduction_pct}
        verifiedValid={data.verified_valid}
        verificationAttempts={data.verification_attempts}
        resultDiff={data.result_diff}
      />
    </div>
  );
}
