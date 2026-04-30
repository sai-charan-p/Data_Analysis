from __future__ import annotations

import io
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from app.charts import build_chart
from app.database import execute_query, get_sample_questions, load_csv_to_sqlite
from app.llm import LLMUnavailableError, generate_sql_from_question, summarize_result
from app.sql_guard import validate_sql

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NL Data Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state init ────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "active_idx" not in st.session_state:
    st.session_state.active_idx = None
if "db_conn" not in st.session_state:
    st.session_state.db_conn = None
if "schema_context" not in st.session_state:
    st.session_state.schema_context = None
if "uploaded_df" not in st.session_state:
    st.session_state.uploaded_df = None
if "uploaded_filename" not in st.session_state:
    st.session_state.uploaded_filename = None
if "sample_questions" not in st.session_state:
    st.session_state.sample_questions = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 NL Data Assistant")
    st.caption("Upload any CSV · Ask in plain English · Get instant answers")
    st.divider()

    # File uploader
    st.markdown("#### 1. Upload your dataset")
    uploaded_file = st.file_uploader(
        "Upload a CSV file",
        type=["csv"],
        help="Any CSV file works — finance, healthcare, supply chain, HR, marketing, etc.",
    )

    if uploaded_file is not None:
        # Only reload if it's a new file
        if uploaded_file.name != st.session_state.uploaded_filename:
            with st.spinner("Loading dataset…"):
                try:
                    file_bytes = uploaded_file.read()
                    conn, schema = load_csv_to_sqlite(file_bytes, uploaded_file.name)
                    df_preview = pd.read_csv(io.BytesIO(file_bytes))

                    st.session_state.db_conn = conn
                    st.session_state.schema_context = schema
                    st.session_state.uploaded_df = df_preview
                    st.session_state.uploaded_filename = uploaded_file.name
                    st.session_state.history = []
                    st.session_state.active_idx = None
                    st.session_state.sample_questions = get_sample_questions(df_preview)
                    st.success(f"Loaded: {uploaded_file.name}")
                except Exception as exc:
                    st.error(f"Error loading file: {exc}")
                    st.session_state.db_conn = None

    st.divider()

    # Dataset info
    if st.session_state.uploaded_df is not None:
        df = st.session_state.uploaded_df
        st.markdown("#### Dataset info")
        c1, c2 = st.columns(2)
        c1.metric("Rows", f"{len(df):,}")
        c2.metric("Columns", len(df.columns))
        st.caption(f"File: {st.session_state.uploaded_filename}")
        st.divider()

        # Auto-generated example questions
        if st.session_state.sample_questions:
            st.markdown("#### 2. Try an example question")
            for q in st.session_state.sample_questions:
                if st.button(q, use_container_width=True, key=f"sq_{q[:25]}"):
                    st.session_state["prefill"] = q

        st.divider()

    # History controls
    if st.session_state.history:
        st.markdown("#### Question history")
        st.caption(f"{len(st.session_state.history)} question(s) this session")
        if st.button("🗑 Clear history", use_container_width=True):
            st.session_state.history = []
            st.session_state.active_idx = None
            st.rerun()

# ── Main area ─────────────────────────────────────────────────────────────────
st.markdown("# 📊 Natural Language Data Assistant")
st.markdown(
    "Upload **any CSV dataset** and ask business questions in plain English. "
    "The app generates validated SQL, runs the query, and returns a table, "
    "chart, and AI-written insight — no SQL knowledge needed."
)
st.divider()

