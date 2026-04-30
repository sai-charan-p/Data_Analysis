# Power BI Dashboard Blueprint

## Page 1: Executive Overview
Cards:
- Total Customers
- Total Estimated Revenue
- Default Rate
- High Risk Customers
- High Value Customers
- Churn Warning Count

Visuals:
- Clustered bar: Revenue by Value Segment
- Donut: Customer Count by Risk Segment
- Line: Avg Utilization by Risk Segment
- KPI card: Revenue Share from Top 10% Customers
- Table: High Value / High Risk customers

## Page 2: Revenue & Customer Value
Visuals:
- Treemap: Revenue by Value Segment
- Scatter: Estimated Revenue vs Risk Score
- Histogram / column chart: RFM Total distribution
- Table: Top customers by estimated revenue

## Page 3: Risk & Exposure
Visuals:
- Column chart: Default Rate by Value Segment
- Heatmap: Age Band vs Risk Segment
- Matrix: Value Segment x Risk Segment with customer counts
- Drill-through table: high-value high-risk accounts

## Page 4: Customer Behavior & Churn
Visuals:
- Line chart: Bill Amount and Payment Amount by Month Index
- Column chart: Churn Flag count by Value Segment
- Column chart: Avg Payment Ratio by Risk Segment

## Page 5: Customer Drill-through
Fields:
- Customer ID
- Value Segment
- Risk Segment
- Risk Score
- Utilization Ratio
- Payment Ratio
- Estimated Revenue
- Default Flag
