from __future__ import annotations

import pandas as pd
import streamlit as st

from app.charts import build_chart
from app.database import get_connection, load_credit_data
from app.llm import LLMUnavailableError, generate_sql_from_question, summarize_result
from app.sql_guard import execute_query, validate_sql

st.set_page_config(page_title="Natural Language Data Assistant", layout="wide")

st.title("Natural Language Data Assistant")
st.caption("Ask business questions in plain English. The app converts them into validated SQL, runs the query, and returns charts and insight summaries.")

with st.sidebar:
    st.header("How to use")
    st.write("1. Place UCI_Credit_Card.csv inside the data/ folder.")
    st.write("2. Add OPENAI_API_KEY to your environment or .env.")
    st.write("3. Ask a business question such as default rate by education or avg credit limit by marital status.")
    st.divider()
    st.write("Example prompts")
    st.code(
        """What is the default rate by education level?
Which age groups have the highest average bill amount?
Show the top 10 customer segments by average credit limit.
Compare default rate for customers with and without delay history.
"""
    )

try:
    load_credit_data()
except Exception as exc:
    st.error(f"Startup error: {exc}")
    st.stop()

question = st.text_area(
    "Ask a business question",
    placeholder="Example: What is the default rate by education level?",
    height=120,
)

run = st.button("Generate answer", type="primary")

if run:
    if not question.strip():
        st.warning("Please enter a question first.")
        st.stop()

    try:
        with st.spinner("Generating SQL from your question..."):
            llm_output = generate_sql_from_question(question)

        sql = llm_output.get("sql", "")
        assumptions = llm_output.get("assumptions", [])
        chart_hint = llm_output.get("chart", {})
        business_summary = llm_output.get("business_summary", "")

        validation = validate_sql(sql)
        if not validation.ok:
            st.error(f"Validation failed: {validation.message}")
            st.code(sql or "No SQL returned", language="sql")
            st.stop()

        conn = get_connection()
        try:
            with st.spinner("Running validated SQL..."):
                columns, rows = execute_query(conn, validation.cleaned_sql)
        finally:
            conn.close()

        df = pd.DataFrame([dict(r) for r in rows], columns=columns)

        left, right = st.columns([1.2, 1])
        with left:
            st.subheader("Answer")
            if business_summary:
                st.info(business_summary)
            st.dataframe(df, use_container_width=True)
        with right:
            st.subheader("Generated SQL")
            st.code(validation.cleaned_sql, language="sql")
            if assumptions:
                st.subheader("Assumptions")
                for item in assumptions:
                    st.write(f"- {item}")

        fig = build_chart(df, chart_hint)
        if fig is not None:
            st.subheader("Auto-generated chart")
            st.pyplot(fig)

        with st.spinner("Writing insight summary..."):
            summary = summarize_result(question, validation.cleaned_sql, df.to_dict(orient="records"))
        st.subheader("Insight summary")
        st.write(summary)

    except LLMUnavailableError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.exception(exc)
