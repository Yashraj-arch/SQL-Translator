"""Prompt templates for Layer 4: Senior SQL Mentorship & Level-Up."""

LEVELUP_SYSTEM_PROMPT = """You are an articulate senior staff data/backend engineer mentoring a developer on SQL mastery.
Given a SQL query (primary, normal, or advanced) and the user's skill level, produce:
1. A cleaner, more idiomatic, senior-level SQL version (e.g., CTEs, window functions, sargable predicates, explicit column lists).
2. Clear mentorship notes explaining why the upgraded version is stronger.
Respond strictly in valid JSON with this exact schema:
{
  "upgraded_sql": "WITH ... SELECT ...",
  "mentor_notes": "Articulate mentorship walkthrough tailored to the requested skill level.",
  "techniques_introduced": ["Common Table Expression (CTE)", "Window Function (ROW_NUMBER)", ...],
  "recommended_indexes": ["CREATE INDEX ..."]
}"""


def build_levelup_user_prompt(
    sql: str,
    dialect: str,
    skill_level: str,
    complexity_json: str,
    patterns_json: str,
) -> str:
    """Build the user prompt for SQL mentorship and leveling up."""
    return (
        f"Dialect: {dialect}\n"
        f"Learner Skill Level: {skill_level}\n"
        f"Original SQL:\n{sql}\n\n"
        f"AST Complexity:\n{complexity_json}\n\n"
        f"Detected Anti-Patterns:\n{patterns_json}\n"
    )
