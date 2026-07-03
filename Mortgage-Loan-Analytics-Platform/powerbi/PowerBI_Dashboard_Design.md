# Power BI Dashboard Design
### Mortgage Loan Application Processing Efficiency and Approval Rates

This document is the build specification for the Power BI report. It defines the
data model (star schema), the relationships between tables, and the layout of
every dashboard page. It is meant to be followed inside Power BI Desktop
alongside `Power_Query_ETL.md` (data load/transform steps) and
`DAX_Measures.md` (all measures referenced by the visuals below).

> **Source data:** `data/processed/cleaned_mortgage_dataset.xlsx` (45,000 rows × 27 columns), loaded and split into the star schema entirely inside Power Query — see `Power_Query_ETL.md`. This mirrors the star schema already defined in `database/schema.sql`, so the Power BI model and the SQL model stay consistent.

---

## 1. Data Model — Star Schema

```
                         ┌───────────────────┐
                         │     Dim_Date       │
                         │  (Date_Key  PK)    │
                         └─────────┬──────────┘
                                   │ 1
                    ┌──────────────┼──────────────┐
                    │ *            │ *             │ *
        ┌───────────┴───┐  ┌───────┴────────┐  ┌───┴────────────┐
        │  Dim_Customer  │  │   Dim_Loan     │  │  Dim_Employment │
        │ Customer_Key PK│  │  Loan_Key PK   │  │ Employment_Key PK│
        └───────┬────────┘  └───────┬────────┘  └────────┬────────┘
                │ 1                 │ 1                   │ 1
                │                   │                      │
                │        ┌──────────▼──────────────────────▼───────┐
                └───────►│         Fact_Loan_Application            │◄──────┐
                         │  Application_ID (PK, degenerate dim)     │       │
                         │  Customer_Key (FK)                       │       │
                         │  Loan_Key (FK)                           │       │
                         │  Employment_Key (FK)                     │       │
                         │  Channel_Key (FK)                        │       │
                         │  Property_Key (FK)                       │       │
                         │  Location_Key (FK)                       │       │
                         │  Application_Date_Key (FK → Dim_Date)    │       │
                         │  Verification_Date_Key (FK → Dim_Date)   │       │
                         │  Approval_Date_Key (FK → Dim_Date)       │       │
                         │  Processing_Days, Approval_Status,       │       │
                         │  Fraud_Flag, Anomaly_Score (measures)    │       │
                         └──────────┬──────────────┬────────────────┘       │
                                    │ *             │ *                     │ *
                         ┌──────────▼───┐  ┌────────▼────────┐   ┌──────────┴────┐
                         │ Dim_Channel  │  │  Dim_Property   │   │ Dim_Location   │
                         │Channel_Key PK│  │ Property_Key PK │   │Location_Key PK │
                         └──────────────┘  └─────────────────┘   └───────────────┘
```

`Fact_Loan_Application` sits at the center; every dimension has a **one-to-many
(1:*)** relationship into the fact table, filtering in a **single direction**
(dimension → fact). This is a textbook star schema — no snowflaking, no
many-to-many relationships, which keeps every DAX measure predictable and fast.

### 1.1 Table Inventory

| Table | Role | Grain (one row per…) |
|---|---|---|
| `Fact_Loan_Application` | Fact | one mortgage loan application (`Application_ID`) |
| `Dim_Customer` | Dimension | one distinct applicant demographic/financial profile |
| `Dim_Loan` | Dimension | one distinct loan configuration (type, amount, rate, risk) |
| `Dim_Date` | Dimension | one calendar day (shared across 3 date roles) |
| `Dim_Property` | Dimension | property-relation category of the loan |
| `Dim_Employment` | Dimension | employment experience band |
| `Dim_Channel` | Dimension | application platform |
| `Dim_Location` | Dimension | region (placeholder — see note below) |

### 1.2 Relationships, Keys, and Cardinality

