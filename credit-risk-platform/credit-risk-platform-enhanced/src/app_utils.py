
from __future__ import annotations
from pathlib import Path
import pandas as pd


def safe_read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def format_currency(value: float) -> str:
    if pd.isna(value):
        return '$0'
    if abs(value) >= 1_000_000:
        return f'${value/1_000_000:.2f}M'
    if abs(value) >= 1_000:
        return f'${value/1_000:.1f}K'
    return f'${value:,.0f}'


def format_pct(value: float) -> str:
    if pd.isna(value):
        return '0.0%'
    return f'{value*100:.1f}%'
