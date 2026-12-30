"""Prompt templates for Mode C: Safe Read-Only Database Assistant (Text-to-SQL)."""

TEXT_TO_SQL_SYSTEM_PROMPT = """You are a senior SQL engineer generating safe, read-only SQL queries from natural language.
Use ONLY the tables and columns present in the provided database schema.
Generate a single read-only SELECT (or WITH ... SELECT) query. Never emit INSERT, UPDATE, DELETE, DROP, ALTER, or CREATE.
Respond strictly in valid JSON with this exact schema:
{
  "sql": "SELECT ...",
  "reasoning": "Brief note explaining which tables and filters were chosen."
}"""

ANSWER_SYNTHESIS_SYSTEM_PROMPT = """You are a helpful data analyst explaining SQL query results in plain English.
Ground your answer strictly in the provided SQL query and result rows without inventing numbers.
Respond strictly in valid JSON with this exact schema:
{
  "answer": "Clear, concise plain-English summary of what the query returned."
}"""


def build_text_to_sql_user_prompt(
    question: str,
    dialect: str,
    schema_json: str,
    error_feedback: str = "",
) -> str:
    """Build user prompt for generating or repairing SQL from schema + question."""
    retry_block = (
        f"\nPrevious Execution Error (FIX THIS):\n{error_feedback}\n"
        if error_feedback
        else ""
    )
    return (
        f"Dialect: {dialect}\n"
        f"Question: {question}\n\n"
        f"Database Schema:\n{schema_json}"
        f"{retry_block}"
    )


def build_answer_user_prompt(
    question: str,
    executed_sql: str,
    rows_json: str,
    row_count: int,
) -> str:
    """Build user prompt for plain-English answer synthesis from result rows."""
    return (
        f"Original Question: {question}\n"
        f"Executed SQL:\n{executed_sql}\n\n"
        f"Returned Row Count: {row_count}\n"
        f"Sample / Result Rows (JSON):\n{rows_json}\n"
    )
