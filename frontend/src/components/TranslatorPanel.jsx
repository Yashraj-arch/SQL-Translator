import React, { useState } from "react";
import { ArrowLeftRight, CheckCircle2, Copy, Check } from "lucide-react";

export default function TranslatorPanel({ data }) {
  const [copied, setCopied] = useState(false);

  if (!data) {
    return (
      <div className="card" style={{ color: "#94a3b8", fontSize: "0.86rem" }}>
        Run <strong>Mode A: Translate</strong> to convert SQL across dialects via deterministic{" "}
        <code>sqlglot</code> transpilation with automatic LLM fallback and{" "}
        <code>parse_one()</code> syntax validation.
      </div>
    );
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(data.translated_sql || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="stack-sm" style={{ gap: "0.85rem" }}>
      <div className="card">
        <div className="row-between" style={{ marginBottom: "0.5rem" }}>
          <div className="row-between" style={{ gap: "0.4rem" }}>
            <ArrowLeftRight size={15} color="#38bdf8" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Translated SQL ({data.source_dialect} → {data.target_dialect})
            </h3>
          </div>
          <div className="pill-list">
            <span className="badge badge-info">
              Engine: {data.engine_used === "sqlglot" ? "sqlglot (Rule-Based)" : "LLM Fallback"}
            </span>
            <span className={`badge ${data.validated ? "badge-success" : "badge-danger"}`}>
              <CheckCircle2 size={12} /> {data.validated ? "parse_one Validated" : "Unvalidated"}
            </span>
            <button type="button" className="btn" onClick={handleCopy}>
              {copied ? <Check size={13} color="#22c55e" /> : <Copy size={13} />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>
        <pre className="code-block">{data.translated_sql}</pre>
      </div>

      <div className="card">
        <h3 className="card-title">What Changed</h3>
        <p style={{ margin: 0, fontSize: "0.85rem", lineHeight: 1.55, color: "#e2e8f0" }}>
          {data.changes_note}
        </p>
      </div>
    </div>
  );
}
