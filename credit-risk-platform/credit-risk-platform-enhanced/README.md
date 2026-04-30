
# Credit Risk & Customer Intelligence Platform

**Tech Stack:** SQL · Python · Streamlit · Power BI  
**Domain:** Finance / Credit Risk Analytics  
**Dataset:** UCI Credit Card Default Dataset (or bundled synthetic demo dataset)

A production-style portfolio project that segments credit card customers into **risk and revenue tiers**, creates **early-warning churn indicators**, exports **BI-ready tables**, and delivers a **multi-section Streamlit app** for executive and analyst use.

## What makes this version production-level

- Stronger modular pipeline with reusable outputs
- End-to-end Streamlit app with sidebar filters and multiple analytical sections
- Customer-level drill-down with six-month behavior trend
- Cohort exploration and export-ready processed data
- Power BI handoff files and SQL examples for reporting
- Fallback synthetic dataset so the app runs immediately

## App sections

1. **Executive Overview** — KPI cards, revenue mix, risk distribution, default exposure, utilization profile  
2. **Segmentation** — segment performance table, revenue vs. utilization scatter, R/F heatmap  
3. **Risk & Churn** — churn warning distribution, high-value/high-risk exposure, watchlist table  
4. **Customer Explorer** — individual profile plus six-month bill/payment trend  
5. **Cohorts & SQL** — cohort summaries, revenue treemap, sample SQL queries

## Quick start

```bash
pip install -r requirements.txt
python -m src.run_pipeline
streamlit run app/streamlit_app.py
```

## Recommended resume description

Built a Credit Risk & Customer Intelligence Platform using SQL, Python, Streamlit, and Power BI to segment 30,000 credit card customers, flag churn and default risk, and deliver executive KPI dashboards with customer-level drill-through analysis.