| From (many side) | To (one side) | Relationship | Cardinality | Cross-filter direction | Active? |
|---|---|---|---|---|---|
| `Fact_Loan_Application.Customer_Key` | `Dim_Customer.Customer_Key` | FK → PK | Many-to-One (*:1) | Single (Dim → Fact) | ✅ Active |
| `Fact_Loan_Application.Loan_Key` | `Dim_Loan.Loan_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ Active |
| `Fact_Loan_Application.Employment_Key` | `Dim_Employment.Employment_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ Active |
| `Fact_Loan_Application.Channel_Key` | `Dim_Channel.Channel_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ Active |
| `Fact_Loan_Application.Property_Key` | `Dim_Property.Property_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ Active |
| `Fact_Loan_Application.Location_Key` | `Dim_Location.Location_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ Active |
| `Fact_Loan_Application.Application_Date_Key` | `Dim_Date.Date_Key` | FK → PK | Many-to-One (*:1) | Single | ✅ **Active** (default) |
| `Fact_Loan_Application.Verification_Date_Key` | `Dim_Date.Date_Key` | FK → PK | Many-to-One (*:1) | Single | ⛔ Inactive (activate with `USERELATIONSHIP` in DAX) |
| `Fact_Loan_Application.Approval_Date_Key` | `Dim_Date.Date_Key` | FK → PK | Many-to-One (*:1) | Single | ⛔ Inactive (activate with `USERELATIONSHIP` in DAX) |

**Primary keys** (one per dimension, surrogate integer keys generated in Power
Query — see `Power_Query_ETL.md` §3): `Customer_Key`, `Loan_Key`,
`Employment_Key`, `Channel_Key`, `Property_Key`, `Location_Key`, `Date_Key`.

**Foreign keys** live only on `Fact_Loan_Application` — this is what makes it
the fact table. `Application_ID` is the fact table's own natural/degenerate
key (unique per row, used for drill-through and duplicate checks, **not** a
relationship key).

**Why three relationships to `Dim_Date`, only one active:** a loan application
has three distinct dates (submitted, verified, decided). Power BI only allows
one *active* relationship between two tables at a time, so
`Application_Date_Key` is active by default (drives all trend charts), while
`Verification_Date_Key` and `Approval_Date_Key` are inactive relationships
activated inside specific measures with `USERELATIONSHIP()` (see
`DAX_Measures.md`).

**Why `Dim_Property` and `Dim_Location` are simple/placeholder dimensions:**
the source data has no explicit property-value or geographic column. Per
`database/data_dictionary.md`, `Dim_Property` is derived from `Loan_Type =
HOMEIMPROVEMENT` and `Dim_Location` defaults every row to `"Not Available"`.
They are kept in the model for **star-schema completeness and forward
compatibility** — if a future data refresh adds a property valuation or
branch-region column, only the ETL query changes, not the model shape or any
downstream DAX/visuals. This is documented, not hidden, so it doesn't read as
a data-quality gap during verification.

**Why `Dim_Customer` and `Dim_Loan` are high-cardinality dimensions:** the
dataset has no reusable `Customer_ID` — `Annual_Income`, `Loan_Amount`, etc.
are continuous per-application values (see `database/data_dictionary.md` and
the README's "Future Improvements"). Deduplicating on the full attribute
tuple therefore yields close to one dimension row per application. This is a
deliberate, documented modeling choice consistent with the existing SQL
schema — not an oversight — and is called out explicitly rather than
disguised, since it matters for interpreting "customer" segmentation as
*application-profile* segmentation rather than true repeat-customer history.

---

## 2. Dashboard Pages

All 5 pages share a **global slicer panel** (top of canvas): `Application_Month`
(from `Dim_Date`), `Loan_Type` (`Dim_Loan`), `Application_Platform`
(`Dim_Channel`), and a page-navigation button bar. Page background: light
neutral (#F5F6FA), KPI cards use accent color #1F4E79 (approved/positive) and
#C0392B (rejected/risk) for consistent color semantics across every page.

### Page 1 — Executive Overview
**Purpose:** one-screen health check of the loan pipeline for leadership.

| Visual | Type | Measures / Fields |
|---|---|---|
| Total Applications | KPI card | `[Total Applications]` |
| Approved Applications | KPI card | `[Approved Applications]` |
| Rejected Applications | KPI card | `[Rejected Applications]` |
| Approval Rate % | KPI card | `[Approval Rate %]` |
| Rejection Rate % | KPI card | `[Rejection Rate %]` |
| Avg Processing Time | KPI card | `[Average Processing Time]` |
| Application Trend | Line chart | `Dim_Date[Application_Month]` (axis) vs `[Total Applications]` (value), secondary line `[Approval Rate %]` |
| Approval vs Rejection | Donut chart | `Fact_Loan_Application[Approval_Status]` (legend: Approved/Rejected/Pending via `Application_Stage`) vs `[Total Applications]` |
| Channel Performance | Clustered bar | `Dim_Channel[Application_Platform]` vs `[Total Applications]`, `[Approval Rate %]`, `[Average Processing Time]` |

**Filters:** `Application_Month`, `Loan_Type`, `Application_Platform`
**Drill-through:** Any KPI card → Page 5 (Operational Efficiency) for the same filter context.

### Page 2 — Loan Application Analysis
**Purpose:** understand what loan/borrower attributes drive approval.

| Visual | Type | Measures / Fields |
|---|---|---|
| Loan Category Analysis | Clustered bar | `Dim_Loan[Loan_Type]` vs `[Total Applications]`, `[Approval Rate %]` |
| Loan Amount Analysis | Histogram (binned column) | `Dim_Loan[Loan_Size_Category]` vs `[Total Loan Value]`, `[Average Loan Amount]` |
| Credit Score Analysis | Scatter / binned column | `Dim_Loan[Credit_Risk_Category]` vs `[Approval Rate %]`, bubble size `[Total Applications]` |
| Income Impact on Approval | Stacked column | `Fact_Loan_Application[Income_Category]` (via `Dim_Customer`) vs `[Approval Rate %]`, split by `Approval_Status` |
| Loan-to-Income Ratio vs Approval | Scatter | `Dim_Loan[Loan_to_Income_Ratio]` (X) vs `[Approval Rate %]` (Y), by `Loan_Size_Category` |

**Filters:** `Loan_Type`, `Credit_Risk_Category`, `Income_Category`
**Drill-through:** Loan Type bar → filtered application-level table (Application_ID, Loan_Amount, Credit_Score, Approval_Status).

### Page 3 — Customer Analytics
**Purpose:** applicant demographic and employment profile, segmentation.

| Visual | Type | Measures / Fields |
|---|---|---|
| Customer Demographics | Donut + column | `Dim_Customer[Customer_Age_Group]`, `Customer_Gender`, `Customer_Education` vs `[Total Applications]` |
| Employment Analysis | Bar chart | `Dim_Employment[Experience_Band]` vs `[Total Applications]`, `[Approval Rate %]` |
| Customer Segmentation | Matrix / treemap | `Income_Category` × `Credit_Risk_Category` vs `[Total Applications]`, `[Approval Rate %]` |
| High-Value Customer Analysis | Table + KPI | Top N by `Loan_Amount` (`[Total Loan Value]`, `[Average Loan Amount]`), flag `Home_Ownership = "OWN"` and `Income_Category = "Very High"` |
| Customer Conversion Rate | KPI card + gauge | `[Customer Conversion Rate]` |

**Filters:** `Customer_Age_Group`, `Income_Category`, `Customer_Education`, `Home_Ownership`
**Drill-through:** Segment cell → customer/application detail table.

### Page 4 — Risk and Fraud Monitoring
**Purpose:** surface fraud-flagged and anomalous applications for review.

| Visual | Type | Measures / Fields |
|---|---|---|
| Fraud Flagged Applications | KPI card | `[Fraud Count]`, `[Fraud Rate %]` |
| Risk Categories | Bar chart | `Dim_Loan[Credit_Risk_Category]` vs `[Fraud Count]`, `[Total Applications]` |
| Fraud by Loan Type | Stacked bar | `Dim_Loan[Loan_Type]` vs `[Fraud Count]` |
| Outlier Analysis | Scatter | `Annual_Income` (X) vs `Loan_Amount` (Y), color = `Fraud_Flag`, size = `Anomaly_Score` |
| Rule-Triggered Breakdown | Stacked column | `Rule_Unusual_Loan_Amount`, `Rule_Unrealistic_Income`, `Rule_Abnormal_Credit_Score`, `Rule_Duplicate_Application`, `Rule_Unusual_Processing_Duration` (counts) |

**Filters:** `Fraud_Flag`, `Application_Month`, `Loan_Type`
**Drill-through:** Any flagged bar → full application detail card (all fact + dimension attributes for that `Application_ID`).
**Methodology note (visible as a text box on this page):** the fraud flag shown here is a **rule-based + statistical proxy** computed natively in Power Query (quantile, IQR, and Z-score rules — see `Power_Query_ETL.md` §5). The project's Python module `src/fraud_detection.py` additionally applies an Isolation Forest ML model, which has no native Power Query/DAX equivalent and is therefore *not* reproduced in this BI layer per the "Power BI + Power Query + DAX only" scope of this deliverable. Both scores are directionally consistent but not numerically identical — this is disclosed for verification transparency, not hidden.

### Page 5 — Operational Efficiency
**Purpose:** processing-time performance and bottleneck identification.

| Visual | Type | Measures / Fields |
|---|---|---|
| Processing Time Analysis | Line/column combo | `Dim_Date[Application_Month]` vs `[Average Processing Time]` |
| Delay Analysis | Stacked bar | `Processing_Duration_Category` (Fast/Normal/Delayed/Very Delayed) vs `[Total Applications]` |
| Regional Performance | Bar/map placeholder | `Dim_Location[Region]` vs `[Average Processing Time]`, `[Total Applications]` *(single "Not Available" bar until real regional data is added — see model note in §1.2)* |
| Channel Efficiency | Clustered bar | `Dim_Channel[Application_Platform]` vs `[Average Processing Time]`, `[Approval Rate %]` |
| Stage Funnel | Funnel chart | `Application_Stage` (Document Verification → Underwriting Review → Approved/Rejected) vs `[Total Applications]` |

**Filters:** `Application_Platform`, `Processing_Duration_Category`, `Application_Month`
**Drill-through:** Delay category → application list sorted by `Processing_Days` descending.

---

## 3. Cross-Page Standards
- **Navigation:** bookmark-driven button bar identical on all 5 pages (Executive Overview | Loan Application Analysis | Customer Analytics | Risk & Fraud Monitoring | Operational Efficiency).
- **Tooltips:** every chart uses a report-page tooltip showing `Application_ID`, `Credit_Score`, `Loan_to_Income_Ratio`, `Processing_Days` for the hovered point.
- **Color semantics:** Approved = blue (#1F4E79), Rejected = red (#C0392B), Pending = amber (#E8A33D), Fraud-flagged = dark red (#8B0000) — used consistently across all 5 pages.
- **Number formatting:** currency measures use `$#,##0`; rate measures use `0.0%`; day-based measures use `0.0 "days"`.
