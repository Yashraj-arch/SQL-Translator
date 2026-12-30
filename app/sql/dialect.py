"""SQL dialect normalization, transpilation, and parse_one() validation via sqlglot."""

from dataclasses import dataclass
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from app.core.exceptions import SQLParseError

DIALECT_ALIASES: dict[str, str] = {
    "mysql": "mysql",
    "postgres": "postgres",
    "postgresql": "postgres",
    "sqlite": "sqlite",
    "tsql": "tsql",
    "mssql": "tsql",
    "snowflake": "snowflake",
    "bigquery": "bigquery",
}


@dataclass
class DialectTranspileResult:
    """Outcome of rule-based sqlglot transpilation and target-dialect validation."""

    translated_sql: str
    source_dialect: str
    target_dialect: str
    validated: bool
    needs_llm_fallback: bool
    reason: str = ""


def normalize_dialect(dialect: str) -> str:
    """Normalize user-supplied dialect names to sqlglot dialect identifiers."""
    key = (dialect or "mysql").strip().lower()
    if key not in DIALECT_ALIASES:
        supported = ", ".join(sorted(set(DIALECT_ALIASES.values())))
        raise SQLParseError(f"Unsupported SQL dialect '{dialect}'. Supported: {supported}.")
    return DIALECT_ALIASES[key]


def validate_sql_syntax(sql: str, dialect: str) -> str:
    """Parse a single statement in the target dialect using sqlglot.parse_one."""
    dst = normalize_dialect(dialect)
    cleaned = (sql or "").strip()
    if not cleaned:
        raise SQLParseError("Translated SQL output is empty.")
    try:
        node = sqlglot.parse_one(cleaned, read=dst)
    except ParseError as exc:
        raise SQLParseError(f"Syntax validation failed in {dst}: {exc}") from exc
    return node.sql(dialect=dst, pretty=True)


def translate_sql(sql: str, source_dialect: str, target_dialect: str) -> str:
    """Transpile SQL from source_dialect to target_dialect using sqlglot."""
    src = normalize_dialect(source_dialect)
    dst = normalize_dialect(target_dialect)
    try:
        statements = sqlglot.transpile(sql, read=src, write=dst, pretty=True)
    except ParseError as exc:
        raise SQLParseError(f"Failed to translate SQL from {src} to {dst}: {exc}") from exc

    if not statements:
        raise SQLParseError("No SQL statements produced during dialect translation.")
    if len(statements) > 1:
        raise SQLParseError("Translate one SQL statement at a time.")
    return statements[0]


def transpile_and_validate(
    sql: str, source_dialect: str, target_dialect: str
) -> DialectTranspileResult:
    """Run rule-based sqlglot transpilation and re-parse with parse_one()."""
    src = normalize_dialect(source_dialect)
    dst = normalize_dialect(target_dialect)

    try:
        candidate = translate_sql(sql, source_dialect=src, target_dialect=dst)
        validated_sql = validate_sql_syntax(candidate, dialect=dst)
        ast = sqlglot.parse_one(validated_sql, read=dst)
        # Flag unknown/unmapped dialect functions passed through as Anonymous nodes
        anonymous_funcs = [node.name for node in ast.find_all(exp.Anonymous) if node.name]
        if src != dst and anonymous_funcs:
            return DialectTranspileResult(
                translated_sql=validated_sql,
                source_dialect=src,
                target_dialect=dst,
                validated=True,
                needs_llm_fallback=True,
                reason=f"Detected unmapped dialect function(s): {', '.join(anonymous_funcs)}",
            )
        return DialectTranspileResult(
            translated_sql=validated_sql,
            source_dialect=src,
            target_dialect=dst,
            validated=True,
            needs_llm_fallback=False,
            reason=f"Rule-based sqlglot transpilation from {src} to {dst} succeeded and passed parse_one() validation.",
        )
    except SQLParseError as exc:
        return DialectTranspileResult(
            translated_sql="",
            source_dialect=src,
            target_dialect=dst,
            validated=False,
            needs_llm_fallback=True,
            reason=exc.message,
        )
