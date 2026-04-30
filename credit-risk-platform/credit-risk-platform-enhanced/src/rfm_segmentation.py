import numpy as np
import pandas as pd


def score_quintiles(series: pd.Series, ascending: bool = True) -> pd.Series:
    ranked = series.rank(method="first", ascending=ascending)
    return pd.qcut(ranked, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def build_rfm_segments(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    # Proxy definitions adapted for a credit-card portfolio
    out["recency_proxy"] = -1 * out["PAY_AMT1"]           # more recent activity = better
    out["frequency_proxy"] = (out[[f"PAY_AMT{i}" for i in range(1, 7)]] > 0).sum(axis=1)
    out["monetary_proxy"] = (out["total_bill_amt"] * 0.55 + out["total_pay_amt"] * 0.45)

    out["R_score"] = score_quintiles(out["recency_proxy"], ascending=True)
    out["F_score"] = score_quintiles(out["frequency_proxy"], ascending=True)
    out["M_score"] = score_quintiles(out["monetary_proxy"], ascending=True)
    out["RFM_score"] = out["R_score"].astype(str) + out["F_score"].astype(str) + out["M_score"].astype(str)
    out["RFM_total"] = out[["R_score", "F_score", "M_score"]].sum(axis=1)

    def map_value_tier(val: int) -> str:
        if val >= 13:
            return "Top Value"
        if val >= 10:
            return "High Value"
        if val >= 7:
            return "Mid Value"
        return "Low Value"

    out["value_segment"] = out["RFM_total"].apply(map_value_tier)
    return out
