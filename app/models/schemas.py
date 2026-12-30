"""Input request schemas and shared domain models."""

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


SupportedDialect = Literal["mysql", "postgres", "sqlite", "tsql", "snowflake", "bigquery"]


def _reject_null_bytes(value: str | None) -> str | None:
    if value is not None and "\x00" in value:
        raise ValueError("Null bytes are not permitted in input.")
    return value


class QueryRequest(BaseModel):
    """Base SQL query request payload."""

    sql: str = Field(..., min_length=1, max_length=20000, description="SQL query to analyze.")
    dialect: SupportedDialect = Field(default="mysql", description="Source SQL dialect.")

    @field_validator("sql")
    @classmethod
    def _validate_sql(cls, value: str) -> str:
        _reject_null_bytes(value)
        stripped = value.strip()
        if not stripped:
            raise ValueError("SQL query cannot be whitespace only.")
        return value


class DiagnoseRequest(QueryRequest):
    """Request payload for live EXPLAIN and schema diagnostics."""

    db_url: str | None = Field(
        default=None,
        max_length=512,
        description="Optional SQLAlchemy database URL overriding server default.",
    )

    @field_validator("db_url")
    @classmethod
    def _validate_db_url(cls, value: str | None) -> str | None:
        return _reject_null_bytes(value)


class OptimizeRequest(DiagnoseRequest):
    """Request payload for query rewrite and verification."""

    verify_equivalence: bool = Field(
        default=False,
        description="Run result-set diff verification on a read-only query.",
    )
    max_retries: int = Field(
        default=2,
        ge=0,
        le=3,
        description="Maximum rewrite retry attempts if verification fails.",
    )


class LevelUpRequest(QueryRequest):
    """Request payload for senior-level SQL mentorship and translation."""

    target_dialect: SupportedDialect | None = Field(
        default=None,
        description="Optional target dialect for cross-dialect translation.",
    )
    skill_level: Literal["primary", "normal", "advanced"] = Field(
        default="normal",
        description="User comfort level to tailor explanations and upgrades.",
    )


class TokenVerifyRequest(BaseModel):
    """Optional token validation request."""

    token: str = Field(..., min_length=1, max_length=256)


class TranslateRequest(BaseModel):
    """Mode A request payload for hybrid SQL dialect translation."""

    sql: str = Field(..., min_length=1, max_length=20000, description="Source SQL statement.")
    source_dialect: SupportedDialect = Field(default="mysql")
    target_dialect: SupportedDialect = Field(default="postgres")
    allow_llm_fallback: bool = Field(default=True)

    @field_validator("sql")
    @classmethod
    def _validate_translate_sql(cls, value: str) -> str:
        _reject_null_bytes(value)
        if not value.strip():
            raise ValueError("SQL query cannot be whitespace only.")
        return value


class CoachRequest(BaseModel):
    """Mode B request payload for skill-adaptive SQL coaching."""

    prompt_or_sql: str = Field(
        ...,
        min_length=1,
        max_length=20000,
        description="SQL query or plain-English SQL question.",
    )
    skill_level: Literal["beginner", "advanced"] = Field(default="beginner")
    dialect: SupportedDialect = Field(default="mysql")
    include_ast: bool = Field(default=True)
    include_explain: bool = Field(default=False)
    db_url: str | None = Field(default=None, max_length=512)

    @field_validator("prompt_or_sql")
    @classmethod
    def _validate_coach_input(cls, value: str) -> str:
        _reject_null_bytes(value)
        if not value.strip():
            raise ValueError("Coach input cannot be whitespace only.")
        return value

    @field_validator("db_url")
    @classmethod
    def _validate_coach_db_url(cls, value: str | None) -> str | None:
        return _reject_null_bytes(value)


class AssistantRequest(BaseModel):
    """Mode C request payload for read-only Text-to-SQL database assistant."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Plain-English question to answer from the connected database.",
    )
    dialect: SupportedDialect = Field(default="mysql")
    db_url: str | None = Field(default=None, max_length=512)
    limit: int = Field(default=100, ge=1, le=500)
    max_retries: int = Field(default=3, ge=1, le=3)

    @field_validator("question")
    @classmethod
    def _validate_question(cls, value: str) -> str:
        _reject_null_bytes(value)
        if not value.strip():
            raise ValueError("Question cannot be whitespace only.")
        return value

    @field_validator("db_url")
    @classmethod
    def _validate_assistant_db_url(cls, value: str | None) -> str | None:
        return _reject_null_bytes(value)


class ParsedSQLInfo(BaseModel):
    """AST-extracted metadata from a SQL statement."""

    statement_type: str
    dialect: str
    is_read_only: bool
    tables: list[str] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)
    joins: list[str] = Field(default_factory=list)
    ctes: list[str] = Field(default_factory=list)
    has_select_star: bool = False
    subquery_count: int = 0
    normalized_sql: str = ""


class ComplexityMetrics(BaseModel):
    """Cyclomatic-style SQL complexity breakdown."""

    score: float = Field(..., ge=0.0, le=10.0)
    rating: Literal["Low", "Moderate", "High", "Critical"]
    join_count: int = 0
    subquery_count: int = 0
    cte_count: int = 0
    nesting_depth: int = 0
    predicate_count: int = 0
    aggregate_count: int = 0
    window_function_count: int = 0


class PatternMatch(BaseModel):
    """Detected SQL anti-pattern or optimization opportunity."""

    pattern_id: str
    name: str
    severity: Literal["info", "warning", "high", "critical"]
    description: str
    recommendation: str
    evidence: str = ""


class ExplainPlanRow(BaseModel):
    """Normalized row from database EXPLAIN output."""

    id: int | str | None = None
    select_type: str | None = None
    table: str | None = None
    access_type: str | None = None
    possible_keys: str | None = None
    key: str | None = None
    key_len: str | None = None
    ref: str | None = None
    rows: int | None = None
    filtered: float | None = None
    extra: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class ExplainSummary(BaseModel):
    """Aggregated summary of a query execution plan."""

    dialect: str
    total_estimated_rows: int = 0
    has_full_table_scan: bool = False
    has_filesort: bool = False
    has_temporary_table: bool = False
    rows: list[ExplainPlanRow] = Field(default_factory=list)
    raw_output: list[dict[str, Any]] = Field(default_factory=list)


class ResultDiffSummary(BaseModel):
    """Result-set equivalence check between original and rewritten SQL."""

    checked: bool = False
    is_equivalent: bool | None = None
    original_row_count: int | None = None
    rewritten_row_count: int | None = None
    notes: str = ""
