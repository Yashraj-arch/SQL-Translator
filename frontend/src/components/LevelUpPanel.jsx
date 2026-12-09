import React, { useState } from "react";
import { GraduationCap, Copy, Check, ArrowLeftRight } from "lucide-react";
import ComplexityScore from "./ComplexityScore.jsx";

export default function LevelUpPanel({ data }) {
  const [copiedUpgraded, setCopiedUpgraded] = useState(false);
  const [copiedTranslated, setCopiedTranslated] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>4. Level Up</strong> to elevate your query into senior-level SQL (CTEs,
        window functions, SARGable predicates) and optionally translate it to another dialect.
      </div>
    );
  }

  const copyText = async (text, setter) => {
    await navigator.clipboard.writeText(text || "");
    setter(true);
    setTimeout(() => setter(false), 1500);
  };

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.5rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <GraduationCap size={15} color="#a855f7" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Senior-Level Upgraded SQL
            </h3>
          </div>
          <button
            type="button"
            className="btn"
            onClick={() => copyText(data.upgraded_sql, setCopiedUpgraded)}
          >
            {copiedUpgraded ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
            {copiedUpgraded ? "Copied" : "Copy"}
          </button>
        </div>

        <pre className="code-block">{data.upgraded_sql}</pre>

        {data.techniques_introduced?.length > 0 && (
          <div className="pill-list" style={{ marginTop: "0.6rem" }}>
            {data.techniques_introduced.map((tech, idx) => (
              <span key={idx} className="badge badge-info">
                {tech}
              </span>
            ))}
          </div>
        )}
      </div>

      {data.translated_sql && (
        <div className="card">
          <div className="row-between" style={{ marginBottom: "0.5rem" }}>
            <div className="row-between" style={{ gap: "0.4rem" }}>
              <ArrowLeftRight size={15} color="#38bdf8" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Dialect Translation ({data.target_dialect})
              </h3>
            </div>
            <button
              type="button"
              className="btn"
              onClick={() => copyText(data.translated_sql, setCopiedTranslated)}
            >
              {copiedTranslated ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
              {copiedTranslated ? "Copied" : "Copy"}
            </button>
          </div>
          <pre className="code-block">{data.translated_sql}</pre>
        </div>
      )}

      <div className="card">
        <h3 className="card-title">Mentor Notes</h3>
        <p style={{ margin: 0, fontSize: "0.86rem", lineHeight: 1.6, color: "#e2e8f0" }}>
          {data.mentor_notes}
        </p>
      </div>

      <ComplexityScore
        complexity={data.complexity_before}
        afterComplexity={data.complexity_after}
      />

      {data.recommended_indexes?.length > 0 && (
        <div className="card">
          <h3 className="card-title">Suggested Indexes</h3>
          <div className="stack-sm">
            {data.recommended_indexes.map((idxSql, idx) => (
              <pre key={idx} className="code-block">
                {idxSql}
              </pre>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
