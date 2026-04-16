from __future__ import annotations

import sqlite3
from io import BytesIO

import pandas as pd

TABLE_NAME = "uploaded_data"


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Clean column names — strip spaces, replace special chars with underscores."""
    df.columns = [
        col.strip().replace(" ", "_").replace(".", "_").replace("-", "_").replace("/", "_")
        for col in df.columns
    ]
    # Drop unnamed index columns pandas sometimes adds
    df = df.loc[:, ~df.columns.str.lower().str.startswith("unnamed")]
    return df


def load_csv_to_sqlite(file_bytes: bytes, filename: str) -> tuple[sqlite3.Connection, str]:
    """
    Load any CSV into an in-memory SQLite database.
    Returns (connection, schema_description_string).
    """
    try:
        df = pd.read_csv(BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError(f"Could not read CSV file '{filename}': {exc}") from exc

    if df.empty:
        raise ValueError("The uploaded CSV file is empty.")

    if len(df.columns) < 2:
        raise ValueError("The CSV must have at least 2 columns.")

    df = _normalize_columns(df)

    # In-memory SQLite — fast, no disk writes needed
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)

    schema = _build_schema_description(df, filename)
    return conn, schema


def _build_schema_description(df: pd.DataFrame, filename: str) -> str:
    """
    Auto-generate a rich schema description so the LLM understands
    the uploaded dataset without any hardcoding.
    """
    lines = [
        f"Table: {TABLE_NAME}",
        f"Source file: {filename}",
        f"Total rows: {len(df):,}",
        f"Total columns: {len(df.columns)}",
        "",
        "Column details:",
    ]

    for col in df.columns:
        dtype = df[col].dtype
        nulls = df[col].isnull().sum()
        null_pct = round(nulls / len(df) * 100, 1)

        if pd.api.types.is_numeric_dtype(dtype):
            col_min = round(df[col].min(), 2)
            col_max = round(df[col].max(), 2)
            col_mean = round(df[col].mean(), 2)
            lines.append(
                f"  - {col} [numeric] | min={col_min} max={col_max} avg={col_mean} | nulls={null_pct}%"
            )
        else:
            unique_vals = df[col].nunique()
            sample_vals = df[col].dropna().unique()[:5].tolist()
            lines.append(
                f"  - {col} [text] | {unique_vals} unique values | sample: {sample_vals} | nulls={null_pct}%"
            )

    lines += [
        "",
        f"Allowed table name for SQL queries: {TABLE_NAME}",
        "Use only SELECT queries. Do not reference any other table.",
    ]

    return "\n".join(lines)


def get_sample_questions(df: pd.DataFrame) -> list[str]:
    """
    Auto-generate 5 relevant example questions based on what columns exist.
    Helps the user know what to ask without any manual configuration.
    """
    questions = []
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    text_cols = df.select_dtypes(exclude="number").columns.tolist()

    if numeric_cols:
        questions.append(f"What is the average {numeric_cols[0]}?")
    if len(numeric_cols) >= 2:
        questions.append(f"Show {numeric_cols[0]} vs {numeric_cols[1]} as a comparison.")
    if text_cols and numeric_cols:
        questions.append(f"What is the average {numeric_cols[0]} by {text_cols[0]}?")
        questions.append(f"Which {text_cols[0]} has the highest {numeric_cols[0]}?")
    if len(text_cols) >= 1:
        questions.append(f"How many records are there for each {text_cols[0]}?")
    if len(numeric_cols) >= 1:
        questions.append(f"Show the distribution of {numeric_cols[0]}.")

    return questions[:5]


def execute_query(conn: sqlite3.Connection, sql: str):
    """Run a validated SQL query and return columns + rows."""
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description] if cursor.description else []
    return columns, rows
