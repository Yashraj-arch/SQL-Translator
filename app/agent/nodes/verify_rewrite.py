"""Node: verify rewritten SQL via AST check, live EXPLAIN, and optional result diff."""

from langchain_core.runnables import RunnableConfig

from app.agent.state import SQLAgentState
from app.core.exceptions import SQLMentorError
from app.db.connection import create_db_engine
from app.db.explain_runner import run_explain_plan
from app.db.result_diff import compare_query_results
from app.models.schemas import ResultDiffSummary
from app.sql.complexity import compute_complexity_metrics
from app.sql.parser import analyze_sql, ensure_read_only


def verify_rewrite_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Validate syntax, safety, EXPLAIN execution plan, and optional result-set equivalence."""
    configurable = config.get("configurable", {})
    injected_engine = configurable.get("engine")
    settings = configurable.get("settings")

    attempts = state.get("verification_attempts", 0) + 1
    dialect = state.get("dialect", "mysql")
    rewritten_sql = state.get("rewritten_sql", "")

    # 1. Static AST & safety verification
    try:
        parsed_rewritten = analyze_sql(rewritten_sql, dialect=dialect)
        ensure_read_only(parsed_rewritten)
        complexity_after = compute_complexity_metrics(rewritten_sql, dialect=dialect)
    except SQLMentorError as exc:
        return {
            "verification_attempts": attempts,
            "verified_valid": False,
            "verification_feedback": f"Rewritten SQL failed validation: {exc.message}",
        }

    # 2. Live EXPLAIN & optional result-set equivalence
    owns_engine = injected_engine is None
    engine = injected_engine or create_db_engine(db_url=state.get("db_url"), settings=settings)
    try:
        try:
            explain_after = run_explain_plan(engine, rewritten_sql, dialect=dialect)
        except SQLMentorError as exc:
            return {
                "parsed_rewritten": parsed_rewritten,
                "complexity_after": complexity_after,
                "verification_attempts": attempts,
                "verified_valid": False,
                "verification_feedback": f"Rewritten SQL failed EXPLAIN: {exc.message}",
            }

        result_diff = ResultDiffSummary(checked=False)
        if state.get("verify_equivalence", False):
            max_rows = settings.max_verify_rows if settings else 500
            result_diff = compare_query_results(
                engine=engine,
                original_sql=state["sql"],
                rewritten_sql=rewritten_sql,
                dialect=dialect,
                max_rows=max_rows,
            )
            if result_diff.is_equivalent is False:
                return {
                    "parsed_rewritten": parsed_rewritten,
                    "complexity_after": complexity_after,
                    "explain_after": explain_after,
                    "result_diff": result_diff,
                    "verification_attempts": attempts,
                    "verified_valid": False,
                    "verification_feedback": (
                        f"Result-set mismatch: {result_diff.notes} "
                        "Rewrite must preserve exact query output."
                    ),
                }
    finally:
        if owns_engine:
            engine.dispose()

    # 3. Compute estimated row reduction percentage
    row_reduction_pct: float | None = None
    explain_before = state.get("explain_before")
    if explain_before and explain_before.total_estimated_rows > 0:
        before_rows = explain_before.total_estimated_rows
        after_rows = explain_after.total_estimated_rows
        row_reduction_pct = round(((before_rows - after_rows) / before_rows) * 100.0, 2)

    return {
        "parsed_rewritten": parsed_rewritten,
        "complexity_after": complexity_after,
        "explain_after": explain_after,
        "estimated_row_reduction_pct": row_reduction_pct,
        "result_diff": result_diff,
        "verification_attempts": attempts,
        "verified_valid": True,
        "verification_feedback": "",
    }
