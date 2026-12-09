"""AST-based SQL complexity scoring."""

from sqlglot import exp

from app.models.schemas import ComplexityMetrics
from app.sql.parser import parse_sql_ast


def _max_subquery_depth(node: exp.Expression, current_depth: int = 0) -> int:
    """Compute maximum nesting depth of subqueries and CTEs in the AST."""
    next_depth = current_depth + 1 if isinstance(node, (exp.Subquery, exp.CTE)) else current_depth
    max_depth = next_depth
    for child in node.iter_expressions():
        child_depth = _max_subquery_depth(child, next_depth)
        if child_depth > max_depth:
            max_depth = child_depth
    return max_depth


def compute_complexity_metrics(sql: str, dialect: str = "mysql") -> ComplexityMetrics:
    """Calculate a deterministic 0-10 complexity score from the SQL AST."""
    ast, _ = parse_sql_ast(sql, dialect)

    join_count = sum(1 for _ in ast.find_all(exp.Join))
    subquery_count = sum(1 for _ in ast.find_all(exp.Subquery))
    cte_count = sum(1 for _ in ast.find_all(exp.CTE))
    nesting_depth = _max_subquery_depth(ast)
    predicate_count = sum(
        1
        for node in ast.walk()
        if isinstance(node, (exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Like, exp.ILike, exp.In, exp.Between))
    )
    aggregate_count = sum(1 for _ in ast.find_all(exp.AggFunc))
    window_count = sum(1 for _ in ast.find_all(exp.Window))

    raw_score = (
        1.0
        + join_count * 1.15
        + subquery_count * 1.5
        + cte_count * 0.7
        + max(0, nesting_depth - 1) * 1.0
        + predicate_count * 0.25
        + aggregate_count * 0.45
        + window_count * 0.8
    )
    score = round(min(10.0, raw_score), 2)

    if score < 2.5:
        rating = "Low"
    elif score < 5.0:
        rating = "Moderate"
    elif score < 7.5:
        rating = "High"
    else:
        rating = "Critical"

    return ComplexityMetrics(
        score=score,
        rating=rating,
        join_count=join_count,
        subquery_count=subquery_count,
        cte_count=cte_count,
        nesting_depth=nesting_depth,
        predicate_count=predicate_count,
        aggregate_count=aggregate_count,
        window_function_count=window_count,
    )
