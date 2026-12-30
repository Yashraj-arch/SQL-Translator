import React from "react";
import {
  Play,
  SearchCheck,
  Sparkles,
  GraduationCap,
  History,
  ArrowLeftRight,
  MessageSquareCode,
  Database,
} from "lucide-react";

const SAMPLE_QUERIES = {
  basic: `SELECT id, email, created_at
FROM users
WHERE status = 'active'
ORDER BY created_at DESC
LIMIT 25;`,
  slow_antipattern: `SELECT *
FROM users u
WHERE LOWER(u.email) = 'alice@example.com'
  AND u.name LIKE '%alice'
ORDER BY u.created_at DESC;`,
  advanced_join: `SELECT u.id, u.email, COUNT(o.id) AS order_count, SUM(o.total) AS total_spent
FROM users u
JOIN orders o ON o.user_id = u.id
WHERE u.id IN (SELECT user_id FROM subscriptions WHERE status = 'active')
GROUP BY u.id, u.email
HAVING SUM(o.total) > 100;`,
  english_question: `Customers who spent over 100 across their orders, sorted by highest spend`,
};

export default function QueryInput({
  sql,
  setSql,
  dialect,
  setDialect,
  targetDialect,
  setTargetDialect,
  skillLevel,
  setSkillLevel,
  includeExplain,
  setIncludeExplain,
  dbUrl,
  setDbUrl,
  verifyEquivalence,
  setVerifyEquivalence,
  loadingMode,
  onRunLayer,
  history,
  onSelectHistory,
}) {
  const isBusy = Boolean(loadingMode);

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="row-between" style={{ gap: "0.5rem" }}>
          <span style={{ fontWeight: 700, fontSize: "0.9rem" }}>SQL Query Workbench</span>
          <span className="badge badge-info">SQL-Only Vertical</span>
        </div>

        <div className="row-between" style={{ gap: "0.4rem" }}>
          <select
            className="select"
            aria-label="Load sample SQL"
            value=""
            onChange={(e) => {
              if (e.target.value && SAMPLE_QUERIES[e.target.value]) {
                setSql(SAMPLE_QUERIES[e.target.value]);
              }
            }}
          >
            <option value="">Load Sample...</option>
            <option value="basic">Primary: Clean Indexed Select</option>
            <option value="slow_antipattern">Normal: Anti-Patterns (LIKE / Non-SARGable)</option>
            <option value="advanced_join">Advanced: Multi-Join + IN Subquery</option>
            <option value="english_question">Mode C: Plain-English DB Question</option>
          </select>
        </div>
      </div>

      <div className="panel-body">
        <div className="row-between" style={{ gap: "0.6rem" }}>
          <label className="stack-sm" style={{ flex: "1 1 130px" }}>
            <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>Source Dialect</span>
            <select
              className="select"
              value={dialect}
              onChange={(e) => setDialect(e.target.value)}
            >
              <option value="mysql">MySQL</option>
              <option value="postgres">PostgreSQL</option>
              <option value="sqlite">SQLite</option>
              <option value="tsql">SQL Server (T-SQL)</option>
              <option value="snowflake">Snowflake</option>
              <option value="bigquery">BigQuery</option>
            </select>
          </label>

          <label className="stack-sm" style={{ flex: "1 1 130px" }}>
            <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>
              Translate To (Level Up)
            </span>
            <select
              className="select"
              value={targetDialect}
              onChange={(e) => setTargetDialect(e.target.value)}
            >
              <option value="">Same Dialect</option>
              <option value="mysql">MySQL</option>
              <option value="postgres">PostgreSQL</option>
              <option value="sqlite">SQLite</option>
              <option value="tsql">SQL Server (T-SQL)</option>
              <option value="snowflake">Snowflake</option>
              <option value="bigquery">BigQuery</option>
            </select>
          </label>

          <label className="stack-sm" style={{ flex: "1 1 120px" }}>
            <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>Skill Level</span>
            <select
              className="select"
              value={skillLevel}
              onChange={(e) => setSkillLevel(e.target.value)}
            >
              <option value="beginner">Beginner</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
        </div>

        <textarea
          className="sql-textarea"
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          placeholder="Paste a SELECT / WITH SQL query to explain, diagnose against live EXPLAIN, optimize, or level up..."
          spellCheck={false}
        />

        <div className="card" style={{ padding: "0.7rem 0.85rem" }}>
          <div className="stack-sm">
            <label className="stack-sm">
              <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>
                Optional Live DB URL Override (for Diagnose / Optimize; defaults to server .env)
              </span>
              <input
                type="text"
                className="input"
                value={dbUrl}
                onChange={(e) => setDbUrl(e.target.value)}
                placeholder="mysql+pymysql://user:pass@localhost:3306/app_db"
              />
            </label>

            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontSize: "0.8rem",
                color: "#cbd5e1",
                cursor: "pointer",
              }}
            >
              <input
                type="checkbox"
                checked={verifyEquivalence}
                onChange={(e) => setVerifyEquivalence(e.target.checked)}
              />
              Verify result-set equivalence during Optimize (bounded read-only row diff)
            </label>

            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontSize: "0.8rem",
                color: skillLevel === "advanced" ? "#cbd5e1" : "#64748b",
                cursor: "pointer",
              }}
            >
              <input
                type="checkbox"
                disabled={skillLevel !== "advanced"}
                checked={skillLevel === "advanced" && includeExplain}
                onChange={(e) => setIncludeExplain(e.target.checked)}
              />
              Include live EXPLAIN context in Mode B: Coach (Advanced only)
            </label>
          </div>
        </div>

        <div className="pill-list">
          <button
            type="button"
            className="btn btn-primary"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("translate")}
          >
            <ArrowLeftRight size={14} />
            {loadingMode === "translate" ? "Translating..." : "Mode A: Translate"}
          </button>

          <button
            type="button"
            className="btn btn-purple"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("coach")}
          >
            <MessageSquareCode size={14} />
            {loadingMode === "coach" ? "Coaching..." : "Mode B: Coach"}
          </button>

          <button
            type="button"
            className="btn"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("assistant")}
          >
            <Database size={14} color="#22c55e" />
            {loadingMode === "assistant" ? "Querying..." : "Mode C: DB Assistant"}
          </button>

          <button
            type="button"
            className="btn"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("explain")}
          >
            <Play size={14} />
            {loadingMode === "explain" ? "Explaining..." : "1. Explain"}
          </button>

          <button
            type="button"
            className="btn"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("diagnose")}
          >
            <SearchCheck size={14} />
            {loadingMode === "diagnose" ? "Diagnosing..." : "2. Diagnose (Live EXPLAIN)"}
          </button>

          <button
            type="button"
            className="btn"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("optimize")}
          >
            <Sparkles size={14} color="#38bdf8" />
            {loadingMode === "optimize" ? "Optimizing..." : "3. Rewrite & Verify"}
          </button>

          <button
            type="button"
            className="btn btn-purple"
            disabled={isBusy || !sql.trim()}
            onClick={() => onRunLayer("levelup")}
          >
            <GraduationCap size={14} />
            {loadingMode === "levelup" ? "Mentoring..." : "4. Level Up"}
          </button>
        </div>

        {history.length > 0 && (
          <div className="card">
            <div className="row-between" style={{ marginBottom: "0.45rem" }}>
              <div className="row-between" style={{ gap: "0.4rem" }}>
                <History size={14} color="#94a3b8" />
                <span className="card-title" style={{ margin: 0 }}>
                  Session Query History
                </span>
              </div>
              <span style={{ fontSize: "0.75rem", color: "#64748b" }}>
                Click to restore
              </span>
            </div>
            <div className="stack-sm">
              {history.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="btn"
                  style={{
                    justifyContent: "space-between",
                    fontWeight: 500,
                    padding: "0.4rem 0.6rem",
                  }}
                  onClick={() => onSelectHistory(item)}
                >
                  <span
                    style={{
                      fontFamily: "var(--font-mono)",
                      fontSize: "0.75rem",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                      maxWidth: "70%",
                    }}
                  >
                    {item.sql.replace(/\s+/g, " ")}
                  </span>
                  <span className="badge">{item.mode}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
