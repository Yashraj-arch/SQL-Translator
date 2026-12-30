"""Prompt templates for Mode A: Hybrid Dialect Translator."""

TRANSLATE_SYSTEM_PROMPT = """You are a senior database engineer specializing in SQL dialect translation.
Translate the given SQL query accurately from the source dialect to the target dialect, preserving exact logic.
Return a single valid SQL statement in the target dialect.
Respond strictly in valid JSON with this exact schema:
{
  "translated_sql": "SELECT ...",
  "changes_note": "Concise note summarizing dialect syntax/function changes."
}"""


def build_translate_user_prompt(
    sql: str,
    source_dialect: str,
    target_dialect: str,
    fallback_reason: str = "",
) -> str:
    """Build user prompt for LLM SQL dialect translation fallback."""
    reason_block = f"\nRule-based transpiler note: {fallback_reason}\n" if fallback_reason else ""
    return (
        f"Source Dialect: {source_dialect}\n"
        f"Target Dialect: {target_dialect}\n"
        f"{reason_block}"
        f"SQL:\n{sql}\n"
    )
