from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd


def infer_chart(df: pd.DataFrame, chart_hint: dict | None = None):
    if df.empty or len(df.columns) < 2:
        return None

    if chart_hint and chart_hint.get("type") in {"bar", "line", "scatter", "hist"}:
        x = chart_hint.get("x")
        y = chart_hint.get("y")
        if x in df.columns and (y in df.columns or chart_hint.get("type") == "hist"):
            return chart_hint

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    non_numeric_cols = [c for c in df.columns if c not in numeric_cols]

    if non_numeric_cols and numeric_cols:
        return {"type": "bar", "x": non_numeric_cols[0], "y": numeric_cols[0], "title": f"{numeric_cols[0]} by {non_numeric_cols[0]}"}
    if len(numeric_cols) >= 2:
        return {"type": "scatter", "x": numeric_cols[0], "y": numeric_cols[1], "title": f"{numeric_cols[1]} vs {numeric_cols[0]}"}
    if len(numeric_cols) == 1:
        return {"type": "hist", "x": numeric_cols[0], "y": None, "title": f"Distribution of {numeric_cols[0]}"}
    return None



def build_chart(df: pd.DataFrame, chart_spec: dict | None):
    chart = infer_chart(df, chart_spec)
    if not chart:
        return None

    fig, ax = plt.subplots(figsize=(9, 5))
    chart_type = chart["type"]
    x = chart.get("x")
    y = chart.get("y")
    title = chart.get("title") or "Auto-generated chart"

    if chart_type == "bar":
        plot_df = df.sort_values(by=y, ascending=False).head(20)
        plot_df.plot(kind="bar", x=x, y=y, ax=ax, legend=False)
        ax.set_ylabel(y)
    elif chart_type == "line":
        plot_df = df.head(50)
        plot_df.plot(kind="line", x=x, y=y, ax=ax, legend=False)
        ax.set_ylabel(y)
    elif chart_type == "scatter":
        df.plot(kind="scatter", x=x, y=y, ax=ax)
    elif chart_type == "hist":
        df[x].plot(kind="hist", bins=20, ax=ax)
        ax.set_xlabel(x)
    else:
        plt.close(fig)
        return None

    ax.set_title(title)
    plt.tight_layout()
    return fig
