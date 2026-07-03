# Data Dictionary

## Source File
`data/processed/cleaned_mortgage_dataset.xlsx` — 45,000 rows × 27 columns. 0 duplicate rows, 0 duplicate `Application_ID` values, 7 cells with missing values (in `Customer_Age_Group`).

## Raw Columns

| Column | Type | Business Meaning |
|---|---|---|
| Application_ID | string | Unique identifier of a mortgage loan application |
| Customer_Age | int | Applicant age (note: max value 144 is a data-quality outlier — see EDA) |
| Customer_Gender | string | male / female |
| Customer_Education | string | High School, Associate, Bachelor, Master, Doctorate |
| Annual_Income | int | Applicant's annual income (USD) |
| Employment_Experience | int | Years of employment experience |
| Home_Ownership | string | RENT, OWN, MORTGAGE, OTHER |
| Loan_Amount | int | Requested loan amount (USD) |
| Loan_Type | string | PERSONAL, EDUCATION, MEDICAL, VENTURE, HOMEIMPROVEMENT, DEBTCONSOLIDATION |
| Interest_Rate | float | Interest rate (%) offered/applied |
| Loan_to_Income_Ratio | float | Loan_Amount / Annual_Income |
| Credit_History_Length | int | Years of recorded credit history |
| Credit_Score | int | Applicant credit score (390–850) |
| Previous_Loan_Defaults | string | Yes / No — history of prior default |
| Approval_Status | int | 1 = Approved, 0 = Not approved |
| Application_Date | date | Date the application was submitted |
| Verification_Date | date | Date document verification completed |
| Approval_Date | date | Date a final decision was made |
| Processing_Days | int | Days elapsed Application → Decision |
| Application_Platform | string | Branch, Mobile App, Website |
| Application_Stage | string | Approved, Rejected, Underwriting Review, Document Verification |
| Application_Month | string | YYYY-MM application period |
| Processing_Duration_Category | string | Fast, Normal, Delayed, Very Delayed |
| Income_Category | string | Low, Medium, High, Very High |
| Credit_Risk_Category | string | Poor, Fair, Good, Excellent |
| Loan_Size_Category | string | Small, Medium, Large, Very Large |
| Customer_Age_Group | string | Young, Adult, Middle Age, Senior (7 nulls) |

## Star Schema Mapping

- **Fact_Loan_Application**: one row per `Application_ID`; numeric measures (`Processing_Days`, `Approval_Status`, `Fraud_Flag`) and foreign keys to all dimensions.
- **Dim_Customer**: demographic + financial profile (age, gender, education, income, employment experience, home ownership, default history).
- **Dim_Loan**: loan characteristics (type, amount, rate, LTI ratio, credit score/history, risk category).
- **Dim_Date**: calendar dimension generated from min/max of `Application_Date`/`Verification_Date`/`Approval_Date` (2025-01-01 to 2025-12-31).
- **Dim_Employment**: employment experience banded.
- **Dim_Channel**: `Application_Platform`.
- **Dim_Property**: placeholder dimension (no explicit property attributes in source data; reserved for future enrichment, e.g. HOMEIMPROVEMENT loan flag).
- **Dim_Location**: placeholder dimension (no regional/geographic column exists in the source data; included for star-schema completeness and future enrichment).

## Known Data Quality Notes
- `Customer_Age` contains an implausible max of 144 → outlier, flagged in EDA/fraud rules.
- 7 missing values located in `Customer_Age_Group`.
- No duplicate records.
- `Dim_Property` and `Dim_Location` have no source attributes; they exist as schema placeholders only and are not populated with real business detail.
