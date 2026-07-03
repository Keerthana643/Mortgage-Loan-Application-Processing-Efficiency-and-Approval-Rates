# DAX Measures
### Mortgage Loan Application Processing Efficiency and Approval Rates

All measures below assume the star schema and relationships defined in
`PowerBI_Dashboard_Design.md` (single active relationship
`Fact_Loan_Application[Application_Date_Key] → Dim_Date[Date_Key]`, two
inactive date relationships for Verification/Approval).

Create a dedicated measures table for organization: Model View → Enter Data →
name it `_Measures` (one empty column, no rows loaded) → add every measure
below to it via the Home → New Measure button while `_Measures` is selected.

---

## 1. Core Requested Measures

### Total Applications
```dax
Total Applications = COUNTROWS(Fact_Loan_Application)
```

### Approved Applications
```dax
Approved Applications =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Approval_Status] = 1
)
```

### Rejected Applications
```dax
Rejected Applications =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Approval_Status] = 0,
    Fact_Loan_Application[Application_Stage] = "Rejected"
)
```
> `Approval_Status = 0` also includes in-progress applications (Document
> Verification / Underwriting Review). Filtering to `Application_Stage =
> "Rejected"` isolates true rejections — see **Pending Applications** below
> for the remainder. This distinction matters: `Approved + Rejected +
> Pending` reconciles to `Total Applications`, `Approved + (0-count)` alone does not.

### Approval Rate %
```dax
Approval Rate % =
DIVIDE([Approved Applications], [Total Applications], 0)
```

### Rejection Rate %
```dax
Rejection Rate % =
DIVIDE([Rejected Applications], [Total Applications], 0)
```

### Average Processing Time
```dax
Average Processing Time =
AVERAGE(Fact_Loan_Application[Processing_Days])
```

### Average Loan Amount
```dax
Average Loan Amount =
AVERAGE(Dim_Loan[Loan_Amount])
```
> Averaged from `Dim_Loan` rather than a fact-table column since `Loan_Amount`
> lives on the loan dimension in this model — DAX auto-relates it through the
> active `Loan_Key` relationship, so this still respects fact-table filter
> context (page/slicer selections) correctly.

### Total Loan Value
```dax
Total Loan Value =
SUMX(
    Fact_Loan_Application,
    RELATED(Dim_Loan[Loan_Amount])
)
```

### Customer Conversion Rate
```dax
Customer Conversion Rate =
DIVIDE([Approved Applications], [Total Applications], 0)
```
> Defined as the share of applicants who convert into funded customers
> (identical formula to Approval Rate %, but framed for the Customer
> Analytics page as an acquisition-funnel KPI, not a loan-portfolio KPI).
> For a stage-progression view instead of an end-to-end view, use:
```dax
Stage Conversion Rate (Verification to Approval) =
VAR ReachedVerification =
    CALCULATE([Total Applications], Fact_Loan_Application[Application_Stage] <> BLANK())
RETURN
    DIVIDE([Approved Applications], ReachedVerification, 0)
```

### Fraud Count
```dax
Fraud Count =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Fraud_Flag] = 1
)
```

---

## 2. Supporting Measures — Page 1 (Executive Overview)

```dax
Pending Applications =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Application_Stage] IN {"Document Verification", "Underwriting Review"}
)

Pending Rate % = DIVIDE([Pending Applications], [Total Applications], 0)

MoM Application Growth % =
VAR CurrentMonth = [Total Applications]
VAR PreviousMonth =
    CALCULATE(
        [Total Applications],
        DATEADD(Dim_Date[Full_Date], -1, MONTH)
    )
RETURN
    DIVIDE(CurrentMonth - PreviousMonth, PreviousMonth, 0)
```

---

## 3. Supporting Measures — Page 2 (Loan Application Analysis)

