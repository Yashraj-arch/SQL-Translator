"""API response schemas for all SQL Translator endpoints."""

from typing import Any
from pydantic import BaseModel, Field

from app.models.schemas import (
    ComplexityMetrics,
    ExplainSummary,
    ParsedSQLInfo,
    PatternMatch,
    ResultDiffSummary,
)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    app_name: str
    environment: str


class ClauseBreakdown(BaseModel):
    """Explanation for a single SQL clause."""

    clause: str
    sql_snippet: str
    explanation: str


class ExplainResponse(BaseModel):
    """Layer 1 response: pure AST + LLM explanation."""

    parsed: ParsedSQLInfo
    complexity: ComplexityMetrics
    patterns: list[PatternMatch] = Field(default_factory=list)
    summary: str
    clause_breakdown: list[ClauseBreakdown] = Field(default_factory=list)
    logical_execution_order: list[str] = Field(default_factory=list)


class DiagnoseResponse(BaseModel):
    """Layer 2 response: live schema + EXPLAIN diagnostics."""

    parsed: ParsedSQLInfo
    complexity: ComplexityMetrics
    patterns: list[PatternMatch] = Field(default_factory=list)
    schema_context: dict[str, Any] = Field(default_factory=dict)
    explain: ExplainSummary
    diagnosis_summary: str
    bottlenecks: list[str] = Field(default_factory=list)
    index_recommendations: list[str] = Field(default_factory=list)


class OptimizeResponse(BaseModel):
    """Layer 3 response: rewritten SQL with before/after EXPLAIN verification."""

    original_sql: str
    rewritten_sql: str
    parsed_original: ParsedSQLInfo
    parsed_rewritten: ParsedSQLInfo | None = None
    complexity_before: ComplexityMetrics
    complexity_after: ComplexityMetrics | None = None
    patterns_found: list[PatternMatch] = Field(default_factory=list)
    explain_before: ExplainSummary | None = None
    explain_after: ExplainSummary | None = None
    estimated_row_reduction_pct: float | None = None
    verified_valid: bool = False
    verification_attempts: int = 0
    result_diff: ResultDiffSummary = Field(default_factory=ResultDiffSummary)
    rationale: str = ""
    changes_made: list[str] = Field(default_factory=list)


class LevelUpResponse(BaseModel):
    """Layer 4 response: mentor rewrite + dialect translation."""

    original_sql: str
    upgraded_sql: str
    translated_sql: str | None = None
    target_dialect: str | None = None
    parsed: ParsedSQLInfo
    complexity_before: ComplexityMetrics
    complexity_after: ComplexityMetrics | None = None
    patterns: list[PatternMatch] = Field(default_factory=list)
    mentor_notes: str
    techniques_introduced: list[str] = Field(default_factory=list)
    recommended_indexes: list[str] = Field(default_factory=list)


class AuthVerifyResponse(BaseModel):
    """Bearer token validation response."""

    authenticated: bool = True
    token_prefix: str


class TranslateResponse(BaseModel):
    """Mode A response: hybrid dialect translation output."""

    original_sql: str
    translated_sql: str
    source_dialect: str
    target_dialect: str
    engine_used: str
    validated: bool
    changes_note: str


class CoachResponse(BaseModel):
    """Mode B response: skill-adaptive coaching output."""

    skill_level: str
    input_kind: str
    parsed: ParsedSQLInfo | None = None
    explain: ExplainSummary | None = None
    explanation: str
    key_takeaways: list[str] = Field(default_factory=list)
    example_sql: str | None = None


class AssistantResponse(BaseModel):
    """Mode C response: generated safe SQL, tabular rows, and plain-English answer."""

    question: str
    generated_sql: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False
    attempts: int = 1
    schema_tables: list[str] = Field(default_factory=list)
    plain_english_answer: str


class ErrorResponse(BaseModel):
    """Standard error payload."""

    detail: str
    error_type: str
