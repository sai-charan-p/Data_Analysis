from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from app.config import settings
from app.database import fetch_schema_info

SYSTEM_PROMPT = """You are a careful analytics engineer that translates business questions into SQLite SQL.
Rules:
1. Return JSON only.
2. Use the customers table only.
3. Generate a single SELECT query only. No INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA, ATTACH.
4. Prefer readable aliases.
5. For percentages, multiply ratios by 100 and round when appropriate.
6. Respect SQLite syntax.
7. When the user asks for a chart, or when aggregation is present, suggest a chart type and axes.
8. If the question is ambiguous, make the safest reasonable assumption and state it.
9. Stay aligned with the schema and KPI definitions provided.

Return this exact JSON shape:
{
  "assumptions": ["..."],
  "sql": "SELECT ...",
  "chart": {"type": "bar|line|scatter|hist|none", "x": "column_or_null", "y": "column_or_null", "title": "..."},
  "business_summary": "One short sentence about what the query is designed to answer."
}
"""


class LLMUnavailableError(RuntimeError):
    pass


def _client() -> OpenAI:
    if not settings.openai_api_key:
        raise LLMUnavailableError("OPENAI_API_KEY is not set.")
    return OpenAI(api_key=settings.openai_api_key)


def _parse_json(text: str) -> dict[str, Any]:
    clean = text.strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?\s*", "", clean)
        clean = re.sub(r"\s*```$", "", clean)
    try:
        return json.loads(clean)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model returned invalid JSON:\n{text}") from exc


def generate_sql_from_question(question: str) -> dict[str, Any]:
    prompt = f"Schema and KPI context:\n{fetch_schema_info()}\n\nUser question:\n{question}"
    response = _client().chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    return _parse_json(response.choices[0].message.content.strip())


def summarize_result(question: str, sql: str, preview_rows: list[dict[str, Any]]) -> str:
    sample = json.dumps(preview_rows[:10], default=str)
    prompt = (
        "You are summarizing analytics results for a business stakeholder. "
        "Write 3-5 concise bullet-style sentences as plain text, no markdown bullets. "
        "Mention patterns visible in the sample only and avoid fabricating certainty.\n\n"
        f"Question: {question}\nSQL: {sql}\nPreview rows: {sample}"
    )
    response = _client().chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()
