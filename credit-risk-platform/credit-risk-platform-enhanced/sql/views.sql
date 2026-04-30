-- Revenue concentration by segment
CREATE VIEW vw_revenue_by_segment AS
SELECT
    value_segment,
    COUNT(*) AS customers,
    SUM(estimated_revenue) AS total_estimated_revenue,
    AVG(estimated_revenue) AS avg_estimated_revenue,
    AVG(default_next_month * 1.0) AS default_rate
FROM credit_customers
GROUP BY value_segment;

-- Risk distribution
CREATE VIEW vw_risk_distribution AS
SELECT
    risk_segment,
    COUNT(*) AS customers,
    SUM(estimated_revenue) AS estimated_revenue,
    AVG(utilization_ratio) AS avg_utilization,
    AVG(default_next_month * 1.0) AS default_rate
FROM credit_customers
GROUP BY risk_segment;

-- High value / high risk exposure
CREATE VIEW vw_high_value_high_risk AS
SELECT
    ID,
    value_segment,
    risk_segment,
    estimated_revenue,
    utilization_ratio,
    payment_ratio,
    default_next_month
FROM credit_customers
WHERE high_value_high_risk_flag = 1;
