import React, { useState } from "react";
import { DatabaseZap, KeyRound, CheckCircle2, XCircle } from "lucide-react";
import {
  verifyAuthToken,
  runTranslate,
  runCoach,
  runAssistant,
  runExplain,
  runDiagnose,
  runOptimize,
  runLevelUp,
} from "../api/client.js";
import QueryInput from "../components/QueryInput.jsx";
import TranslatorPanel from "../components/TranslatorPanel.jsx";
import CoachPanel from "../components/CoachPanel.jsx";
import AssistantPanel from "../components/AssistantPanel.jsx";
import ExplainPanel from "../components/ExplainPanel.jsx";
import DiagnosePanel from "../components/DiagnosePanel.jsx";
import OptimizePanel from "../components/OptimizePanel.jsx";
import LevelUpPanel from "../components/LevelUpPanel.jsx";

const DEFAULT_SQL = `SELECT *
FROM users u
WHERE LOWER(u.email) = 'alice@example.com'
ORDER BY u.created_at DESC;`;

export default function Workspace() {
  const [token, setToken] = useState("");
  const [authStatus, setAuthStatus] = useState(null);

  const [sql, setSql] = useState(DEFAULT_SQL);
  const [dialect, setDialect] = useState("mysql");
  const [targetDialect, setTargetDialect] = useState("postgres");
  const [skillLevel, setSkillLevel] = useState("beginner");
  const [includeExplain, setIncludeExplain] = useState(false);
  const [dbUrl, setDbUrl] = useState("");
  const [verifyEquivalence, setVerifyEquivalence] = useState(false);

  const [activeTab, setActiveTab] = useState("translate");
  const [loadingMode, setLoadingMode] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const [results, setResults] = useState({
    translate: null,
    coach: null,
    assistant: null,
    explain: null,
    diagnose: null,
    optimize: null,
    levelup: null,
  });

  const [history, setHistory] = useState([]);

  const handleVerifyAuth = async () => {
    setErrorMsg("");
    try {
      await verifyAuthToken(token);
      setAuthStatus("valid");
    } catch (err) {
      setAuthStatus("invalid");
      setErrorMsg(err.message);
    }
  };

  const handleRunLayer = async (mode, overrideLevel = null) => {
    setErrorMsg("");
    setLoadingMode(mode);
    setActiveTab(mode);
    const activeSkill = overrideLevel || skillLevel;

    try {
      let data = null;
      if (mode === "translate") {
        data = await runTranslate(token, {
          sql,
          source_dialect: dialect,
          target_dialect: targetDialect || dialect,
          allow_llm_fallback: true,
        });
      } else if (mode === "coach") {
        data = await runCoach(token, {
          prompt_or_sql: sql,
          skill_level: activeSkill === "advanced" ? "advanced" : "beginner",
          dialect,
          include_ast: true,
          include_explain: activeSkill === "advanced" && includeExplain,
          db_url: dbUrl.trim() || null,
        });
      } else if (mode === "assistant") {
        data = await runAssistant(token, {
          question: sql,
          dialect,
          db_url: dbUrl.trim() || null,
        });
      } else if (mode === "explain") {
        data = await runExplain(token, { sql, dialect });
      } else if (mode === "diagnose") {
        data = await runDiagnose(token, {
          sql,
          dialect,
          db_url: dbUrl.trim() || null,
        });
      } else if (mode === "optimize") {
        data = await runOptimize(token, {
          sql,
          dialect,
          db_url: dbUrl.trim() || null,
          verify_equivalence: verifyEquivalence,
        });
      } else if (mode === "levelup") {
        data = await runLevelUp(token, {
          sql,
          dialect,
          target_dialect: targetDialect || null,
          skill_level: activeSkill === "advanced" ? "advanced" : "primary",
        });
      }

      setResults((prev) => ({ ...prev, [mode]: data }));
      setHistory((prev) => [
        { id: `${Date.now()}-${mode}`, mode, sql, dialect },
        ...prev.slice(0, 7),
      ]);
    } catch (err) {
      setErrorMsg(err.message || "Unexpected request error.");
    } finally {
      setLoadingMode(null);
    }
  };

  const handleSelectHistory = (item) => {
    setSql(item.sql);
    setDialect(item.dialect);
    setActiveTab(item.mode);
  };

  return (
    <div className="workbench-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-icon">
            <DatabaseZap size={18} />
          </span>
          <div>
            <div className="brand-title">SQL Translator</div>
            <div className="brand-sub">
              Workbench-Adjacent AI Mentor · Explain · EXPLAIN Diagnose · Rewrite &amp; Verify ·
              Level Up
            </div>
          </div>
        </div>

        <div className="auth-bar">
          <KeyRound size={14} color="#94a3b8" />
          <input
            type="password"
            className="input"
            aria-label="API Bearer Token"
            value={token}
            onChange={(e) => {
              setToken(e.target.value);
              setAuthStatus(null);
            }}
            placeholder="Bearer token"
            style={{ width: "210px" }}
          />
          <button type="button" className="btn" onClick={handleVerifyAuth}>
            Verify Token
          </button>
          {authStatus === "valid" && (
            <span className="badge badge-success">
              <CheckCircle2 size={12} /> Authenticated
            </span>
          )}
          {authStatus === "invalid" && (
            <span className="badge badge-danger">
              <XCircle size={12} /> Invalid
            </span>
          )}
        </div>
      </header>

      <main className="split-grid">
        <QueryInput
          sql={sql}
          setSql={setSql}
          dialect={dialect}
          setDialect={setDialect}
          targetDialect={targetDialect}
          setTargetDialect={setTargetDialect}
          skillLevel={skillLevel}
          setSkillLevel={setSkillLevel}
          includeExplain={includeExplain}
          setIncludeExplain={setIncludeExplain}
          dbUrl={dbUrl}
          setDbUrl={setDbUrl}
          verifyEquivalence={verifyEquivalence}
          setVerifyEquivalence={setVerifyEquivalence}
          loadingMode={loadingMode}
          onRunLayer={handleRunLayer}
          history={history}
          onSelectHistory={handleSelectHistory}
        />

        <section className="panel">
          <div className="panel-header">
            <div className="tabs" role="tablist">
              {[
                { id: "translate", label: "Mode A: Translate" },
                { id: "coach", label: "Mode B: Coach" },
                { id: "assistant", label: "Mode C: DB Assistant" },
                { id: "explain", label: "1. Explain" },
                { id: "diagnose", label: "2. Diagnose" },
                { id: "optimize", label: "3. Optimize" },
                { id: "levelup", label: "4. Level Up" },
              ].map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={`tab-btn ${activeTab === tab.id ? "active" : ""}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="panel-body">
            {errorMsg && <div className="error-banner">{errorMsg}</div>}

            {activeTab === "translate" && <TranslatorPanel data={results.translate} />}
            {activeTab === "coach" && (
              <CoachPanel
                data={results.coach}
                onSwitchLevel={(lvl) => {
                  setSkillLevel(lvl);
                  handleRunLayer("coach", lvl);
                }}
              />
            )}
            {activeTab === "assistant" && <AssistantPanel data={results.assistant} />}
            {activeTab === "explain" && <ExplainPanel data={results.explain} />}
            {activeTab === "diagnose" && <DiagnosePanel data={results.diagnose} />}
            {activeTab === "optimize" && <OptimizePanel data={results.optimize} />}
            {activeTab === "levelup" && <LevelUpPanel data={results.levelup} />}
          </div>
        </section>
      </main>
    </div>
  );
}
