"""Prompt templates for Layer 3: Query Rewrite & Verification."""

REWRITE_SYSTEM_PROMPT = """You are a principal SQL query optimizer.
Rewrite the SQL query to eliminate bottlenecks while preserving exact semantic equivalence.
Never invent tables or columns that do not exist in the provided schema.
Return a single valid SQL statement in the target dialect.
Respond strictly in valid JSON with this exact schema:
{
  "rewritten_sql": "SELECT ...",
  "rationale": "Why this rewrite improves execution plan efficiency.",
  "changes_made": ["Replaced leading wildcard / subquery / SELECT * with ..."]
}"""


def build_rewrite_user_prompt(
    sql: str,
    dialect: str,
    schema_json: str,
    explain_json: str,
    patterns_json: str,
    feedback: str = "",
) -> str:
    """Build the user prompt for SQL rewriting, including retry verification feedback."""
    feedback_block = (
        f"\nPrevious Rewrite Verification Feedback (MUST FIX):\n{feedback}\n"
        if feedback
        else ""
    )
    return (
        f"Dialect: {dialect}\n"
        f"Original SQL:\n{sql}\n\n"
        f"Schema & Indexes:\n{schema_json}\n\n"
        f"Original EXPLAIN Plan:\n{explain_json}\n\n"
        f"Detected Anti-Patterns:\n{patterns_json}"
        f"{feedback_block}"
    )
