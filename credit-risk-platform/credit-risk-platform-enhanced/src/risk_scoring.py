import numpy as np
import pandas as pd

PAY_COLS = [f"PAY_{i}" for i in range(1, 7)]


def build_risk_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    out["repayment_severity"] = out[PAY_COLS].clip(lower=0).mean(axis=1)
    out["max_delinquency"] = out[PAY_COLS].clip(lower=0).max(axis=1)
    out["payment_consistency"] = (out["payment_ratio"]).clip(0, 1.2)
    out["credit_utilization_score"] = out["utilization_ratio"].clip(0, 1.5)
    out["bill_payment_gap"] = ((out["total_bill_amt"] - out["total_pay_amt"]) / out["LIMIT_BAL"]).replace([np.inf, -np.inf], np.nan).fillna(0).clip(0, 5)

    # normalized weighted score
    out["risk_score"] = (
        out["repayment_severity"] * 22
        + out["max_delinquency"] * 8
        + out["credit_utilization_score"] * 30
        + out["bill_payment_gap"] * 18
        + (1 - out["payment_consistency"].clip(0, 1)) * 22
    ).clip(0, 100)

    out["risk_segment"] = pd.cut(
        out["risk_score"],
        bins=[-0.01, 25, 50, 75, 100],
        labels=["Low Risk", "Moderate Risk", "High Risk", "Critical Risk"]
    ).astype(str)

    # churn / attrition warning proxy
    out["engagement_drop_score"] = (
        (out["recent_payment_trend"] < 0).astype(int) * 0.4
        + (out["recent_bill_trend"] < 0).astype(int) * 0.25
        + (out["payment_ratio"] < 0.25).astype(int) * 0.2
        + (out["utilization_ratio"] < 0.15).astype(int) * 0.15
    )

    out["churn_probability_flag"] = np.where(
        out["engagement_drop_score"] >= 0.55, "High",
        np.where(out["engagement_drop_score"] >= 0.30, "Medium", "Low")
    )

    out["high_value_high_risk_flag"] = np.where(
        out["value_segment"].isin(["Top Value", "High Value"]) & out["risk_segment"].isin(["High Risk", "Critical Risk"]),
        1, 0
    )

    return out
