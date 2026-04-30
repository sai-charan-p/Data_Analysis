import pandas as pd
import numpy as np


def assign_cohorts(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["age_band"] = pd.cut(
        out["AGE"],
        bins=[20, 29, 39, 49, 59, 100],
        labels=["21-29", "30-39", "40-49", "50-59", "60+"]
    ).astype(str)

    out["utilization_band"] = pd.cut(
        out["utilization_ratio"],
        bins=[-0.01, 0.2, 0.5, 0.8, 10],
        labels=["0-20%", "21-50%", "51-80%", "80%+"]
    ).astype(str)
    return out


def build_cohort_summary(df: pd.DataFrame) -> pd.DataFrame:
    cohort = (
        df.groupby(["age_band", "value_segment", "risk_segment"], dropna=False)
          .agg(
              customers=("ID", "count"),
              avg_limit_bal=("LIMIT_BAL", "mean"),
              avg_utilization=("utilization_ratio", "mean"),
              default_rate=("default_next_month", "mean"),
              estimated_revenue=("estimated_revenue", "sum"),
              churn_high_count=("churn_probability_flag", lambda s: (s == "High").sum()),
          )
          .reset_index()
          .sort_values(["estimated_revenue", "customers"], ascending=[False, False])
    )
    return cohort


def build_monthly_behavior_long(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for month_num in range(1, 7):
        rows.append(pd.DataFrame({
            "ID": df["ID"],
            "month_index": month_num,
            "bill_amount": df[f"BILL_AMT{month_num}"],
            "payment_amount": df[f"PAY_AMT{month_num}"],
            "pay_status": df[f"PAY_{month_num}"],
            "LIMIT_BAL": df["LIMIT_BAL"],
            "default_next_month": df["default_next_month"],
            "value_segment": df["value_segment"],
            "risk_segment": df["risk_segment"],
            "utilization_ratio_month": (df[f"BILL_AMT{month_num}"] / df["LIMIT_BAL"]).clip(0, 5),
        }))
    monthly = pd.concat(rows, ignore_index=True)
    return monthly
