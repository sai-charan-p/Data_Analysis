from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

import pandas as pd

from app.config import CSV_PATH, DB_PATH

TABLE_NAME = "customers"

EXPECTED_COLUMNS = [
    "ID", "LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE",
    "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "BILL_AMT1", "BILL_AMT2", "BILL_AMT3", "BILL_AMT4", "BILL_AMT5", "BILL_AMT6",
    "PAY_AMT1", "PAY_AMT2", "PAY_AMT3", "PAY_AMT4", "PAY_AMT5", "PAY_AMT6",
    "default_payment_next_month",
]

NUMERIC_COLUMNS = [
    "LIMIT_BAL", "AGE", "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "BILL_AMT1", "BILL_AMT2", "BILL_AMT3", "BILL_AMT4", "BILL_AMT5", "BILL_AMT6",
    "PAY_AMT1", "PAY_AMT2", "PAY_AMT3", "PAY_AMT4", "PAY_AMT5", "PAY_AMT6",
    "default_payment_next_month",
]

CATEGORY_MAPPINGS = {
    "SEX": {1: "Male", 2: "Female"},
    "EDUCATION": {
        1: "Graduate School",
        2: "University",
        3: "High School",
        4: "Other",
        0: "Unknown",
        5: "Unknown",
        6: "Unknown",
    },
    "MARRIAGE": {1: "Married", 2: "Single", 3: "Other", 0: "Unknown"},
}


def _normalize_columns(columns: Iterable[str]) -> list[str]:
    normalized = []
    for col in columns:
        col = col.strip().replace(" ", "_")
        normalized.append(col)
    return normalized


SCHEMA_DESCRIPTION = """Table: customers
Business meaning:
- Each row is a credit card customer.
- default_payment_next_month: 1 means customer defaulted next month, 0 means did not default.
- LIMIT_BAL: credit limit.
- PAY_0 to PAY_6: repayment status in recent months. Higher values generally indicate worse delinquency.
- BILL_AMT1 to BILL_AMT6: latest six bill statement amounts.
- PAY_AMT1 to PAY_AMT6: latest six repayment amounts.
- SEX, EDUCATION, MARRIAGE are coded categorical fields.
Derived KPI guidance:
- default_rate = AVG(default_payment_next_month) * 100
- avg_credit_limit = AVG(LIMIT_BAL)
- avg_bill_amount = average across BILL_AMT1..BILL_AMT6 if needed
- avg_payment_amount = average across PAY_AMT1..PAY_AMT6 if needed
Allowed table: customers only
"""


def load_credit_data(csv_path: Path = CSV_PATH, db_path: Path = DB_PATH) -> None:
    if db_path.exists():
        return

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {csv_path}. Place UCI_Credit_Card.csv inside the data/ folder."
        )

    df = pd.read_csv(csv_path)
    df.columns = _normalize_columns(df.columns)

    if "default.payment.next.month" in df.columns:
        df = df.rename(columns={"default.payment.next.month": "default_payment_next_month"})

    if df.columns[0].lower().startswith("unnamed"):
        df = df.drop(columns=[df.columns[0]])

    missing = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")

    for col, mapping in CATEGORY_MAPPINGS.items():
        df[f"{col}_LABEL"] = df[col].map(mapping).fillna("Unknown")

    df["AVG_BILL_AMT"] = df[[f"BILL_AMT{i}" for i in range(1, 6 + 1)]].mean(axis=1)
    df["AVG_PAY_AMT"] = df[[f"PAY_AMT{i}" for i in range(1, 6 + 1)]].mean(axis=1)
    df["HAS_DELAY_HISTORY"] = (
        df[["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]].max(axis=1) > 0
    ).astype(int)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)



def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn



def fetch_schema_info() -> str:
    columns = EXPECTED_COLUMNS + ["SEX_LABEL", "EDUCATION_LABEL", "MARRIAGE_LABEL", "AVG_BILL_AMT", "AVG_PAY_AMT", "HAS_DELAY_HISTORY"]
    return SCHEMA_DESCRIPTION + "\nColumns:\n- " + "\n- ".join(columns)
