"""AST-based SQL anti-pattern detector backed by known_patterns.json."""

from functools import lru_cache
import json
from pathlib import Path

from sqlglot import exp

from app.models.schemas import PatternMatch
from app.sql.parser import parse_sql_ast

PATTERNS_FILE = Path(__file__).with_name("known_patterns.json")


@lru_cache
def load_pattern_catalog() -> dict[str, dict[str, str]]:
    """Load the known SQL anti-pattern catalog indexed by pattern_id."""
    with PATTERNS_FILE.open("r", encoding="utf-8") as handle:
        entries = json.load(handle)
    return {entry["pattern_id"]: entry for entry in entries}


def _build_match(pattern_id: str, evidence: str) -> PatternMatch:
    meta = load_pattern_catalog()[pattern_id]
    return PatternMatch(
        pattern_id=meta["pattern_id"],
        name=meta["name"],
        severity=meta["severity"],  # type: ignore[arg-type]
        description=meta["description"],
        recommendation=meta["recommendation"],
        evidence=evidence,
    )


def detect_sql_patterns(sql: str, dialect: str = "mysql") -> list[PatternMatch]:
    """Inspect a SQL AST and return all detected anti-patterns."""
    ast, norm_dialect = parse_sql_ast(sql, dialect)
    matches: list[PatternMatch] = []

    # 1. SELECT * (ignore COUNT(*) calls)
    for star in ast.find_all(exp.Star):
        if not isinstance(star.parent, exp.Count):
            matches.append(
                _build_match("SELECT_STAR", star.parent.sql(dialect=norm_dialect) if star.parent else "*")
            )
            break

    # 2. Leading wildcard LIKE '%...'
    for like_node in ast.find_all((exp.Like, exp.ILike)):
        rhs = like_node.expression
        if isinstance(rhs, exp.Literal) and rhs.is_string:
            val = rhs.this
            if val.startswith("%") or val.startswith("_"):
                matches.append(
                    _build_match("LEADING_WILDCARD_LIKE", like_node.sql(dialect=norm_dialect))
                )
                break

    # 3. Non-SARGable function call on a column inside WHERE/ON comparisons
    for where_or_join in list(ast.find_all(exp.Where)) + list(ast.find_all(exp.Join)):
        found_non_sargable = False
        target_expr = where_or_join if isinstance(where_or_join, exp.Where) else where_or_join.args.get("on")
        if target_expr is None:
            continue
        for cmp_node in target_expr.find_all((exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE)):
            for side in (cmp_node.left, cmp_node.right):
                if isinstance(side, exp.Func) and any(side.find_all(exp.Column)):
                    matches.append(
                        _build_match("NON_SARGABLE_PREDICATE", cmp_node.sql(dialect=norm_dialect))
                    )
                    found_non_sargable = True
                    break
            if found_non_sargable:
                break
        if found_non_sargable:
            break

    # 4. IN (SELECT ...) subquery predicate
    for in_node in ast.find_all(exp.In):
        if in_node.args.get("query") is not None:
            matches.append(
                _build_match("SUBQUERY_IN_PREDICATE", in_node.sql(dialect=norm_dialect))
            )
            break

    # 5. Unconstrained CROSS JOIN or JOIN without ON/USING
    for join_node in ast.find_all(exp.Join):
        kind = (join_node.args.get("kind") or "").upper()
        has_on = join_node.args.get("on") is not None
        has_using = join_node.args.get("using") is not None
        if kind == "CROSS" or (not has_on and not has_using):
            matches.append(
                _build_match("CARTESIAN_CROSS_JOIN", join_node.sql(dialect=norm_dialect))
            )
            break

    # 6. ORDER BY without LIMIT on top-level Select
    if isinstance(ast, exp.Select) and ast.args.get("order") is not None and ast.args.get("limit") is None:
        matches.append(
            _build_match("ORDER_BY_WITHOUT_LIMIT", ast.args["order"].sql(dialect=norm_dialect))
        )

    # 7. Disjunctive OR in WHERE across multiple distinct columns
    for where_node in ast.find_all(exp.Where):
        or_nodes = list(where_node.find_all(exp.Or))
        if or_nodes:
            cols = {col.name.lower() for col in or_nodes[0].find_all(exp.Column) if col.name}
            if len(cols) >= 2:
                matches.append(
                    _build_match("OR_IN_FILTER", or_nodes[0].sql(dialect=norm_dialect))
                )
                break

    # 8. SELECT DISTINCT combined with JOIN
    if isinstance(ast, exp.Select) and ast.args.get("distinct") is not None and list(ast.find_all(exp.Join)):
        matches.append(
            _build_match("SELECT_DISTINCT_WITH_JOIN", "SELECT DISTINCT with JOIN")
        )

    return matches
