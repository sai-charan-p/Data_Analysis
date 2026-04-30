import pandas as pd


def compute_kpis(df: pd.DataFrame) -> pd.DataFrame:
    ranked = df.sort_values("estimated_revenue", ascending=False).reset_index(drop=True)
    top_n = max(1, int(len(ranked) * 0.10))
    top_revenue_share = ranked.head(top_n)["estimated_revenue"].sum() / ranked["estimated_revenue"].sum()

    kpis = [
        ("Total Customers", len(df)),
        ("Total Estimated Revenue", round(df["estimated_revenue"].sum(), 2)),
        ("Average Credit Limit", round(df["LIMIT_BAL"].mean(), 2)),
        ("Average Utilization", round(df["utilization_ratio"].mean(), 4)),
        ("Default Rate", round(df["default_next_month"].mean(), 4)),
        ("High Risk Customers", int(df["risk_segment"].isin(["High Risk", "Critical Risk"]).sum())),
        ("High Value Customers", int(df["value_segment"].isin(["High Value", "Top Value"]).sum())),
        ("Churn Warning Count", int((df["churn_probability_flag"] == "High").sum())),
        ("Revenue from Top 10% Customers", round(ranked.head(top_n)["estimated_revenue"].sum(), 2)),
        ("Revenue Share from Top 10% Customers", round(top_revenue_share, 4)),
        ("High Value High Risk Exposure", int(df["high_value_high_risk_flag"].sum())),
    ]

    return pd.DataFrame(kpis, columns=["kpi_name", "kpi_value"])
