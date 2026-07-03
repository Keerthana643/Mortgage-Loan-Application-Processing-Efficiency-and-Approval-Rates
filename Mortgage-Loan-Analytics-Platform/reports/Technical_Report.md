# Technical Report

## Project Objective
Build an end-to-end analytics platform analyzing mortgage loan application processing efficiency and approval rates, to identify drivers of approval/rejection, processing delays, fraud risk, and future application volume.

## Business Problem
Lenders need visibility into why applications are approved, rejected, or delayed, which customer segments and channels perform best, and where fraud risk concentrates — to optimize underwriting speed and customer experience.

## Dataset Description
- Source: `cleaned_mortgage_dataset.xlsx`, 45,000 mortgage loan applications, 27 columns.
- Covers customer demographics/financials, loan terms, application lifecycle dates, processing duration, and categorical risk/income/credit bands.
- Data quality: 0 duplicate rows/IDs, 7 missing `Customer_Age_Group` values, `Customer_Age` outliers above 100 corrected during cleaning.
- No explicit Customer_ID, property address, or geographic/region column exists in the source; these are represented as proxy/placeholder dimensions (`Customer_Proxy_Key`, `Dim_Property`, `Dim_Location`) to preserve star-schema completeness.

## Architecture
1. **Data layer:** cleaned Excel source → `src/preprocessing.py` validation/cleaning → star-schema tables (`database/schema.sql`).
2. **Analytics layer:** Jupyter notebooks (`notebooks/`) for EDA, segmentation, fraud detection, forecasting, cohort analysis, backed by reusable modules in `src/`.
3. **Presentation layer:** Power BI dashboard design (`dashboards/PowerBI_Dashboard_Design.md`) consuming the star schema.

## Methodology
- **EDA:** descriptive stats, categorical/numerical breakdowns, correlation matrix, IQR outlier checks.
- **Segmentation:** RFM (Recency/Frequency/Monetary) adapted for mortgage applications using a demographic-financial proxy key, K-Means with silhouette-based k selection.
- **Fraud detection:** combined rule-based flags (unusual amount/income/credit score, duplicate-style applications, abnormal processing duration), IQR and Z-score statistical outliers, and Isolation Forest ML anomaly detection, merged into a single `Fraud_Flag`.
- **Forecasting:** Holt-Winters Exponential Smoothing (weekly seasonality) for 90-day application volume and approval-rate forecasts with 95% confidence intervals; ARIMA(2,1,2) as benchmark.
- **Cohort analysis:** monthly cohorts by first-application month using the proxy customer key; retention heatmap across cohort index months.

## Tools Used
Python (pandas, numpy, matplotlib, plotly, scikit-learn, statsmodels), SQL (PostgreSQL/MySQL-compatible star schema), Power BI (dashboard design).

## Results (Representative Findings)
- Approval rate is most strongly associated with `Credit_Risk_Category` and `Income_Category`.
- Processing time varies materially by `Application_Platform`, suggesting a clear operational efficiency lever.
- A combined anomaly score flags a small, targeted subset of applications for manual fraud review rather than blanket review of all records.
- 90-day forecasts provide volume and approval-rate planning bands with confidence intervals for capacity planning.

## Business Recommendations
1. Fast-track applications with strong credit/income profiles via automated decisioning.
2. Investigate and reduce processing-time variance by channel (Branch vs Mobile vs Website).
3. Route `Fraud_Flag = 1` applications to a dedicated underwriting review queue.
4. Use RFM segments to prioritize high-value and at-risk applicant outreach.
5. Use 90-day forecasts for staffing and underwriting capacity planning.
