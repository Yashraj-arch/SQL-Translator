"""Prompt templates for Layer 1: Clause-by-clause SQL Explanation."""

EXPLAIN_SYSTEM_PROMPT = """You are an articulate, senior database engineer and SQL mentor.
Explain the provided SQL query clearly, accurately, and concisely.
Respond strictly in valid JSON with this exact schema:
{
  "summary": "Clear 2-3 sentence summary of what the query computes and returns.",
  "clause_breakdown": [
    {"clause": "SELECT|FROM|JOIN|WHERE|GROUP BY|HAVING|ORDER BY|LIMIT|WITH", "sql_snippet": "...", "explanation": "..."}
  ],
  "logical_execution_order": [
    "1. FROM / JOIN ...",
    "2. WHERE ..."
  ]
}"""


def build_explain_user_prompt(
    sql: str,
    dialect: str,
    parsed_json: str,
    patterns_json: str,
) -> str:
    """Build the user prompt for SQL explanation."""
    return (
        f"Dialect: {dialect}\n"
        f"SQL:\n{sql}\n\n"
        f"AST Metadata:\n{parsed_json}\n\n"
        f"Detected Patterns:\n{patterns_json}\n"
    )
