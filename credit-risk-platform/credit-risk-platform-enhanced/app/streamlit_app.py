from __future__ import annotations
import json
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from src.config import PROCESSED_SEGMENTS, PROCESSED_COHORTS, PROCESSED_MONTHLY, KPI_FILE, OUTPUT_DIR
from src.run_pipeline import main as run_pipeline
from src.app_utils import safe_read_csv, format_currency, format_pct

st.set_page_config(
    page_title="Credit Risk & Customer Intelligence Platform",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("💳 Credit Risk & Customer Intelligence Platform")
st.caption("Production-style portfolio app built with SQL · Python · Streamlit · Power BI")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
.small-note {font-size: 0.9rem; color: #6b7280;}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def load_all_data():
    if not PROCESSED_SEGMENTS.exists() or not PROCESSED_COHORTS.exists() or not KPI_FILE.exists() or not PROCESSED_MONTHLY.exists():
        run_pipeline()
    segments = safe_read_csv(PROCESSED_SEGMENTS)
    cohorts  = safe_read_csv(PROCESSED_COHORTS)
    monthly  = safe_read_csv(PROCESSED_MONTHLY)
    kpis     = safe_read_csv(KPI_FILE)

    ml_pred_file    = OUTPUT_DIR / "ml_predictions.csv"
    ml_metrics_file = OUTPUT_DIR / "ml_metrics.json"
    ml_chart_file   = OUTPUT_DIR / "ml_model_performance.png"

    ml_predictions = safe_read_csv(ml_pred_file) if ml_pred_file.exists() else pd.DataFrame()
    ml_metrics     = json.load(open(ml_metrics_file)) if ml_metrics_file.exists() else {}
    ml_chart_path  = str(ml_chart_file) if ml_chart_file.exists() else None

    return segments, cohorts, monthly, kpis, ml_predictions, ml_metrics, ml_chart_path

segments, cohorts, monthly, kpis, ml_predictions, ml_metrics, ml_chart_path = load_all_data()

if segments.empty:
    st.error("No processed data was found. Run `python -m src.run_pipeline` first.")
    st.stop()

st.sidebar.header("Filter portfolio view")
value_options = sorted(segments["value_segment"].dropna().unique().tolist())
risk_options = sorted(segments["risk_segment"].dropna().unique().tolist())
churn_options = sorted(segments["churn_probability_flag"].dropna().unique().tolist())
age_options = sorted(segments["age_band"].dropna().unique().tolist())

value_filter = st.sidebar.multiselect("Value segment", value_options, default=value_options)
risk_filter = st.sidebar.multiselect("Risk segment", risk_options, default=risk_options)
churn_filter = st.sidebar.multiselect("Churn warning", churn_options, default=churn_options)
age_filter = st.sidebar.multiselect("Age band", age_options, default=age_options)
util_limit = float(segments["utilization_ratio"].max()) if not segments.empty else 1.0
util_range = st.sidebar.slider("Utilization range", 0.0, float(max(util_limit, 1.0)), (0.0, float(max(util_limit, 1.0))))

filtered = segments[
    segments["value_segment"].isin(value_filter)
    & segments["risk_segment"].isin(risk_filter)
    & segments["churn_probability_flag"].isin(churn_filter)
    & segments["age_band"].isin(age_filter)
    & segments["utilization_ratio"].between(util_range[0], util_range[1])
].copy()

if filtered.empty:
    st.warning("No customers match the current filters.")
    st.stop()

ranked = filtered.sort_values("estimated_revenue", ascending=False).reset_index(drop=True)
top_n = max(1, int(len(ranked) * 0.10))
metric_values = {
    "Customers": f"{len(filtered):,}",
    "Estimated revenue": format_currency(filtered["estimated_revenue"].sum()),
    "Default rate": format_pct(filtered["default_next_month"].mean()),
    "Avg utilization": format_pct(filtered["utilization_ratio"].mean()),
    "High-risk customers": f"{int(filtered["risk_segment"].isin(["High Risk", "Critical Risk"]).sum()):,}",
    "Top 10% revenue share": format_pct(ranked.head(top_n)["estimated_revenue"].sum() / max(filtered["estimated_revenue"].sum(), 1)),
}
cols = st.columns(len(metric_values))
for col, (label, value) in zip(cols, metric_values.items()):
    col.metric(label, value)

st.markdown("<div class='small-note'>Filters apply to every chart and table below.</div>", unsafe_allow_html=True)

overview_tab, seg_tab, risk_tab, customer_tab, cohort_tab, ml_tab = st.tabs([
    "Executive Overview", "Segmentation", "Risk & Churn", "Customer Explorer", "Cohorts & SQL", "🤖 ML Predictions"
])

with overview_tab:
    c1, c2 = st.columns(2)
    with c1:
        revenue_by_segment = filtered.groupby("value_segment", as_index=False)["estimated_revenue"].sum().sort_values("estimated_revenue", ascending=False)
        fig = px.bar(revenue_by_segment, x="value_segment", y="estimated_revenue", title="Estimated Revenue by Value Segment", text_auto=".2s")
        fig.update_layout(xaxis_title="", yaxis_title="Estimated Revenue")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        risk_dist = filtered.groupby("risk_segment", as_index=False)["ID"].count().rename(columns={"ID": "customers"})
        fig = px.pie(risk_dist, names="risk_segment", values="customers", title="Risk Distribution")
        st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        default_by_value = filtered.groupby("value_segment", as_index=False)["default_next_month"].mean()
        fig = px.bar(default_by_value, x="value_segment", y="default_next_month", title="Default Rate by Value Segment", text_auto=".1%")
        fig.update_traces(texttemplate="%{text}")
        fig.update_layout(yaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)
    with c4:
        util_by_risk = filtered.groupby("risk_segment", as_index=False)["utilization_ratio"].mean()
        fig = px.bar(util_by_risk, x="risk_segment", y="utilization_ratio", title="Average Utilization by Risk Segment", text_auto=".1%")
        fig.update_layout(yaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

with seg_tab:
    st.subheader("Segment performance table")
    segment_table = (
        filtered.groupby(["value_segment", "risk_segment"], as_index=False)
        .agg(
            customers=("ID", "count"),
            estimated_revenue=("estimated_revenue", "sum"),
            avg_utilization=("utilization_ratio", "mean"),
            default_rate=("default_next_month", "mean"),
        )
        .sort_values(["estimated_revenue", "customers"], ascending=[False, False])
    )
    st.dataframe(segment_table, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        scatter = px.scatter(
            filtered,
            x="utilization_ratio",
            y="estimated_revenue",
            color="risk_segment",
            size="LIMIT_BAL",
            hover_data=["ID", "value_segment", "churn_probability_flag"],
            title="Revenue vs Utilization"
        )
        scatter.update_layout(yaxis_title="Estimated Revenue", xaxis_title="Utilization Ratio")
        st.plotly_chart(scatter, use_container_width=True)
    with c2:
        rfm_heat = filtered.groupby(["R_score", "F_score"])["estimated_revenue"].mean().reset_index()
        fig = px.density_heatmap(rfm_heat, x="R_score", y="F_score", z="estimated_revenue", histfunc="avg", title="Average Revenue by R/F Score")
        st.plotly_chart(fig, use_container_width=True)

with risk_tab:
    c1, c2 = st.columns(2)
    with c1:
        churn_dist = filtered.groupby("churn_probability_flag", as_index=False)["ID"].count().rename(columns={"ID": "customers"})
        fig = px.bar(churn_dist, x="churn_probability_flag", y="customers", title="Churn Warning Distribution", text_auto=True)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        hvhr = filtered.groupby("high_value_high_risk_flag", as_index=False)["ID"].count().rename(columns={"ID": "customers"})
        hvhr["flag_label"] = hvhr["high_value_high_risk_flag"].map({0: "Other Customers", 1: "High Value + High Risk"})
        fig = px.bar(hvhr, x="flag_label", y="customers", title="High-Value / High-Risk Exposure", text_auto=True)
        st.plotly_chart(fig, use_container_width=True)

    risk_watchlist = filtered[
        (filtered["risk_segment"].isin(["High Risk", "Critical Risk"]))
        | (filtered["churn_probability_flag"] == "High")
        | (filtered["high_value_high_risk_flag"] == 1)
    ].sort_values(["high_value_high_risk_flag", "estimated_revenue", "risk_score"], ascending=[False, False, False])

    st.subheader("Actionable watchlist")
    st.dataframe(
        risk_watchlist[["ID", "value_segment", "risk_segment", "churn_probability_flag", "estimated_revenue", "utilization_ratio", "payment_ratio", "risk_score"]].head(250),
        use_container_width=True,
    )

with customer_tab:
    st.subheader("Customer drill-down")
    customer_ids = filtered["ID"].astype(int).sort_values().tolist()
    selected_id = st.selectbox("Select customer ID", customer_ids, index=0)

    customer_row = filtered[filtered["ID"].astype(int) == int(selected_id)].iloc[0]
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Value Segment", customer_row["value_segment"])
    p2.metric("Risk Segment", customer_row["risk_segment"])
    p3.metric("Churn Warning", customer_row["churn_probability_flag"])
    p4.metric("Estimated Revenue", format_currency(float(customer_row["estimated_revenue"])))

    d1, d2 = st.columns([1.1, 1.4])
    with d1:
        profile = pd.DataFrame({
            "Attribute": ["Age", "Gender", "Education", "Marital Status", "Credit Limit", "Utilization Ratio", "Payment Ratio", "RFM Score", "Default Next Month"],
            "Value": [
                customer_row["AGE"], customer_row["SEX_LABEL"], customer_row["EDUCATION_LABEL"], customer_row["MARRIAGE_LABEL"],
                f"{customer_row['LIMIT_BAL']:,.0f}", format_pct(float(customer_row["utilization_ratio"])), format_pct(float(customer_row["payment_ratio"])),
                customer_row["RFM_score"], int(customer_row["default_next_month"])
            ]
        })
        st.dataframe(profile, hide_index=True, use_container_width=True)
    with d2:
        monthly_customer = monthly[monthly["ID"].astype(int) == int(selected_id)].sort_values("month_index")
        monthly_long = monthly_customer.melt(
            id_vars=["month_index"],
            value_vars=["bill_amount", "payment_amount", "utilization_ratio_month"],
            var_name="metric",
            value_name="value"
        )
        fig = px.line(monthly_long, x="month_index", y="value", color="metric", markers=True, title="Six-Month Customer Behavior Trend")
        fig.update_layout(xaxis_title="Month Index (1 = most recent in source schema)", yaxis_title="Value")
        st.plotly_chart(fig, use_container_width=True)

with cohort_tab:
    st.subheader("Cohort summary")
    cohort_filtered = cohorts[
        cohorts["value_segment"].isin(value_filter)
        & cohorts["risk_segment"].isin(risk_filter)
        & cohorts["age_band"].isin(age_filter)
    ].copy()
    st.dataframe(cohort_filtered.head(500), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        fig = px.treemap(cohort_filtered, path=["age_band", "value_segment", "risk_segment"], values="estimated_revenue", title="Revenue Contribution by Cohort")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        cohort_top = cohort_filtered.sort_values("estimated_revenue", ascending=False).head(15)
        fig = px.bar(cohort_top, x="estimated_revenue", y="age_band", color="risk_segment", orientation="h", hover_data=["value_segment", "customers"], title="Top Revenue Cohorts")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Example SQL use cases in this project")
    st.code("""
-- Revenue concentration by value tier
SELECT value_segment, SUM(estimated_revenue) AS revenue
FROM customer_segments
GROUP BY value_segment
ORDER BY revenue DESC;

-- High-risk exposure among top customers
SELECT value_segment, risk_segment, COUNT(*) AS customers
FROM customer_segments
GROUP BY value_segment, risk_segment
ORDER BY value_segment, customers DESC;

-- Cohort-level default pattern
SELECT age_band, value_segment, risk_segment, AVG(default_next_month) AS default_rate
FROM cohort_summary
GROUP BY age_band, value_segment, risk_segment;
""", language="sql")

with ml_tab:
    st.subheader("🤖 Machine Learning — Default Prediction Model")

    if ml_metrics:
        st.markdown("### Model Performance Metrics")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Random Forest ROC-AUC", f"{ml_metrics.get('rf_roc_auc', 0):.3f}")
        m2.metric("Gradient Boosting ROC-AUC", f"{ml_metrics.get('gb_roc_auc', 0):.3f}")
        m3.metric("CV Mean AUC (5-fold)", f"{ml_metrics.get('cv_mean_auc', 0):.3f} ± {ml_metrics.get('cv_std_auc', 0):.3f}")
        m4.metric("Avg Precision", f"{ml_metrics.get('rf_avg_precision', 0):.3f}")

        st.markdown("---")

        if ml_chart_path:
            st.image(ml_chart_path, caption="Model Performance — ROC Curve, Confusion Matrix, Calibration, Feature Importance", use_column_width=True)
    else:
        st.info("ML model not yet trained. Run `python -m src.run_pipeline` to train the model.")

    if not ml_predictions.empty:
        st.markdown("### Prediction Distribution")
        c1, c2 = st.columns(2)
        with c1:
            band_counts = ml_predictions["risk_band"].value_counts().reset_index()
            band_counts.columns = ["risk_band", "count"]
            band_order = ["Very Low", "Low", "Medium", "High", "Very High"]
            band_counts["risk_band"] = pd.Categorical(band_counts["risk_band"], categories=band_order, ordered=True)
            band_counts = band_counts.sort_values("risk_band")
            fig = px.bar(band_counts, x="risk_band", y="count",
                         color="risk_band",
                         color_discrete_map={"Very Low": "#27AE60", "Low": "#2ECC71",
                                             "Medium": "#F39C12", "High": "#E74C3C", "Very High": "#C0392B"},
                         title="Customers by ML Risk Band", text_auto=True)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.histogram(ml_predictions, x="pred_default_prob", nbins=30,
                               color_discrete_sequence=["#3498DB"],
                               title="Distribution of Predicted Default Probability")
            fig.update_layout(xaxis_title="Predicted Probability", yaxis_title="Count")
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Actual vs Predicted — By Risk Band")
        if "actual_default" in ml_predictions.columns:
            accuracy_by_band = ml_predictions.groupby("risk_band").agg(
                customers=("ID", "count"),
                actual_default_rate=("actual_default", "mean"),
                avg_predicted_prob=("pred_default_prob", "mean"),
            ).round(4).reset_index()
            accuracy_by_band["actual_default_rate"] = (accuracy_by_band["actual_default_rate"] * 100).round(2)
            accuracy_by_band["avg_predicted_prob"]  = (accuracy_by_band["avg_predicted_prob"] * 100).round(2)
            accuracy_by_band.columns = ["Risk Band", "Customers", "Actual Default Rate %", "Avg Predicted Prob %"]
            st.dataframe(accuracy_by_band, use_container_width=True, hide_index=True)

        st.markdown("### High-Risk Customer Predictions")
        if not ml_predictions.empty and not segments.empty:
            merged = ml_predictions.merge(
                segments[["ID", "value_segment", "risk_segment", "estimated_revenue", "churn_probability_flag"]],
                on="ID", how="left"
            )
            high_risk_ml = merged[merged["risk_band"].isin(["High", "Very High"])].sort_values(
                "pred_default_prob", ascending=False
            )
            st.dataframe(
                high_risk_ml[["ID", "pred_default_prob", "risk_band", "value_segment",
                               "risk_segment", "churn_probability_flag", "estimated_revenue"]].head(100),
                use_container_width=True, hide_index=True
            )
            st.download_button(
                "Download High-Risk ML Predictions",
                high_risk_ml.to_csv(index=False).encode("utf-8"),
                file_name="high_risk_ml_predictions.csv",
                mime="text/csv"
            )

st.download_button(
    "Download filtered customer segments as CSV",
    filtered.to_csv(index=False).encode("utf-8"),
    file_name="filtered_customer_segments.csv",
    mime="text/csv"
)
