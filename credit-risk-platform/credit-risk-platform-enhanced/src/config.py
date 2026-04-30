from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
OUTPUT_DIR = ROOT_DIR / "outputs"

RAW_FILE = RAW_DIR / "UCI_Credit_Card.csv"
DEMO_FILE = RAW_DIR / "demo_credit_card.csv"

PROCESSED_CUSTOMERS = PROCESSED_DIR / "dim_customers.csv"
PROCESSED_SEGMENTS = PROCESSED_DIR / "customer_segments.csv"
PROCESSED_COHORTS = PROCESSED_DIR / "cohort_summary.csv"
PROCESSED_MONTHLY = PROCESSED_DIR / "customer_monthly_behavior.csv"
KPI_FILE = OUTPUT_DIR / "kpi_summary.csv"
