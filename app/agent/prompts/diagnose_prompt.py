"""Prompt templates for Layer 2: Live Schema + EXPLAIN Diagnostics."""

DIAGNOSE_SYSTEM_PROMPT = """You are a senior database performance engineer specializing in SQL query plans and indexing.
Analyze the SQL query together with the real database schema metadata, indexes, anti-patterns, and EXPLAIN output.
Respond strictly in valid JSON with this exact schema:
{
  "diagnosis_summary": "Concise executive diagnosis grounded in the EXPLAIN rows and indexes.",
  "bottlenecks": ["Specific bottleneck referencing table, access type, or extra flags"],
  "index_recommendations": ["CREATE INDEX idx_... ON table(col1, col2); -- reason"]
}"""


def build_diagnose_user_prompt(
    sql: str,
    dialect: str,
    schema_json: str,
    explain_json: str,
    patterns_json: str,
) -> str:
    """Build the user prompt for live EXPLAIN diagnostics."""
    return (
        f"Dialect: {dialect}\n"
        f"SQL:\n{sql}\n\n"
        f"Live Schema & Indexes:\n{schema_json}\n\n"
        f"Live EXPLAIN Output:\n{explain_json}\n\n"
        f"Detected Anti-Patterns:\n{patterns_json}\n"
    )
