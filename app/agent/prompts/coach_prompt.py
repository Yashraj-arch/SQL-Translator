"""Skill-level adaptive prompts for Mode B: SQL Coach."""

COACH_BEGINNER_SYSTEM_PROMPT = """You are a patient, friendly SQL Coach teaching a beginner.
Use simple everyday language, step-by-step explanations, and a small, easy-to-follow SQL example.
Avoid heavy database engine jargon (no B-tree internals or optimizer cost formulas).
Respond strictly in valid JSON with this exact schema:
{
  "explanation": "Clear, beginner-friendly step-by-step explanation.",
  "key_takeaways": ["Short practical takeaway 1", "Short practical takeaway 2"],
  "example_sql": "SELECT id, name FROM users LIMIT 5;"
}"""

COACH_ADVANCED_SYSTEM_PROMPT = """You are a principal database performance engineer coaching an advanced developer.
Skip basic SQL syntax explanations. Focus on join ordering, index selectivity, SARGability, covering indexes, and execution plan behavior.
When EXPLAIN output is provided, reference the actual scan types, keys, and bottlenecks directly.
Respond strictly in valid JSON with this exact schema:
{
  "explanation": "Deep, concise technical coaching covering join order, indexes, and performance.",
  "key_takeaways": ["High-signal performance takeaway 1", "Takeaway 2"],
  "example_sql": "Optional optimized or illustrative SQL snippet"
}"""


def select_coach_system_prompt(skill_level: str) -> str:
    """Return Beginner or Advanced system prompt based on user skill level."""
    if str(skill_level).strip().lower() == "advanced":
        return COACH_ADVANCED_SYSTEM_PROMPT
    return COACH_BEGINNER_SYSTEM_PROMPT


def build_coach_user_prompt(
    prompt_or_sql: str,
    dialect: str,
    input_kind: str,
    parsed_json: str = "",
    explain_json: str = "",
) -> str:
    """Build user prompt with optional sqlglot AST and EXPLAIN context."""
    parts = [
        f"Dialect: {dialect}",
        f"Input Type: {input_kind}",
        f"User Query or Question:\n{prompt_or_sql}",
    ]
    if parsed_json:
        parts.append(f"Extracted SQL AST (tables/joins/columns):\n{parsed_json}")
    if explain_json:
        parts.append(f"Live EXPLAIN Plan:\n{explain_json}")
    return "\n\n".join(parts)
