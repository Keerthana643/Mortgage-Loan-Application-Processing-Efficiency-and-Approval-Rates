# Mortgage Loan Analytics Platform

End-to-end data analytics platform for **Mortgage Loan Application Processing Efficiency and Approval Rates** — data engineering, EDA, customer segmentation, fraud detection, forecasting, cohort analysis, and Power BI dashboard design.

## Project Overview
This project analyzes 45,000 mortgage loan applications to understand approval drivers, processing efficiency, customer behavior, and fraud risk, and to forecast future application demand.

## Problem Statement
Develop analytics and interactive reports to understand factors influencing application processing time, approval rates, and customer drop-off; identify ways to optimize underwriting and digital application platforms for faster approvals and better customer experience.

## Dataset Information
- File: `data/processed/cleaned_mortgage_dataset.xlsx`
- 45,000 rows × 27 columns
- Covers: customer demographics, financial profile, loan terms, application lifecycle dates, processing duration, and pre-computed risk/income/credit bands
- Data quality: 0 duplicate rows/IDs; 7 missing values (`Customer_Age_Group`); a small number of `Customer_Age` outliers corrected in preprocessing
- See `database/data_dictionary.md` for full column definitions

## Architecture
```
Excel source → preprocessing/cleaning (src/) → Star Schema (database/)
            → Analytics notebooks (notebooks/) → Reports (reports/)
            → Power BI Dashboard (dashboards/)
```

## Star Schema
**Fact:** `Fact_Loan_Application`
**Dimensions:** `Dim_Customer`, `Dim_Loan`, `Dim_Date`, `Dim_Property`*, `Dim_Employment`, `Dim_Channel`, `Dim_Location`*

\* `Dim_Property` and `Dim_Location` are schema placeholders — the source data has no explicit property or geographic columns; they are included for star-schema completeness and future enrichment.

Full DDL: `database/schema.sql`
Full Power BI data model (relationships, keys, cardinality): `dashboards/PowerBI_Dashboard_Design.md` §1

## Technology Stack
- **Python:** pandas, numpy, matplotlib, plotly, scikit-learn, statsmodels
- **Database:** PostgreSQL/MySQL-compatible SQL
- **BI:** Power BI

## Installation Steps
```bash
git clone <repo-url>
cd Mortgage-Loan-Analytics-Platform
pip install -r requirements.txt
jupyter notebook
```

## Folder Structure
```
Mortgage-Loan-Analytics-Platform/
├── README.md
├── requirements.txt
├── LICENSE
├── data/processed/cleaned_mortgage_dataset.xlsx
├── database/schema.sql, data_dictionary.md
├── notebooks/EDA_Analysis.ipynb, Customer_Segmentation.ipynb,
│             Fraud_Detection.ipynb, Forecasting.ipynb, Cohort_Analysis.ipynb
├── src/preprocessing.py, feature_engineering.py, segmentation.py,
│      fraud_detection.py, forecasting.py
├── dashboards/PowerBI_Dashboard_Design.md, DAX_Measures.md, Power_Query_ETL.md
│               screenshots/ (placeholders — add exported .png per page after building the report)
└── reports/Technical_Report.md, Business_Insights.md
```

## Execution Instructions
1. Run notebooks in order: `EDA_Analysis` → `Customer_Segmentation` → `Fraud_Detection` → `Forecasting` → `Cohort_Analysis`
2. Each notebook imports reusable functions from `src/`
3. Load `database/schema.sql` into PostgreSQL/MySQL to build the star schema
4. Build the Power BI report using `dashboards/Power_Query_ETL.md` (data model), `dashboards/DAX_Measures.md` (measures), and `dashboards/PowerBI_Dashboard_Design.md` (page layout) — see the "Power BI Dashboard" section below for the step-by-step

## 📊 Power BI Dashboard

A complete Power BI implementation layer sits in `dashboards/`, built directly
on top of the star schema above — no Python involved in the BI layer, only
Power Query (M) and DAX:

| File | Contents |
|---|---|
| `dashboards/PowerBI_Dashboard_Design.md` | Full data model spec — relationships, primary/foreign keys, cardinality, and the layout/visuals/filters for all 5 report pages |
| `dashboards/Power_Query_ETL.md` | Every Power Query step (data load, cleaning, type/column transformations, feature creation) with runnable M code, building the star schema from the flat Excel source |
| `dashboards/DAX_Measures.md` | Every DAX measure (Total/Approved/Rejected Applications, Approval/Rejection Rate %, Average Processing Time, Average Loan Amount, Total Loan Value, Customer Conversion Rate, Fraud Count, plus per-page supporting measures) |

