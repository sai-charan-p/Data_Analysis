# Natural Language Data Assistant — v2.0

> **Version history**
> - **v1.0** — UCI Credit Card Dataset, fixed schema, finance domain → [see v1 branch]
> - **v2.0** (current) — Universal CSV upload, any domain, dynamic schema inference

An AI-powered business Q&A app that works with **any CSV dataset**. Upload a file, ask questions in plain English, and get back validated SQL, a results table, an auto-generated chart, and an AI-written insight summary — no SQL knowledge required, no configuration needed.

---

## What changed from v1.0 to v2.0

| Feature | v1.0 | v2.0 |
|---|---|---|
| Dataset support | UCI Credit Card only | Any CSV file |
| Schema | Hardcoded | Auto-inferred from uploaded file |
| Domain | Finance only | Finance, healthcare, supply chain, HR, marketing, and more |
| Example questions | Fixed list | Auto-generated from column names |
| Dataset setup | Manual file placement | Drag-and-drop upload in the UI |
| KPI definitions | Hardcoded for credit risk | Dynamically built from column types and distributions |
| Table name | Hardcoded as `customers` | Dynamic — matches uploaded file |

The core architecture — SQL generation, validation, chart building, and insight summarization — is unchanged. v2.0 makes the data layer fully dynamic so the same app works across any structured dataset.

---

## Screenshots

> Add screenshots here after running the app:
> - `screenshots/upload_screen.png` — file upload and dataset preview
> - `screenshots/question_answer.png` — question with SQL, table, and chart
> - `screenshots/insight_summary.png` — AI-generated insight summary

---

## Resume-ready positioning

**Natural Language Data Assistant v2.0 — Universal AI-Powered Business Q&A**
**Python · OpenAI API · SQL · Streamlit**

Upgraded a domain-specific AI analytics tool (v1.0, UCI Credit Card) into a universal natural language data assistant that works with any structured CSV dataset — finance, healthcare, supply chain, HR, and marketing — by rebuilding the data layer with dynamic schema inference, auto-generated prompts, and in-memory SQLite execution.

Engineered a schema inference engine that auto-detects column types, value distributions, and sample values from any uploaded CSV, building context-rich prompts that enable the LLM to generate accurate, schema-aware SQL without manual configuration.

Deployed an upgraded Streamlit dashboard with drag-and-drop CSV upload, auto-suggested example questions per dataset, session-based question history, and CSV result downloads — enabling non-technical stakeholders to self-serve data analysis across any business domain.

---

## What this version does

- Upload any CSV — the app auto-detects schema and builds the LLM prompt dynamically
- Auto-generates 5 relevant example questions based on your column names
- Generates validated SQL specific to your dataset's table and columns
- Returns results with chart, insight summary, and CSV download
- Maintains full question history within the session
- Works across any domain — no code changes needed

---

## Supported domains

| Domain | Example dataset |
|---|---|
| Finance | UCI Credit Card Default (Kaggle) |
| Healthcare | CMS Medicare Hospital Quality (data.cms.gov) |
| Supply Chain | DataCo Supply Chain (Kaggle) |
| Marketing | IBM Watson Marketing Campaign (Kaggle) |
| HR / People | IBM HR Analytics Attrition (Kaggle) |
| Any other | Any clean CSV with headers |

---

## Project structure

```
nl-data-assistant/
├── app/
│   ├── config.py       — environment settings
│   ├── database.py     — dynamic CSV loader + schema builder + sample question generator
│   ├── llm.py          — OpenAI SQL generation + summarization (schema passed dynamically)
│   ├── sql_guard.py    — SQL validation layer (dynamic table name)
│   ├── charts.py       — auto chart builder
│   └── main.py         — Streamlit UI with upload, history, CSV download
├── data/               — optional: place CSV files here for reference
├── screenshots/        — add screenshots here for README and portfolio
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone and enter the project
```bash
git clone https://github.com/yourname/nl-data-assistant.git
cd nl-data-assistant
git checkout v2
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

### 5. Run
```bash
streamlit run app/main.py
```

### 6. Upload any CSV and start asking questions

---

## SQL validation — unchanged from v1.0

Every AI-generated query is validated before execution:
- Must start with `SELECT`
- No `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `ATTACH`
- No multiple statements
- Must only reference the uploaded table
- Auto-adds `LIMIT` if missing

---

## Key engineering decisions in v2.0

**Why in-memory SQLite?**
No database infrastructure needed. The uploaded CSV loads into memory in under a second for files up to ~500K rows. Fast, portable, and zero setup for the user.

**Why dynamic schema prompting?**
Hardcoding schema descriptions only works for one dataset. By auto-inferring column types, distributions, and sample values, the LLM receives enough context to generate accurate SQL for any dataset without any manual configuration.

**Why auto-generated example questions?**
Users who upload a new dataset don't know what to ask. Auto-generating questions from column names removes the blank-page problem and guides users to productive questions immediately.

---

## Suggested next upgrades

- Support Excel (.xlsx) uploads
- Add semantic caching for repeated questions
- Export full session history as PDF report
- Support multiple CSV uploads and cross-table joins
- Swap SQLite for PostgreSQL or Snowflake for production
- Add role-based question guardrails per dataset
