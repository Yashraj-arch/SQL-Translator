"""Shared state definition for the SQL Translator LangGraph workflow."""

from typing import Any, Literal, TypedDict

from app.models.schemas import (
    ComplexityMetrics,
    ExplainSummary,
    ParsedSQLInfo,
    PatternMatch,
    ResultDiffSummary,
)

AgentMode = Literal["explain", "diagnose", "optimize", "levelup"]


class SQLAgentState(TypedDict, total=False):
    """Mutable state passed across LangGraph nodes."""

    mode: AgentMode
    sql: str
    dialect: str
    target_dialect: str | None
    skill_level: Literal["primary", "normal", "advanced"]
    db_url: str | None
    verify_equivalence: bool
    max_retries: int

    # AST & static analysis
    parsed: ParsedSQLInfo
    complexity: ComplexityMetrics
    patterns: list[PatternMatch]

    # Live DB diagnostics
    schema_context: dict[str, Any]
    explain_before: ExplainSummary

    # Explain / Diagnose outputs
    summary: str
    clause_breakdown: list[dict[str, str]]
    logical_execution_order: list[str]
    bottlenecks: list[str]
    index_recommendations: list[str]

    # Optimize loop state
    rewritten_sql: str
    parsed_rewritten: ParsedSQLInfo | None
    complexity_after: ComplexityMetrics | None
    explain_after: ExplainSummary | None
    estimated_row_reduction_pct: float | None
    verified_valid: bool
    verification_attempts: int
    verification_feedback: str
    result_diff: ResultDiffSummary
    rationale: str
    changes_made: list[str]

    # Level-up mentorship outputs
    upgraded_sql: str
    translated_sql: str | None
    mentor_notes: str
    techniques_introduced: list[str]
    recommended_indexes: list[str]
