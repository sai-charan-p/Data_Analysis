from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from app.config import settings

SYSTEM_PROMPT = """You are a careful analytics engineer that translates business questions into SQLite SQL.

Rules:
1. Return JSON only — no markdown, no explanation outside the JSON.
2. Use ONLY the table name provided in the schema context. Do not invent table names.
3. Generate a single SELECT query only. Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA, ATTACH, TRUNCATE, VACUUM.
4. Use readable column aliases where helpful.
5. For percentages, multiply by 100 and ROUND to 2 decimal places.
6. Respect SQLite syntax strictly — use SQLite-compatible functions only.
7. When aggregation is present, suggest an appropriate chart type and axes.
8. If the question is ambiguous, state your assumption clearly in the assumptions field.
9. Only reference columns that exist in the schema provided.
10. If the question cannot be answered from the schema, return sql as empty string and explain in assumptions.

Return EXACTLY this JSON shape:
{
  "assumptions": ["list of assumptions or empty list"],
  "sql": "SELECT ...",
  "chart": {"type": "bar|line|scatter|hist|none", "x": "column_name_or_null", "y": "column_name_or_null", "title": "chart title"},
  "business_summary": "One sentence describing what this query answers."
}
"""


class LLMUnavailableError(RuntimeError):
    pass


def _client() -> OpenAI:
    if not settings.openai_api_key:
        raise LLMUnavailableError(
            "OPENAI_API_KEY is not set. Add it to your .env file."
        )
    return OpenAI(api_key=settings.openai_api_key)


def _parse_json(text: str) -> dict[str, Any]:
    """Parse LLM output — strips markdown fences if present."""
    clean = text.strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?\s*", "", clean)
        clean = re.sub(r"\s*```$", "", clean)
    try:
        return json.loads(clean)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model returned invalid JSON:\n{text}") from exc


def generate_sql_from_question(question: str, schema_context: str) -> dict[str, Any]:
    """
    Generate SQL from a plain-English question.
    schema_context is built dynamically from the uploaded CSV — no hardcoding.
    """
    prompt = (
        f"Schema and dataset context:\n{schema_context}\n\n"
        f"Business question:\n{question}"
    )

    response = _client().chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    return _parse_json(response.choices[0].message.content.strip())


def summarize_result(
    question: str,
    sql: str,
    preview_rows: list[dict[str, Any]],
    schema_context: str = "",
) -> str:
    """Write a plain-English business summary of query results."""
    sample = json.dumps(preview_rows[:10], default=str)
    prompt = (
        "You are summarizing analytics query results for a non-technical business stakeholder.\n"
        "Write 3-5 concise sentences as plain text (no markdown bullets, no headers).\n"
        "Only describe patterns visible in the data sample. Do not fabricate numbers.\n"
        "End with one actionable business recommendation if the data supports it.\n\n"
        f"Question asked: {question}\n"
        f"SQL used: {sql}\n"
        f"Data sample (first 10 rows): {sample}"
    )

    response = _client().chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()