**Report pages:**
1. **Executive Overview** — KPI cards, application trend, approval vs rejection, channel performance
2. **Loan Application Analysis** — loan category, loan amount, credit score, and income-impact analysis
3. **Customer Analytics** — demographics, employment analysis, segmentation, high-value customer analysis
4. **Risk and Fraud Monitoring** — fraud-flagged applications, risk categories, outlier analysis
5. **Operational Efficiency** — processing time, delay analysis, regional/channel performance

### How to open and use the dashboard
1. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (free, Windows only).
2. Open Power BI Desktop → **Get Data → Excel Workbook** → select `data/processed/cleaned_mortgage_dataset.xlsx`.
3. Follow `dashboards/Power_Query_ETL.md` step by step in the Power Query Editor to build the Staging query, the 7 dimension queries, and the fact query (copy/paste the provided M code into each query's Advanced Editor).
4. Close & Apply, then build the relationships listed in `dashboards/PowerBI_Dashboard_Design.md` §1.2 in **Model View**.
5. Create a `_Measures` table and add every DAX measure from `dashboards/DAX_Measures.md` (Home → New Measure).
6. Build the 5 report pages following the visual/filter tables in `dashboards/PowerBI_Dashboard_Design.md` §2.
7. Save as `Mortgage_Loan_Analytics.pbix` in `dashboards/` and export each page as PNG into `dashboards/screenshots/` for the placeholders below.

> This repository ships the full **design specification, ETL code, and DAX
> library** rather than a compiled `.pbix` binary, so the build steps above
> are transparent and reviewable file-by-file (a `.pbix` is a proprietary
> binary format that doesn't diff or review well in Git). Building it in
> Power BI Desktop from these docs takes roughly 45–60 minutes.

### Dashboard Screenshots
*(Placeholders — replace with real exports from Power BI Desktop after building the report, saved into `dashboards/screenshots/`)*

| Page | Screenshot |
|---|---|
| 1. Executive Overview | `dashboards/screenshots/01_executive_overview.png` |
| 2. Loan Application Analysis | `dashboards/screenshots/02_loan_application_analysis.png` |
| 3. Customer Analytics | `dashboards/screenshots/03_customer_analytics.png` |
| 4. Risk and Fraud Monitoring | `dashboards/screenshots/04_risk_fraud_monitoring.png` |
| 5. Operational Efficiency | `dashboards/screenshots/05_operational_efficiency.png` |

## 💡 Business Insights

Full detail in `reports/Business_Insights.md`; headline findings the
dashboard is designed to surface at a glance:

| KPI | Value |
|---|---|
| Total Applications | 45,000 |
| Approval Rate | 22.2% |
| Rejection Rate | 39.1% |
| Pending (Document Verification + Underwriting Review) | 49.8% |
| Average Processing Days | 16.5 days |
| Average Loan Amount | $9,583 |

- **Credit risk is a weak approval driver in this data** — approval rate is nearly flat (20–23%) across Excellent/Good/Fair/Poor risk bands, which is worth a governance review rather than taken at face value.
- **Approval rate falls as income rises** (40.4% for Low income → 9.3% for Very High), most likely because higher earners request proportionally larger loans (higher Loan-to-Income ratio) — see Page 2 (Loan Application Analysis) for the LTI-segmented view.
- **Loan type matters a lot**: Debt Consolidation (30.3%) and Medical (27.8%) approve at roughly double the rate of Venture loans (14.4%).
- **Channel is not a processing-speed lever**: Branch, Mobile App, and Website all average ~16.5 days — efficiency initiatives should target stage-level bottlenecks (Document Verification / Underwriting Review, ~50% of the pipeline), not channel migration.
- **Fraud monitoring is a proxy in the BI layer**: Page 4 uses a rule-based + statistical fraud flag computed natively in Power Query; the project's Python module (`src/fraud_detection.py`) additionally layers an Isolation Forest ML score not reproduced here (see the methodology note in `PowerBI_Dashboard_Design.md`).

## Future Improvements
- Incorporate real Customer_ID and geographic data for true (non-proxy) customer-level RFM and regional analysis
- Add debt-to-income and additional underwriting variables to explain the flat credit-risk/approval relationship
- Automate the Power BI refresh pipeline from the star schema
- Deploy fraud scoring as a real-time API
- Publish the finished `.pbix` to a Power BI Workspace and embed/link it here once built
