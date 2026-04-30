from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from app.config import settings
from app.database import TABLE_NAME

FORBIDDEN_TOKENS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE",
    "TRUNCATE", "ATTACH", "DETACH", "PRAGMA", "VACUUM", "GRANT", "REVOKE",
}

ALLOWED_TABLES = {TABLE_NAME}


@dataclass
class ValidationResult:
    ok: bool
    cleaned_sql: str
    message: str



def _extract_tables(sql: str) -> set[str]:
    pattern = re.compile(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.IGNORECASE)
    return {match.group(1) for match in pattern.finditer(sql)}



def validate_sql(sql: str) -> ValidationResult:
    cleaned = sql.strip().rstrip(";")
    upper = cleaned.upper()

    if not upper.startswith("SELECT"):
        return ValidationResult(False, cleaned, "Only SELECT queries are allowed.")

    if any(token in upper for token in FORBIDDEN_TOKENS):
        return ValidationResult(False, cleaned, "Query contains a forbidden SQL operation.")

    if ";" in cleaned:
        return ValidationResult(False, cleaned, "Multiple SQL statements are not allowed.")

    tables = _extract_tables(cleaned)
    if not tables:
        return ValidationResult(False, cleaned, "Query must reference the customers table.")

    if not tables.issubset(ALLOWED_TABLES):
        return ValidationResult(False, cleaned, f"Only these tables are allowed: {sorted(ALLOWED_TABLES)}")

    if "LIMIT" not in upper:
        cleaned = f"{cleaned}\nLIMIT {settings.max_sql_rows}"

    return ValidationResult(True, cleaned, "SQL passed validation.")



def execute_query(conn: sqlite3.Connection, sql: str):
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description] if cursor.description else []
    return columns, rows
