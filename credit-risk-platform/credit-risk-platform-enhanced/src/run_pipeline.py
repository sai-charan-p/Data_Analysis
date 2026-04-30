
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
from .config import (
    PROCESSED_DIR,
    OUTPUT_DIR,
    PROCESSED_CUSTOMERS,
    PROCESSED_SEGMENTS,
    PROCESSED_COHORTS,
    PROCESSED_MONTHLY,
    KPI_FILE,
)
from .data_prep import load_credit_data
from .rfm_segmentation import build_rfm_segments
from .risk_scoring import build_risk_features
from .cohort_analysis import assign_cohorts, build_cohort_summary, build_monthly_behavior_long
from .kpi_export import compute_kpis
from .ml_model import train_and_predict


PIPELINE_SUMMARY_FILE = OUTPUT_DIR / 'pipeline_summary.json'
SEGMENT_SUMMARY_FILE = OUTPUT_DIR / 'segment_summary.csv'
RISK_SUMMARY_FILE = OUTPUT_DIR / 'risk_summary.csv'


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_credit_data()
    df = build_rfm_segments(df)

    df['estimated_revenue'] = (
        df['total_bill_amt'] * 0.018
        + df['total_pay_amt'] * 0.007
        + (df['LIMIT_BAL'] * df['utilization_ratio'] * 0.002)
    ).round(2)

    df = build_risk_features(df)
    df = assign_cohorts(df)

    customer_segments = df[[
        'ID', 'AGE', 'SEX_LABEL', 'EDUCATION_LABEL', 'MARRIAGE_LABEL', 'LIMIT_BAL',
        'avg_bill_amt', 'avg_pay_amt', 'utilization_ratio', 'payment_ratio',
        'R_score', 'F_score', 'M_score', 'RFM_score', 'RFM_total', 'value_segment',
        'risk_score', 'risk_segment', 'churn_probability_flag', 'default_next_month',
        'estimated_revenue', 'high_value_high_risk_flag', 'age_band', 'utilization_band'
    ]].copy()

    dim_customers = df[[
        'ID', 'AGE', 'SEX_LABEL', 'EDUCATION_LABEL', 'MARRIAGE_LABEL', 'LIMIT_BAL', 'age_band'
    ]].copy()

    cohort_summary = build_cohort_summary(df)
    monthly_behavior = build_monthly_behavior_long(df)
    kpis = compute_kpis(df)

    segment_summary = (
        customer_segments.groupby('value_segment', as_index=False)
        .agg(
            customers=('ID', 'count'),
            estimated_revenue=('estimated_revenue', 'sum'),
            avg_utilization=('utilization_ratio', 'mean'),
            default_rate=('default_next_month', 'mean')
        )
        .sort_values('estimated_revenue', ascending=False)
    )

    risk_summary = (
        customer_segments.groupby('risk_segment', as_index=False)
        .agg(
            customers=('ID', 'count'),
            estimated_revenue=('estimated_revenue', 'sum'),
            avg_utilization=('utilization_ratio', 'mean'),
            default_rate=('default_next_month', 'mean')
        )
        .sort_values('customers', ascending=False)
    )

    dim_customers.to_csv(PROCESSED_CUSTOMERS, index=False)
    customer_segments.to_csv(PROCESSED_SEGMENTS, index=False)
    cohort_summary.to_csv(PROCESSED_COHORTS, index=False)
    monthly_behavior.to_csv(PROCESSED_MONTHLY, index=False)
    kpis.to_csv(KPI_FILE, index=False)
    segment_summary.to_csv(SEGMENT_SUMMARY_FILE, index=False)
    risk_summary.to_csv(RISK_SUMMARY_FILE, index=False)

    summary = {
        'rows_processed': int(len(df)),
        'unique_customers': int(df['ID'].nunique()),
        'output_files': {
            'dim_customers': str(PROCESSED_CUSTOMERS),
            'customer_segments': str(PROCESSED_SEGMENTS),
            'cohort_summary': str(PROCESSED_COHORTS),
            'customer_monthly_behavior': str(PROCESSED_MONTHLY),
            'kpi_summary': str(KPI_FILE),
            'segment_summary': str(SEGMENT_SUMMARY_FILE),
            'risk_summary': str(RISK_SUMMARY_FILE),
        },
    }
    # ── ML Model ──────────────────────────────────────────────────
    print("Training ML default prediction model...")
    ml_metrics = train_and_predict(df)
    summary["ml_metrics"] = {
        "rf_roc_auc"  : ml_metrics["rf_roc_auc"],
        "gb_roc_auc"  : ml_metrics["gb_roc_auc"],
        "cv_mean_auc" : ml_metrics["cv_mean_auc"],
    }
    summary["output_files"]["ml_predictions"]       = str(OUTPUT_DIR / "ml_predictions.csv")
    summary["output_files"]["ml_model_performance"] = str(OUTPUT_DIR / "ml_model_performance.png")

    PIPELINE_SUMMARY_FILE.write_text(json.dumps(summary, indent=2))

    print('Pipeline completed successfully.')
    for key, value in summary['output_files'].items():
        print(f'{key}: {value}')


if __name__ == '__main__':
    main()
