# 🚀 Natural Language Data Assistant — v2.0

> **Version history**
>
> * **v1.0** — UCI Credit Card Dataset, fixed schema, finance domain → [see v1 branch]
> * **v2.0** (current) — Universal CSV upload, any domain, dynamic schema inference

An AI-powered business Q&A app that works with **any CSV dataset**. Upload a file, ask questions in plain English, and get back validated SQL, a results table, an auto-generated chart, and an AI-written insight summary — no SQL knowledge required, no configuration needed.

---

## 📊 Key Impact

* Reduced data analysis time from **hours to seconds** using AI-generated SQL
* Enabled **non-technical users** to query any dataset using plain English
* Built a **schema-aware query system** that adapts to any uploaded CSV
* Prevented unsafe execution using a **SQL validation guard layer**
* Delivered **end-to-end insights (query → chart → summary)** in one workflow

---

## 🔄 What changed from v1.0 to v2.0

| Feature           | v1.0                 | v2.0                             |
| ----------------- | -------------------- | -------------------------------- |
| Dataset support   | UCI Credit Card only | Any CSV file                     |
| Schema            | Hardcoded            | Auto-inferred from uploaded file |
| Domain            | Finance only         | Any domain                       |
| Example questions | Fixed list           | Auto-generated                   |
| Dataset setup     | Manual               | Drag-and-drop upload             |
| KPI definitions   | Hardcoded            | Dynamic                          |
| Table name        | `customers`          | Dynamic                          |

---

## ⚙️ How It Works

1. User uploads a CSV file
2. App infers schema (column types, distributions, samples)
3. User asks a question in plain English
4. OpenAI (gpt-4o) generates SQL using schema context
5. SQL Guard validates the query (blocks unsafe operations)
6. Query executes in SQLite (in-memory)
7. Results are returned as:

   * Table
   * Chart
   * AI-generated insights

---

## 🤔 Why not just use ChatGPT?

This system improves reliability and usability by:

* Enforcing **schema-aware SQL generation**
* Validating queries before execution
* Restricting access to only uploaded data
* Automatically generating charts + insights
* Eliminating manual prompt engineering

👉 Result: **consistent, safe, business-ready outputs**, not raw LLM guesses

---

**Natural Language Data Assistant v2.0 — Universal AI-Powered Business Q&A**
**Python · OpenAI API · SQL · Streamlit**

Upgraded a domain-specific AI analytics tool into a universal natural language data assistant that works with any structured dataset by implementing dynamic schema inference, adaptive prompt generation, and in-memory query execution.

Engineered a schema inference system that detects column types, distributions, and sample values, enabling accurate SQL generation without manual configuration.

Built an interactive Streamlit app with file upload, auto-generated questions, session history, and CSV downloads — enabling self-service analytics across domains.

---

## 📂 What this version does

* Upload any CSV — schema auto-detected
* Auto-generates example questions
* Generates validated SQL dynamically
* Returns charts + summaries + downloads
* Maintains session history
* Works across all domains

---

## 🌍 Supported fields

| Fields       | Example dataset     |
| ------------ | ------------------- |
| Finance      | Credit card default |
| Healthcare   | Hospital quality    |
| Supply Chain | Logistics datasets  |
| Marketing    | Campaign analytics  |
| HR           | Employee attrition  |
| Any          | Any structured CSV  |

---

## 📁 Project structure

```
nl-data-assistant/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── llm.py
│   ├── sql_guard.py
│   ├── charts.py
│   └── main.py
├── data/
├── .env.example
├── requirements.txt
└── README.md
```

---

## ⚡ Setup

```bash
git clone https://github.com/sai-charan-p/Data_Analysis.git
cd nl-data-assistant
git checkout v2
```

```bash
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

```bash
cp .env.example .env
# Add OpenAI API key
```

```bash
streamlit run app/main.py
```

👉 Upload a CSV and start asking questions.

---

## 🔐 SQL validation

* Only `SELECT` queries allowed
* Blocks all destructive operations
* Single statement only
* Restricted to uploaded dataset
* Auto-applies `LIMIT`

---

## ⚙️ Key engineering decisions

**In-memory SQLite**

* Fast (<1s load for ~500K rows)
* No infrastructure required

**Dynamic schema prompting**

* Works for any dataset
* No manual schema definition

**Auto-generated questions**

* Removes blank-page problem
* Improves usability immediately

---

## 🔮 Roadmap (v2.1+)

* Excel (.xlsx) support
* Multi-table joins
* Semantic query caching
* Export insights as PDF reports
* Role-based access controls
* Production DB integration (PostgreSQL / Snowflake)
