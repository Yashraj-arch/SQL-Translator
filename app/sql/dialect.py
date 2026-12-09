"""SQL dialect normalization and cross-dialect transpilation via sqlglot."""

import sqlglot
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


def normalize_dialect(dialect: str) -> str:
    """Normalize user-supplied dialect names to sqlglot dialect identifiers."""
    key = (dialect or "mysql").strip().lower()
    if key not in DIALECT_ALIASES:
        supported = ", ".join(sorted(set(DIALECT_ALIASES.values())))
        raise SQLParseError(f"Unsupported SQL dialect '{dialect}'. Supported: {supported}.")
    return DIALECT_ALIASES[key]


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
    return ";\n".join(statements)