```dax
Average Interest Rate =
AVERAGE(Dim_Loan[Interest_Rate])

Average Loan-to-Income Ratio =
AVERAGE(Dim_Loan[Loan_to_Income_Ratio])

Average Credit Score =
AVERAGE(Dim_Loan[Credit_Score])

Approval Rate by Credit Risk =
CALCULATE([Approval Rate %], ALLSELECTED(Dim_Loan[Credit_Risk_Category]))
-- placed on Credit_Risk_Category axis, used to compare each bar's rate
-- against the overall selected filter context

High LTI Application Count =
CALCULATE(
    [Total Applications],
    Dim_Loan[Loan_to_Income_Ratio] > 0.5
)
```

---

## 4. Supporting Measures — Page 3 (Customer Analytics)

```dax
Average Customer Age =
AVERAGE(Dim_Customer[Customer_Age])

Average Annual Income =
AVERAGE(Dim_Customer[Annual_Income])

Repeat Default History Count =
CALCULATE(
    [Total Applications],
    Dim_Customer[Previous_Loan_Defaults] = "Yes"
)

Repeat Default Rate % =
DIVIDE([Repeat Default History Count], [Total Applications], 0)

High Value Customer Count =
CALCULATE(
    [Total Applications],
    Dim_Customer[Income_Category] = "Very High",
    Dim_Loan[Loan_Size_Category] IN {"Large", "Very Large"}
)

High Value Customer Loan Value =
CALCULATE(
    [Total Loan Value],
    Dim_Customer[Income_Category] = "Very High",
    Dim_Loan[Loan_Size_Category] IN {"Large", "Very Large"}
)
```

---

## 5. Supporting Measures — Page 4 (Risk and Fraud Monitoring)

```dax
Fraud Rate % =
DIVIDE([Fraud Count], [Total Applications], 0)

Average Anomaly Score =
AVERAGE(Fact_Loan_Application[Anomaly_Score])

High Risk Pending Review =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Fraud_Flag] = 1,
    Fact_Loan_Application[Application_Stage] IN {"Document Verification", "Underwriting Review"}
)

Fraud Rate by Loan Type =
CALCULATE([Fraud Rate %], ALLSELECTED(Dim_Loan[Loan_Type]))
```

---

## 6. Supporting Measures — Page 5 (Operational Efficiency)

```dax
Fast Tracked Applications =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Processing_Duration_Category] = "Fast"
)

Fast Tracked % = DIVIDE([Fast Tracked Applications], [Total Applications], 0)

Delayed Applications =
CALCULATE(
    [Total Applications],
    Fact_Loan_Application[Processing_Duration_Category] IN {"Delayed", "Very Delayed"}
)

Delayed % = DIVIDE([Delayed Applications], [Total Applications], 0)

-- Uses the inactive Verification_Date_Key relationship to measure
-- submission-to-verification lag specifically
Average Days to Verification =
CALCULATE(
    AVERAGEX(
        Fact_Loan_Application,
        DATEDIFF(
            RELATED(Dim_Date[Full_Date]),
            LOOKUPVALUE(Dim_Date[Full_Date], Dim_Date[Date_Key], Fact_Loan_Application[Verification_Date_Key]),
            DAY
        )
    ),
    USERELATIONSHIP(Fact_Loan_Application[Verification_Date_Key], Dim_Date[Date_Key])
)

Average Processing Time by Channel =
CALCULATE([Average Processing Time], ALLSELECTED(Dim_Channel[Application_Platform]))
```

---

## 7. Formatting Reference

| Measure pattern | Format string |
|---|---|
| `*Rate %`, `*Rate`, `Approval Rate %` etc. | `0.0%` |
| `Total Loan Value`, `Average Loan Amount`, `*Loan Value` | `$#,##0` |
| `Average Processing Time`, `Average Days to Verification` | `0.0 "days"` |
| `Total Applications`, `Approved Applications`, `Fraud Count`, counts | `#,##0` |

Apply via the measure's **Formatting** pane (Measure Tools → Format) so every
card/axis renders consistently without per-visual overrides.
