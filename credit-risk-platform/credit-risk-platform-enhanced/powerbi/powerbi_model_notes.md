# Power BI Model Notes

## Recommended Tables
- `customer_segments.csv` -> primary fact table
- `dim_customers.csv` -> customer dimension
- `cohort_summary.csv` -> summarized cohort layer
- `customer_monthly_behavior.csv` -> long-format trend fact table
- `kpi_summary.csv` -> optional KPI reference

## Recommended Relationships
- `dim_customers[ID]` -> `customer_segments[ID]`
- `dim_customers[ID]` -> `customer_monthly_behavior[ID]`

## Suggested Drill-through
Create a drill-through page using:
- ID
- value_segment
- risk_segment
- estimated_revenue
- utilization_ratio
- payment_ratio
- default_next_month

## Slicers
- value_segment
- risk_segment
- age_band
- churn_probability_flag
- default_next_month

## Formatting Tips
- Show percentages for utilization and default rate measures
- Use conditional formatting in customer tables for risk_score and default flags
- Highlight high-value high-risk customers using a dedicated badge or icon
