from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "credit_default.db"
CSV_PATH = DATA_DIR / "UCI_Credit_Card.csv"


@dataclass(frozen=True)
class Settings:
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    max_sql_rows: int = int(os.getenv("MAX_SQL_ROWS", "5000"))
    app_title: str = "Natural Language Data Assistant"


settings = Settings()
