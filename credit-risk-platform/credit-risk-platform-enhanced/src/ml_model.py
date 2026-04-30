"""
ml_model.py — Credit Default Prediction
Trains Random Forest + Gradient Boosting models on processed customer segments.
Outputs: predictions CSV, feature importance, model metrics.
"""
from __future__ import annotations
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import (
    roc_auc_score, roc_curve, precision_recall_curve,
    average_precision_score, confusion_matrix, classification_report,
)
from sklearn.calibration import calibration_curve

warnings.filterwarnings("ignore")

from .config import PROCESSED_SEGMENTS, OUTPUT_DIR

PREDICTIONS_FILE  = OUTPUT_DIR / "ml_predictions.csv"
ML_METRICS_FILE   = OUTPUT_DIR / "ml_metrics.json"
ML_CHART_FILE     = OUTPUT_DIR / "ml_model_performance.png"
FEAT_IMP_FILE     = OUTPUT_DIR / "ml_feature_importance.png"

FEATURES = [
    "LIMIT_BAL", "AGE",
    "PAY_1", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "avg_bill_amt", "avg_pay_amt",
    "utilization_ratio", "payment_ratio", "delinquency_avg",
    "recent_bill_trend", "recent_payment_trend",
    "R_score", "F_score", "M_score", "RFM_total",
    "risk_score", "repayment_severity", "max_delinquency",
    "credit_utilization_score", "bill_payment_gap",
]


def train_and_predict(df: pd.DataFrame | None = None) -> dict:
    """Train models, save predictions + charts. Returns metrics dict."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if df is None:
        df = pd.read_csv(PROCESSED_SEGMENTS)

    available = [f for f in FEATURES if f in df.columns]
    X = df[available].fillna(0)
    y = df["default_next_month"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # ── Train models ──────────────────────────────────────────────
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=10,
        min_samples_split=20, min_samples_leaf=10,
        class_weight="balanced", random_state=42, n_jobs=-1,
    )
    rf.fit(X_train, y_train)

    gb = GradientBoostingClassifier(
        n_estimators=100, max_depth=4,
        learning_rate=0.1, subsample=0.8, random_state=42,
    )
    gb.fit(X_train, y_train)

    # ── Evaluate ──────────────────────────────────────────────────
    rf_proba = rf.predict_proba(X_test)[:, 1]
    gb_proba = gb.predict_proba(X_test)[:, 1]
    rf_pred  = rf.predict(X_test)

    rf_auc = roc_auc_score(y_test, rf_proba)
    gb_auc = roc_auc_score(y_test, gb_proba)
    rf_ap  = average_precision_score(y_test, rf_proba)

    cv     = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf, X, y, cv=cv, scoring="roc_auc", n_jobs=-1)

    metrics = {
        "rf_roc_auc"        : round(float(rf_auc), 4),
        "gb_roc_auc"        : round(float(gb_auc), 4),
        "rf_avg_precision"  : round(float(rf_ap), 4),
        "cv_mean_auc"       : round(float(cv_scores.mean()), 4),
        "cv_std_auc"        : round(float(cv_scores.std()), 4),
        "train_size"        : int(len(X_train)),
        "test_size"         : int(len(X_test)),
        "default_rate"      : round(float(y.mean()), 4),
        "features_used"     : available,
        "classification_report": classification_report(y_test, rf_pred, output_dict=True),
    }
    ML_METRICS_FILE.write_text(json.dumps(metrics, indent=2))

    # ── Save predictions ──────────────────────────────────────────
    test_idx = X_test.index
    pred_df  = df.loc[test_idx, ["ID"]].copy()
    pred_df["pred_default_prob"]  = rf_proba
    pred_df["pred_default"]       = rf_pred
    pred_df["actual_default"]     = y_test.values
    pred_df["risk_band"] = pd.cut(
        rf_proba,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=["Very Low", "Low", "Medium", "High", "Very High"],
    ).astype(str)
    pred_df.to_csv(PREDICTIONS_FILE, index=False)

    # ── Model performance chart ───────────────────────────────────
    fig = plt.figure(figsize=(18, 10), facecolor="white")
    gs  = gridspec.GridSpec(2, 3, figure=fig, hspace=0.4, wspace=0.35)

    # Feature importance
    importances = pd.Series(rf.feature_importances_, index=available).sort_values(ascending=True)
    ax1 = fig.add_subplot(gs[:, 0])
    colors = ["#E74C3C" if v > importances.median() else "#3498DB" for v in importances]
    ax1.barh(importances.index, importances.values, color=colors)
    ax1.set_title("Feature Importance (Random Forest)", fontweight="bold")
    ax1.set_xlabel("Importance Score")
    ax1.set_facecolor("#F8F9FA")

    # ROC Curve
    ax2 = fig.add_subplot(gs[0, 1])
    fpr, tpr, _ = roc_curve(y_test, rf_proba)
    fpr_gb, tpr_gb, _ = roc_curve(y_test, gb_proba)
    ax2.plot(fpr, tpr, color="#E74C3C", lw=2, label=f"Random Forest (AUC={rf_auc:.3f})")
    ax2.plot(fpr_gb, tpr_gb, color="#3498DB", lw=2, linestyle="--", label=f"Gradient Boosting (AUC={gb_auc:.3f})")
    ax2.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax2.set_title("ROC Curve"); ax2.legend(); ax2.set_facecolor("#F8F9FA")

    # Precision-Recall
    ax3 = fig.add_subplot(gs[0, 2])
    prec, rec, _ = precision_recall_curve(y_test, rf_proba)
    ax3.plot(rec, prec, color="#E74C3C", lw=2, label=f"RF (AP={rf_ap:.3f})")
    ax3.set_title("Precision-Recall Curve"); ax3.legend(); ax3.set_facecolor("#F8F9FA")

    # Confusion Matrix
    ax4 = fig.add_subplot(gs[1, 1])
    cm  = confusion_matrix(y_test, rf_pred)
    ax4.imshow(cm, cmap="RdYlGn_r")
    ax4.set_xticks([0, 1]); ax4.set_yticks([0, 1])
    ax4.set_xticklabels(["No Default", "Default"])
    ax4.set_yticklabels(["No Default", "Default"])
    ax4.set_title("Confusion Matrix"); ax4.set_ylabel("Actual"); ax4.set_xlabel("Predicted")
    for i in range(2):
        for j in range(2):
            ax4.text(j, i, f"{cm[i,j]:,}", ha="center", va="center",
                     fontsize=14, fontweight="bold",
                     color="white" if cm[i, j] > cm.max() / 2 else "black")

    # Calibration
    ax5 = fig.add_subplot(gs[1, 2])
    fop, mpv = calibration_curve(y_test, rf_proba, n_bins=10)
    ax5.plot(mpv, fop, "s-", color="#E74C3C", label="Random Forest")
    ax5.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
    ax5.set_title("Calibration Curve"); ax5.legend(); ax5.set_facecolor("#F8F9FA")

    fig.suptitle("Credit Default Prediction — Model Performance", fontsize=16, fontweight="bold")
    fig.savefig(ML_CHART_FILE, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return metrics


if __name__ == "__main__":
    m = train_and_predict()
    print(f"RF ROC-AUC  : {m['rf_roc_auc']}")
    print(f"GB ROC-AUC  : {m['gb_roc_auc']}")
    print(f"CV Mean AUC : {m['cv_mean_auc']} ± {m['cv_std_auc']}")
