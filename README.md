# SQL Translator (`sqltranslator`)

A vertical, SQL-focused AI mentor, live `EXPLAIN` analyzer, query optimizer, and cross-dialect translator designed to work alongside MySQL Workbench.

## Architecture Overview

SQL Translator is built around a **4-layer LangGraph workflow** ([app/agent/graph.py](app/agent/graph.py)) backed by `sqlglot` AST inspection, `SQLAlchemy` live schema + `EXPLAIN` execution, and a swappable `Groq` (`ChatGroq`) LLM provider:

1. **Explain (`/explain`)**: Parses SQL into an AST, computes a 0–10 complexity score, flags known anti-patterns, and generates a clause-by-clause explanation plus logical execution order.
2. **Diagnose (`/diagnose`)**: Connects to the target database via `SQLAlchemy`, introspects real columns/indexes/foreign keys, runs live `EXPLAIN`, and highlights bottlenecks and index recommendations.
3. **Rewrite & Verify (`/optimize`)**: Rewrites the SQL query using live schema + `EXPLAIN` context, then re-runs AST validation, live `EXPLAIN`, and optional bounded result-set equivalence checking (`verify_equivalence`) in a retry loop until verified.
4. **Level Up (`/levelup`)**: Mentors developers from primary/normal SQL to senior-level patterns (CTEs, window functions, SARGable predicates) and optionally translates dialects (`mysql`, `postgres`, `sqlite`, `tsql`, `snowflake`, `bigquery`).

## Tech Stack

- **API & Auth**: FastAPI + `HTTPBearer` token authentication
- **Agent Orchestration**: LangGraph (`StateGraph`)
- **LLM**: Groq via `langchain-groq` (`ChatGroq`), behind an abstract `LLMProvider`
- **SQL & Database**: `sqlglot`, `SQLAlchemy`, `PyMySQL`
- **RAG & Async**: `ChromaDB`, `Redis` + `Celery`
- **Frontend**: React + Vite split-pane workbench UI (`frontend/`)

## Local Quickstart

### 1. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Add your GROQ_API_KEY and TARGET_DB_URL in .env
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. The Vite dev server proxies API calls directly to `http://127.0.0.1:8000`.

### 3. Docker Compose (Full Stack)

```powershell
copy .env.example .env
docker compose up --build
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
