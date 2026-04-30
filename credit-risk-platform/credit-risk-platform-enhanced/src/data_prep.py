import numpy as np
import pandas as pd
from pathlib import Path
from .config import RAW_FILE, DEMO_FILE

RENAME_MAP = {
    "default.payment.next.month": "default_next_month",
    "PAY_0": "PAY_1",
}

PAY_COLS = [f"PAY_{i}" for i in range(1, 7)]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAY_AMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]


def create_demo_dataset(path: Path, n: int = 5000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "ID": np.arange(1, n + 1),
        "LIMIT_BAL": rng.choice([10000, 20000, 30000, 50000, 70000, 100000, 150000, 200000, 300000, 500000], size=n),
        "SEX": rng.choice([1, 2], size=n, p=[0.45, 0.55]),
        "EDUCATION": rng.choice([1, 2, 3, 4], size=n, p=[0.32, 0.42, 0.22, 0.04]),
        "MARRIAGE": rng.choice([1, 2, 3], size=n, p=[0.45, 0.47, 0.08]),
        "AGE": rng.integers(21, 70, size=n),
    })
    for i in range(1, 7):
        df[f"PAY_{i}"] = rng.choice([-1, 0, 1, 2, 3, 4, 5, 6], size=n, p=[0.12, 0.38, 0.18, 0.12, 0.08, 0.06, 0.04, 0.02])
    util_factor = rng.uniform(0.15, 0.95, size=n)
    base_bill = df["LIMIT_BAL"] * util_factor
    for i in range(1, 7):
        noise = rng.normal(0, df["LIMIT_BAL"] * 0.08, size=n)
        trend = (7 - i) * rng.normal(0.02, 0.03, size=n) * df["LIMIT_BAL"]
        bill = np.maximum(0, base_bill + noise + trend)
        df[f"BILL_AMT{i}"] = bill.astype(int)

    delinquency = df[[f"PAY_{i}" for i in range(1, 7)]].clip(lower=0).mean(axis=1)
    pay_ratio = np.clip(rng.normal(0.35, 0.18, size=n) - delinquency * 0.03, 0.02, 1.1)
    for i in range(1, 7):
        payment_noise = rng.normal(0, 0.08, size=n)
        pay_amt = np.maximum(0, df[f"BILL_AMT{i}"] * np.clip(pay_ratio + payment_noise, 0, 1.05))
        df[f"PAY_AMT{i}"] = pay_amt.astype(int)

    risk_signal = (
        (df[[f"PAY_{i}" for i in range(1, 7)]].clip(lower=0).mean(axis=1) * 0.22)
        + (df[[f"BILL_AMT{i}" for i in range(1, 7)]].mean(axis=1) / df["LIMIT_BAL"]).clip(0, 1.5) * 0.55
        + (1 - (df[[f"PAY_AMT{i}" for i in range(1, 7)]].sum(axis=1) / df[[f"BILL_AMT{i}" for i in range(1, 7)]].sum(axis=1).replace(0, np.nan)).fillna(0)) * 0.4
    )
    default_prob = 1 / (1 + np.exp(-(risk_signal * 2.5 - 1.2)))
    df["default.payment.next.month"] = rng.binomial(1, np.clip(default_prob, 0.03, 0.85))
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


def load_credit_data() -> pd.DataFrame:
    if RAW_FILE.exists():
        df = pd.read_csv(RAW_FILE)
    else:
        if not DEMO_FILE.exists():
            create_demo_dataset(DEMO_FILE)
        df = pd.read_csv(DEMO_FILE)

    df = df.rename(columns=RENAME_MAP).copy()

    required_columns = {"ID", "LIMIT_BAL", "AGE", "SEX", "EDUCATION", "MARRIAGE", "default_next_month"}
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Dataset missing required columns: {missing}")

    for col in PAY_COLS + BILL_COLS + PAY_AMT_COLS:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    return clean_credit_data(df)


def clean_credit_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["SEX_LABEL"] = df["SEX"].map({1: "Male", 2: "Female"}).fillna("Unknown")
    df["EDUCATION_LABEL"] = df["EDUCATION"].map({
        1: "Graduate School",
        2: "University",
        3: "High School",
        4: "Other",
        0: "Other",
        5: "Other",
        6: "Other",
    }).fillna("Other")
    df["MARRIAGE_LABEL"] = df["MARRIAGE"].map({
        1: "Married",
        2: "Single",
        3: "Other",
        0: "Other",
    }).fillna("Other")

    df["avg_bill_amt"] = df[BILL_COLS].mean(axis=1)
    df["avg_pay_amt"] = df[PAY_AMT_COLS].mean(axis=1)
    df["total_bill_amt"] = df[BILL_COLS].sum(axis=1)
    df["total_pay_amt"] = df[PAY_AMT_COLS].sum(axis=1)
    df["utilization_ratio"] = (df["avg_bill_amt"] / df["LIMIT_BAL"]).replace([np.inf, -np.inf], np.nan).fillna(0).clip(0, 5)
    df["payment_ratio"] = (df["total_pay_amt"] / df["total_bill_amt"].replace(0, np.nan)).replace([np.inf, -np.inf], np.nan).fillna(0).clip(0, 3)
    df["delinquency_avg"] = df[PAY_COLS].clip(lower=0).mean(axis=1)
    df["recent_bill_trend"] = df["BILL_AMT1"] - df["BILL_AMT6"]
    df["recent_payment_trend"] = df["PAY_AMT1"] - df["PAY_AMT6"]

    return df
