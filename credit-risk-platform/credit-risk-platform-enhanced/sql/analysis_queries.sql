-- ============================================================
-- Credit Risk & Customer Intelligence Platform
-- Enhanced SQL Analytics Queries
-- ============================================================

-- ── 1. FULL SCHEMA ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS customer_segments (
    ID                      VARCHAR(20)     PRIMARY KEY,
    AGE                     SMALLINT,
    SEX_LABEL               VARCHAR(10),
    EDUCATION_LABEL         VARCHAR(30),
    MARRIAGE_LABEL          VARCHAR(10),
    LIMIT_BAL               DECIMAL(12,2),
    avg_bill_amt            DECIMAL(12,2),
    avg_pay_amt             DECIMAL(12,2),
    utilization_ratio       DECIMAL(6,4),
    payment_ratio           DECIMAL(6,4),
    R_score                 SMALLINT,
    F_score                 SMALLINT,
    M_score                 SMALLINT,
    RFM_score               VARCHAR(5),
    RFM_total               SMALLINT,
    value_segment           VARCHAR(20),
    risk_score              DECIMAL(6,2),
    risk_segment            VARCHAR(20),
    churn_probability_flag  VARCHAR(10),
    default_next_month      SMALLINT,
    estimated_revenue       DECIMAL(12,2),
    high_value_high_risk_flag SMALLINT,
    age_band                VARCHAR(15),
    utilization_band        VARCHAR(15)
);

CREATE TABLE IF NOT EXISTS ml_predictions (
    ID                  VARCHAR(20)     PRIMARY KEY,
    pred_default_prob   DECIMAL(6,4),
    pred_default        SMALLINT,
    actual_default      SMALLINT,
    risk_band           VARCHAR(15)
);

-- ── 2. RFM SEGMENTATION WITH NTILE ───────────────────────────────

WITH rfm_ranked AS (
    SELECT *,
        NTILE(10) OVER (ORDER BY estimated_revenue DESC)    AS revenue_decile,
        NTILE(4)  OVER (ORDER BY RFM_total DESC)            AS rfm_quartile
    FROM customer_segments
)
SELECT
    value_segment,
    risk_segment,
    COUNT(*)                                                AS customers,
    ROUND(AVG(RFM_total), 2)                               AS avg_rfm_score,
    ROUND(AVG(utilization_ratio) * 100, 2)                 AS avg_utilization_pct,
    ROUND(AVG(default_next_month) * 100, 2)                AS default_rate_pct,
    ROUND(SUM(estimated_revenue), 2)                       AS total_revenue,
    ROUND(SUM(estimated_revenue) * 100.0 /
          SUM(SUM(estimated_revenue)) OVER (), 2)          AS revenue_share_pct
FROM rfm_ranked
GROUP BY value_segment, risk_segment
ORDER BY total_revenue DESC;


-- ── 3. REVENUE CONCENTRATION DECILE ANALYSIS ─────────────────────

WITH deciles AS (
    SELECT ID, estimated_revenue,
        NTILE(10) OVER (ORDER BY estimated_revenue DESC) AS decile
    FROM customer_segments
)
SELECT
    decile,
    COUNT(*)                                               AS customers,
    ROUND(SUM(estimated_revenue), 2)                      AS decile_revenue,
    ROUND(SUM(estimated_revenue) * 100.0 /
          SUM(SUM(estimated_revenue)) OVER (), 2)         AS pct_of_total,
    ROUND(SUM(SUM(estimated_revenue)) OVER (
          ORDER BY decile ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) * 100.0 / SUM(SUM(estimated_revenue)) OVER (), 2)  AS cumulative_pct
FROM deciles
GROUP BY decile
ORDER BY decile;


-- ── 4. CHURN EARLY WARNING COHORT ────────────────────────────────

SELECT
    churn_probability_flag,
    risk_segment,
    COUNT(*)                                               AS customers,
    ROUND(AVG(default_next_month) * 100, 2)               AS default_rate_pct,
    ROUND(AVG(utilization_ratio) * 100, 2)                AS avg_utilization_pct,
    ROUND(SUM(estimated_revenue), 2)                      AS total_revenue,
    SUM(high_value_high_risk_flag)                         AS high_value_at_risk
FROM customer_segments
GROUP BY churn_probability_flag, risk_segment
ORDER BY
    CASE churn_probability_flag WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
    default_rate_pct DESC;


-- ── 5. ML MODEL LIFT ANALYSIS ────────────────────────────────────

WITH scored AS (
    SELECT p.ID, p.pred_default_prob, p.actual_default, p.risk_band,
        s.value_segment, s.risk_segment, s.estimated_revenue,
        NTILE(10) OVER (ORDER BY p.pred_default_prob DESC) AS prob_decile
    FROM ml_predictions p
    JOIN customer_segments s ON p.ID = s.ID
)
SELECT
    prob_decile,
    COUNT(*)                                               AS customers,
    SUM(actual_default)                                    AS actual_defaults,
    ROUND(AVG(actual_default) * 100, 2)                   AS default_rate_pct,
    ROUND(AVG(pred_default_prob) * 100, 2)                AS avg_predicted_prob_pct
FROM scored
GROUP BY prob_decile
ORDER BY prob_decile;


-- ── 6. HIGH-VALUE AT-RISK WATCHLIST ──────────────────────────────

SELECT
    s.ID, s.AGE, s.LIMIT_BAL, s.value_segment, s.risk_segment,
    s.churn_probability_flag,
    ROUND(s.utilization_ratio * 100, 1)                   AS utilization_pct,
    ROUND(s.estimated_revenue, 2)                         AS estimated_revenue,
    ROUND(p.pred_default_prob * 100, 1)                   AS ml_default_prob_pct,
    p.risk_band                                            AS ml_risk_band
FROM customer_segments s
LEFT JOIN ml_predictions p ON s.ID = p.ID
WHERE s.value_segment IN ('Top Value', 'High Value')
  AND s.risk_segment IN ('High Risk', 'Critical Risk')
ORDER BY s.estimated_revenue DESC
LIMIT 100;


-- ── 7. EXECUTIVE KPI VIEW ─────────────────────────────────────────

CREATE OR REPLACE VIEW vw_executive_kpis AS
WITH base AS (
    SELECT s.*, p.pred_default_prob,
        NTILE(10) OVER (ORDER BY s.estimated_revenue DESC) AS rev_decile
    FROM customer_segments s
    LEFT JOIN ml_predictions p ON s.ID = p.ID
)
SELECT
    COUNT(*)                                               AS total_customers,
    ROUND(AVG(default_next_month) * 100, 2)               AS overall_default_rate_pct,
    ROUND(SUM(estimated_revenue) / 1e6, 2)                AS total_revenue_million,
    ROUND(AVG(utilization_ratio) * 100, 2)                AS avg_utilization_pct,
    SUM(CASE WHEN risk_segment IN ('High Risk','Critical Risk') THEN 1 ELSE 0 END) AS high_risk_customers,
    ROUND(SUM(CASE WHEN rev_decile = 1 THEN estimated_revenue ELSE 0 END) * 100.0 /
          NULLIF(SUM(estimated_revenue), 0), 2)           AS top10pct_revenue_share,
    SUM(high_value_high_risk_flag)                         AS high_value_at_risk_count,
    ROUND(AVG(pred_default_prob) * 100, 2)                AS avg_ml_default_prob_pct
FROM base;
