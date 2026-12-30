"""AST-based SQL parser built on sqlglot."""

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from app.core.audit_logger import log_security_event
from app.core.exceptions import SQLParseError, UnsafeQueryError
from app.models.schemas import ParsedSQLInfo
from app.sql.dialect import normalize_dialect

READ_ONLY_ROOT_TYPES = (exp.Select, exp.Union, exp.Subquery)
MUTATING_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.TruncateTable,
    exp.Merge,
    exp.Command,
)


def parse_sql_ast(sql: str, dialect: str = "mysql") -> tuple[exp.Expression, str]:
    """Parse a single SQL statement into a sqlglot AST expression."""
    cleaned = (sql or "").strip()
    if not cleaned:
        raise SQLParseError("SQL query cannot be empty.")

    normalized_dialect = normalize_dialect(dialect)
    try:
        expressions = sqlglot.parse(cleaned, read=normalized_dialect)
    except ParseError as exc:
        raise SQLParseError(f"Invalid {normalized_dialect} SQL syntax: {exc}") from exc

    non_empty = [node for node in expressions if node is not None]
    if not non_empty:
        raise SQLParseError("SQL query produced no valid AST expressions.")
    if len(non_empty) > 1:
        raise SQLParseError(
            "Multiple SQL statements detected. Submit one SQL statement at a time."
        )

    return non_empty[0], normalized_dialect


def analyze_sql(sql: str, dialect: str = "mysql") -> ParsedSQLInfo:
    """Extract tables, columns, joins, CTEs, and safety metadata from SQL."""
    ast, normalized_dialect = parse_sql_ast(sql, dialect)

    cte_names: list[str] = []
    for cte in ast.find_all(exp.CTE):
        alias = cte.alias_or_name
        if alias and alias not in cte_names:
            cte_names.append(alias)
    cte_lower = {name.lower() for name in cte_names}

    tables: list[str] = []
    for table in ast.find_all(exp.Table):
        table_name = table.name
        if not table_name or table_name.lower() in cte_lower:
            continue
        full_name = f"{table.db}.{table_name}" if table.db else table_name
        if full_name not in tables:
            tables.append(full_name)

    columns: list[str] = []
    for col in ast.find_all(exp.Column):
        col_name = f"{col.table}.{col.name}" if col.table else col.name
        if col_name and col_name not in columns:
            columns.append(col_name)

    joins: list[str] = []
    for join in ast.find_all(exp.Join):
        kind = (join.args.get("kind") or join.side or "INNER").upper()
        target = join.this.sql(dialect=normalized_dialect) if join.this else ""
        joins.append(f"{kind} JOIN {target}".strip())

    has_select_star = any(isinstance(star.parent, exp.Select) or True for star in ast.find_all(exp.Star))
    subquery_count = sum(1 for _ in ast.find_all(exp.Subquery))

    has_mutating = any(isinstance(node, MUTATING_EXPRESSIONS) for node in ast.walk())
    is_read_only = isinstance(ast, READ_ONLY_ROOT_TYPES) and not has_mutating
    statement_type = ast.key.upper() if getattr(ast, "key", None) else type(ast).__name__.upper()

    return ParsedSQLInfo(
        statement_type=statement_type,
        dialect=normalized_dialect,
        is_read_only=is_read_only,
        tables=tables,
        columns=columns,
        joins=joins,
        ctes=cte_names,
        has_select_star=has_select_star,
        subquery_count=subquery_count,
        normalized_sql=ast.sql(dialect=normalized_dialect, pretty=True),
    )


def ensure_read_only(parsed: ParsedSQLInfo) -> None:
    """Guard live database execution so only read-only queries are executed."""
    if not parsed.is_read_only:
        log_security_event(
            event_type="UNSAFE_SQL_BLOCKED",
            detail=f"Blocked non-read-only SQL statement ({parsed.statement_type}).",
            severity="HIGH",
        )
        raise UnsafeQueryError(
            f"Only read-only SELECT/WITH queries are permitted for live database execution "
            f"(received {parsed.statement_type})."
        )


def enforce_select_and_limit(
    sql: str,
    dialect: str = "mysql",
    default_limit: int = 100,
) -> tuple[str, ParsedSQLInfo]:
    """Verify SQL is a single read-only SELECT/WITH query and inject/cap LIMIT."""
    parsed = analyze_sql(sql, dialect=dialect)
    ensure_read_only(parsed)

    ast, norm_dialect = parse_sql_ast(sql, dialect=dialect)
    capped_limit = max(1, int(default_limit))

    limit_node = ast.args.get("limit")
    needs_limit_set = limit_node is None
    if limit_node is not None and isinstance(limit_node, exp.Limit):
        expr = limit_node.expression
        if isinstance(expr, exp.Literal) and expr.is_int:
            if int(expr.this) > capped_limit or int(expr.this) <= 0:
                needs_limit_set = True
        else:
            needs_limit_set = True

    if needs_limit_set and hasattr(ast, "limit"):
        ast = ast.limit(capped_limit)

    safe_sql = ast.sql(dialect=norm_dialect, pretty=False)
    return safe_sql, parsed