# ── No file uploaded state ────────────────────────────────────────────────────
if st.session_state.db_conn is None:
    st.markdown(
        '<div style="text-align:center;padding:3rem 1rem;">'
        '<div style="font-size:3rem;margin-bottom:1rem">📂</div>'
        '<div style="font-size:18px;font-weight:500;margin-bottom:.5rem;color:var(--text-color)">Upload a CSV file to get started</div>'
        '<div style="font-size:14px;color:#888;max-width:480px;margin:0 auto;line-height:1.6">'
        "Upload any structured CSV in the sidebar — finance, healthcare, supply chain, HR, or marketing. "
        "The app will auto-detect the schema and suggest questions you can ask."
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Show supported domains
    st.markdown("---")
    st.markdown("#### Works with any domain")
    d1, d2, d3, d4 = st.columns(4)
    d1.markdown("**🏦 Finance**\nCredit risk, transactions, customer segmentation")
    d2.markdown("**🏥 Healthcare**\nPatient outcomes, readmissions, hospital ops")
    d3.markdown("**🚚 Supply Chain**\nInventory, fulfillment, supplier performance")
    d4.markdown("**📣 Marketing**\nCampaign ROI, CLV, conversion analysis")
    st.stop()

# ── Dataset preview (collapsible) ─────────────────────────────────────────────
with st.expander("Preview dataset", expanded=False):
    df_prev = st.session_state.uploaded_df
    st.dataframe(df_prev.head(20), use_container_width=True)

    # Column type summary
    col_info = pd.DataFrame({
        "Column": df_prev.columns,
        "Type": [str(df_prev[c].dtype) for c in df_prev.columns],
        "Nulls": [df_prev[c].isnull().sum() for c in df_prev.columns],
        "Unique values": [df_prev[c].nunique() for c in df_prev.columns],
    })
    st.markdown("**Column summary**")
    st.dataframe(col_info, use_container_width=True, hide_index=True)

# ── Question input ────────────────────────────────────────────────────────────
prefill = st.session_state.pop("prefill", "")

with st.form("question_form", clear_on_submit=False):
    question = st.text_area(
        "Ask a business question about your dataset",
        value=prefill,
        placeholder="Example: What is the average salary by department?",
        height=100,
    )
    submitted = st.form_submit_button(
        "Generate answer", type="primary", use_container_width=True
    )

# ── Run pipeline ──────────────────────────────────────────────────────────────
if submitted:
    if not question.strip():
        st.warning("Please enter a question before submitting.")
        st.stop()

    result = {
        "question": question.strip(),
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "dataset": st.session_state.uploaded_filename,
        "error": None,
        "sql": None,
        "assumptions": [],
        "business_summary": "",
        "df": None,
        "summary": "",
        "chart_hint": {},
    }

    try:
        with st.spinner("Generating SQL from your question…"):
            llm_output = generate_sql_from_question(
                question,
                st.session_state.schema_context,
            )

        sql = llm_output.get("sql", "")
        result["assumptions"] = llm_output.get("assumptions", [])
        result["chart_hint"] = llm_output.get("chart", {})
        result["business_summary"] = llm_output.get("business_summary", "")

        if not sql.strip():
            result["error"] = (
                "The AI could not generate SQL for this question. "
                "Try rephrasing or check that the columns you mentioned exist in the dataset."
            )
        else:
            validation = validate_sql(sql)
            result["sql"] = validation.cleaned_sql

            if not validation.ok:
                result["error"] = f"SQL validation failed: {validation.message}"
            else:
                with st.spinner("Running validated SQL…"):
                    columns, rows = execute_query(
                        st.session_state.db_conn, validation.cleaned_sql
                    )

                result["df"] = pd.DataFrame(
                    [dict(r) for r in rows], columns=columns
                )

                with st.spinner("Writing insight summary…"):
                    result["summary"] = summarize_result(
                        question,
                        validation.cleaned_sql,
                        result["df"].to_dict(orient="records"),
                        st.session_state.schema_context,
                    )

    except LLMUnavailableError as exc:
        result["error"] = str(exc)
    except Exception as exc:
        result["error"] = str(exc)

    st.session_state.history.insert(0, result)
    st.session_state.active_idx = 0
    st.rerun()

# ── Result renderer ───────────────────────────────────────────────────────────
def render_result(r: dict) -> None:
    if r["error"]:
        st.error(r["error"])
        if r["sql"]:
            st.markdown("**SQL that failed validation:**")
            st.code(r["sql"], language="sql")
        return

    df: pd.DataFrame = r["df"]

    # KPI strip
    k1, k2, k3 = st.columns(3)
    k1.metric("Rows returned", f"{len(df):,}")
    k2.metric("Columns", len(df.columns))
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        first_num = numeric_cols[0]
        k3.metric(f"Avg {first_num}", f"{df[first_num].mean():,.2f}")
    else:
        k3.metric("Status", "Success")

    st.divider()

    if r["business_summary"]:
        st.info(f"**What this answers:** {r['business_summary']}")

    # Table + SQL
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown("#### Results table")
        st.dataframe(df, use_container_width=True, height=280)
        csv_buf = io.StringIO()
        df.to_csv(csv_buf, index=False)
        st.download_button(
            label="⬇ Download results as CSV",
            data=csv_buf.getvalue(),
            file_name=f"result_{r['timestamp'].replace(':', '')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with right:
        st.markdown("#### Generated SQL")
        st.code(r["sql"], language="sql")
        if r["assumptions"]:
            st.markdown("**Assumptions made:**")
            for item in r["assumptions"]:
                st.markdown(f"- {item}")

    # Chart
    fig = build_chart(df, r["chart_hint"])
    if fig is not None:
        st.markdown("#### Auto-generated chart")
        ax = fig.axes[0]
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", labelrotation=30)
        fig.patch.set_alpha(0)
        ax.set_facecolor("none")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    # Insight summary
    if r["summary"]:
        st.markdown("#### Insight summary")
        st.markdown(
            '<div style="background:#f0f4ff;padding:1rem 1.2rem;border-radius:8px;'
            'border-left:4px solid #4B6BFB;font-size:14px;line-height:1.7">'
            + r["summary"].replace("\n", "<br>")
            + "</div>",
            unsafe_allow_html=True,
        )


# ── Render history ────────────────────────────────────────────────────────────
if st.session_state.history:
    st.markdown("---")
    for idx, result in enumerate(st.session_state.history):
        is_open = st.session_state.active_idx == idx
        status = "❌" if result["error"] else "✅"
        preview = result["question"][:80] + ("…" if len(result["question"]) > 80 else "")
        label = f"{status} [{result['timestamp']}]  {preview}"
        with st.expander(label, expanded=is_open):
            render_result(result)
else:
    if st.session_state.db_conn is not None:
        st.markdown(
            '<div style="text-align:center;padding:2rem 1rem;color:#888">'
            '<div style="font-size:2rem;margin-bottom:.5rem">💬</div>'
            '<div style="font-size:15px;font-weight:500;margin-bottom:.3rem">No questions yet</div>'
            '<div style="font-size:13px">Type a question above or click a suggestion in the sidebar</div>'
            "</div>",
            unsafe_allow_html=True,
        )
