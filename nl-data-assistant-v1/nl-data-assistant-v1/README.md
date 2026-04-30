# Natural Language Data Assistant — v1.0

> **Version history**
> - **v1.0** (current) — UCI Credit Card Dataset, fixed schema, finance domain

An AI-powered business Q&A app built on the **UCI Credit Card Default Dataset** (30,000 customers). Ask questions in plain English and get back validated SQL, a results table, an auto-generated chart, and an AI-written insight summary — no SQL knowledge required.

---

## What this version does

v1.0 is purpose-built for credit risk and customer intelligence analytics. It is scoped to one dataset and one domain intentionally — the fixed schema allows tighter prompt engineering, more precise KPI definitions, and a more reliable SQL generation pipeline.

This version demonstrates:
- AI-assisted analytics on structured financial data
- Schema-aware SQL generation using OpenAI gpt-4o
- SQL validation layer that blocks destructive operations before execution
- Business-ready insight summaries for non-technical stakeholders
- Interactive Streamlit dashboard with question history and CSV downloads

---

**Natural Language Data Assistant v1.0 — AI-Powered Credit Risk Q&A**
**Python · OpenAI API · SQL · Streamlit**

Built an AI-powered natural language data assistant using OpenAI API (gpt-4o) and Python that translates plain English business questions into validated SQL queries, executes them against 30,000 UCI credit card customer records, and returns answers with auto-generated charts — reducing analysis turnaround from hours to seconds.

Engineered a prompt validation and SQL error-handling layer to verify AI-generated queries before execution, ensuring alignment with dataset schema and business KPI definitions.

Deployed an interactive Streamlit dashboard enabling non-technical stakeholders to query customer risk, revenue, and churn metrics in plain English — integrating LLM-generated insight summaries with Matplotlib visualizations for immediate business consumption.

---

## Dataset

**UCI Credit Card Default Dataset**
- 30,000 credit card customer records
- Source: Kaggle (free, no signup beyond Kaggle account)
- File: `UCI_Credit_Card.csv` — place inside the `data/` folder

Columns include: credit limit, payment history (6 months), bill amounts (6 months), payment amounts (6 months), demographics, and default status.

---

## Example questions you can ask

**Risk & default analysis**
- What is the default rate by education level?
- Compare default rate for customers with and without delay history.
- Which age group has the highest default rate?

**Credit & payments**
- What is the average credit limit by marital status?
- Show average payment amount for defaulted vs non-defaulted customers.
- Which education group carries the highest average outstanding bill?

**Customer segmentation**
- How many customers fall into each education category?
- Show the breakdown of customers by marital status and sex.
- What percentage of customers have a delay history?

---

## Project structure

```
nl-data-assistant/
├── app/
│   ├── config.py       — environment settings
│   ├── database.py     — UCI data loader + hardcoded schema + KPI definitions
│   ├── llm.py          — OpenAI SQL generation + result summarization
│   ├── sql_guard.py    — SQL validation and execution layer
│   ├── charts.py       — auto chart builder (bar, line, scatter, histogram)
│   └── main.py         — Streamlit UI with history and CSV download
├── data/
│   └── UCI_Credit_Card.csv     ← place file here
├── screenshots/
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone and enter the project
```bash
git clone https://github.com/sai-charan-p/Data_Analysis/nl-data-assistant.git
cd nl-data-assistant
```

### 2. Create virtual environment
```bash
python -m venv .venv
source .venv/bin/activate      # macOS / Linux
.venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### 5. Add the dataset
Place `UCI_Credit_Card.csv` inside the `data/` folder.
Download from: https://www.kaggle.com/datasets/uciml/default-of-credit-card-clients-dataset

### 6. Run
```bash
streamlit run app/main.py
```

---

## SQL validation — what gets blocked

Every AI-generated query is validated before execution:
- Must start with `SELECT`
- No `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `ATTACH`
- No multiple statements
- Must only reference the `customers` table
- Auto-adds `LIMIT` if missing

Caution: LLM output is never trusted blindly — it is validated against schema and business rules before any data is touched.

---

## Limitations of v1.0

- Works only with the UCI Credit Card dataset
- Schema is hardcoded — adding new columns requires code changes
- No support for other fields or datasets
- Single table only — no joins across datasets

I will try addressing above limitations in **v2.0**
