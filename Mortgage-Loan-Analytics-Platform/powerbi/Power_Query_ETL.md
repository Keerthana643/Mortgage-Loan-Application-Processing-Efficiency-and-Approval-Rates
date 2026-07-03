# Power Query ETL Documentation
### Mortgage Loan Application Processing Efficiency and Approval Rates

This document specifies every Power Query step used to turn the flat source
file into the star schema defined in `PowerBI_Dashboard_Design.md` (and
mirrored in `database/schema.sql`). Build order: **Staging query first**,
then the 7 dimension queries (referencing Staging), then the Fact query
(referencing Staging + merging in every dimension key).

**Source file:** `data/processed/cleaned_mortgage_dataset.xlsx`, sheet `Sheet1`, 45,000 rows × 27 columns.
**Query mode:** `Import` (dataset is static/batch-refreshed, not streaming).

---

## 1. Data Loading

**Power BI Desktop:** Home → Get Data → Excel Workbook → select
`cleaned_mortgage_dataset.xlsx` → select `Sheet1` → Transform Data (opens Power Query Editor).

Rename this first query to **`Staging_LoanApplications`**. It is *not* loaded
to the report directly (right-click → uncheck "Enable load") — it only feeds
the dimension/fact queries below, keeping the model clean.

```m
let
    Source = Excel.Workbook(File.Contents("cleaned_mortgage_dataset.xlsx"), null, true),
    Sheet1_Sheet = Source{[Item="Sheet1",Kind="Sheet"]}[Data],
    PromotedHeaders = Table.PromoteHeaders(Sheet1_Sheet, [PromoteAllScalars=true])
in
    PromotedHeaders
```

---

## 2. Cleaning & Column Transformations

Applied inside `Staging_LoanApplications`, immediately after `PromotedHeaders`.

### 2.1 Type enforcement
```m
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"Application_ID", type text},
        {"Customer_Age", Int64.Type},
        {"Customer_Gender", type text},
        {"Customer_Education", type text},
        {"Annual_Income", Int64.Type},
        {"Employment_Experience", Int64.Type},
        {"Home_Ownership", type text},
        {"Loan_Amount", Int64.Type},
        {"Loan_Type", type text},
        {"Interest_Rate", type number},
        {"Loan_to_Income_Ratio", type number},
        {"Credit_History_Length", Int64.Type},
        {"Credit_Score", Int64.Type},
        {"Previous_Loan_Defaults", type text},
        {"Approval_Status", Int64.Type},
        {"Application_Date", type date},
        {"Verification_Date", type date},
        {"Approval_Date", type date},
        {"Processing_Days", Int64.Type},
        {"Application_Platform", type text},
        {"Application_Stage", type text},
        {"Application_Month", type text},
        {"Processing_Duration_Category", type text},
        {"Income_Category", type text},
        {"Credit_Risk_Category", type text},
        {"Loan_Size_Category", type text},
        {"Customer_Age_Group", type text}
    })
```

### 2.2 Text cleanup
Trim/clean every text column and standardize casing on category fields so
slicers don't show duplicate-looking values (`"branch"` vs `"Branch"`):
```m
    TrimmedText = Table.TransformColumns(ChangedTypes, {
        {"Customer_Gender", Text.Proper, type text},
        {"Home_Ownership", Text.Upper, type text},
        {"Loan_Type", Text.Upper, type text},
        {"Application_Platform", Text.Proper, type text},
        {"Application_Stage", Text.Proper, type text}
    })
```

### 2.3 Handling missing values
Per `database/data_dictionary.md`, the only known nulls are 7 rows in
`Customer_Age_Group`. Rather than dropping rows (which would silently shrink
the fact table), impute from `Customer_Age` using the same banding logic the
non-null rows already follow:
```m
    FilledAgeGroup = Table.ReplaceValue(TrimmedText, each [Customer_Age_Group], each
        if [Customer_Age_Group] <> null then [Customer_Age_Group]
        else if [Customer_Age] = null then "Unknown"
        else if [Customer_Age] < 25 then "Young"
        else if [Customer_Age] < 40 then "Adult"
        else if [Customer_Age] < 60 then "Middle Age"
        else "Senior",
        Replacer.ReplaceValue, {"Customer_Age_Group"})
```

### 2.4 Outlier correction (`Customer_Age` max = 144)
`database/data_dictionary.md` flags a known data-quality outlier. Cap rather
than delete, so the row (and its loan/approval data) is preserved for every
other analysis:
```m
    CappedAge = Table.TransformColumns(FilledAgeGroup, {
        {"Customer_Age", each if _ > 100 then 100 else _, Int64.Type}
    })
```

### 2.5 Duplicate check
No duplicates are expected (confirmed in `data_dictionary.md`), but the ETL
enforces it defensively so a future data refresh can't silently introduce
one:
```m
    Deduplicated = Table.Distinct(CappedAge, {"Application_ID"})
```

---

## 3. Feature Creation (Surrogate Keys & Derived Columns)

Still inside `Staging_LoanApplications`, add the columns needed to build
dimension surrogate keys and the fraud proxy.

### 3.1 Employment experience band (feeds `Dim_Employment`)
```m
    AddExperienceBand = Table.AddColumn(Deduplicated, "Experience_Band", each
        if [Employment_Experience] <= 2 then "0-2 years"
        else if [Employment_Experience] <= 5 then "3-5 years"
        else if [Employment_Experience] <= 10 then "6-10 years"
        else "10+ years", type text)
```

### 3.2 Property-related flag (feeds `Dim_Property`)
```m
    AddPropertyFlag = Table.AddColumn(AddExperienceBand, "Property_Related_Loan", each
        if [Loan_Type] = "HOMEIMPROVEMENT" then "Home Improvement Related"
        else "Not Property Related", type text)
```

### 3.3 Region placeholder (feeds `Dim_Location`)
Documented, honest placeholder — no geographic column exists in the source
(see `database/data_dictionary.md`):
```m
    AddRegion = Table.AddColumn(AddPropertyFlag, "Region", each "Not Available", type text)
```

### 3.4 Date keys (feeds `Dim_Date` relationships — 3 date roles per row)
```m
    AddDateKeys = Table.AddColumn(
        Table.AddColumn(
            Table.AddColumn(AddRegion, "Application_Date_Key", each Date.Year([Application_Date])*10000 + Date.Month([Application_Date])*100 + Date.Day([Application_Date]), Int64.Type),
            "Verification_Date_Key", each if [Verification_Date] = null then null else Date.Year([Verification_Date])*10000 + Date.Month([Verification_Date])*100 + Date.Day([Verification_Date]), Int64.Type),
        "Approval_Date_Key", each if [Approval_Date] = null then null else Date.Year([Approval_Date])*10000 + Date.Month([Approval_Date])*100 + Date.Day([Approval_Date]), Int64.Type)
```

### 3.5 Fraud proxy — rule-based + statistical (feeds `Fact_Loan_Application`)
Replicates the **rule-based and IQR/Z-score** portions of
`src/fraud_detection.py` natively in M (the Isolation Forest ML component has
no Power Query equivalent and is intentionally not reproduced here — see the
methodology note in `PowerBI_Dashboard_Design.md` §2, Page 4).

First compute the quantile/IQR/mean/stdev thresholds as **query-level
constants** (Home → New Source → Blank Query, name each e.g. `P99_LoanAmount`):
```m
// P99_LoanAmount
let Source = List.Percentile(Staging_LoanApplications[Loan_Amount], 0.99) in Source

// P99_Income
let Source = List.Percentile(Staging_LoanApplications[Annual_Income], 0.99) in Source

// IQR bounds example (Loan_Amount) — repeat pattern for Annual_Income, Credit_Score, Processing_Days
// Q1_LoanAmount / Q3_LoanAmount as blank queries, then:
// LowerBound = Q1_LoanAmount - 1.5*(Q3_LoanAmount - Q1_LoanAmount)
// UpperBound = Q3_LoanAmount + 1.5*(Q3_LoanAmount - Q1_LoanAmount)
```

Then add the rule columns back in `Staging_LoanApplications` (referencing the
constants above):
```m
    AddRules = Table.AddColumn(AddDateKeys, "Rule_Unusual_Loan_Amount", each
        if [Loan_Amount] > P99_LoanAmount then 1 else 0, Int64.Type),

    AddRule2 = Table.AddColumn(AddRules, "Rule_Unrealistic_Income", each
        if [Annual_Income] > P99_Income or [Annual_Income] < 1000 then 1 else 0, Int64.Type),

    AddRule3 = Table.AddColumn(AddRule2, "Rule_Abnormal_Credit_Score", each
        if [Credit_Score] < 400 or [Credit_Score] > 850 then 1 else 0, Int64.Type),

    AddRule4 = Table.AddColumn(AddRule3, "Rule_Unusual_Processing_Duration", each
        if [Processing_Days] < 2 or [Processing_Days] > 28 then 1 else 0, Int64.Type),

    AddRuleScore = Table.AddColumn(AddRule4, "Rule_Score", each
        [Rule_Unusual_Loan_Amount] + [Rule_Unrealistic_Income] + [Rule_Abnormal_Credit_Score] + [Rule_Unusual_Processing_Duration], Int64.Type),

    AddFraudFlag = Table.AddColumn(AddRuleScore, "Fraud_Flag", each
        if [Rule_Score] >= 2 then 1 else 0, Int64.Type)
in
    AddFraudFlag
```

> **Duplicate-application rule** (`Rule_Duplicate_Application` in the Python
> module — same Age/Income/Loan_Amount combo appearing more than once) is
> intentionally **omitted** from the Power Query proxy: it requires a
> group-by-count join back to the full table, which is expensive to
> re-evaluate on every refresh inside a single flattening query. If needed,
> add it as a separate reference query: `Table.Group` on
> `{Customer_Age, Annual_Income, Loan_Amount}` with a row count, then merge
> `Count > 1` back into `Staging_LoanApplications`.

`Anomaly_Score` (used on the Risk & Fraud page) = `Rule_Score` carried through
unchanged to the fact table — a simpler, fully-M-native substitute for the
Python module's combined rule+IQR+Z-score+ISO score.

---

## 4. Dimension Table Queries

Each dimension query **references** `Staging_LoanApplications` (right-click →
Reference, *not* Duplicate, so upstream cleaning only happens once), keeps
only its natural-key columns, deduplicates, and adds a surrogate key.

### 4.1 `Dim_Customer`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {
        "Customer_Age", "Customer_Age_Group", "Customer_Gender", "Customer_Education",
        "Annual_Income", "Income_Category", "Employment_Experience", "Home_Ownership",
        "Previous_Loan_Defaults"
    }),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Customer_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Customer_Key"} & List.RemoveItems(Table.ColumnNames(Indexed), {"Customer_Key"}))
in
    Reordered
```

### 4.2 `Dim_Loan`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {
        "Loan_Type", "Loan_Amount", "Loan_Size_Category", "Interest_Rate",
        "Loan_to_Income_Ratio", "Credit_History_Length", "Credit_Score", "Credit_Risk_Category"
    }),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Loan_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Loan_Key"} & List.RemoveItems(Table.ColumnNames(Indexed), {"Loan_Key"}))
in
    Reordered
```

### 4.3 `Dim_Employment`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {"Employment_Experience", "Experience_Band"}),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Employment_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Employment_Key", "Employment_Experience", "Experience_Band"})
in
    Reordered
```

### 4.4 `Dim_Channel`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {"Application_Platform"}),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Channel_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Channel_Key", "Application_Platform"})
in
    Reordered
```

### 4.5 `Dim_Property`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {"Property_Related_Loan"}),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Property_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Property_Key", "Property_Related_Loan"})
in
    Reordered
```

### 4.6 `Dim_Location`
```m
let
    Source = Staging_LoanApplications,
    Selected = Table.SelectColumns(Source, {"Region"}),
    Distinct = Table.Distinct(Selected),
    Indexed = Table.AddIndexColumn(Distinct, "Location_Key", 1, 1, Int64.Type),
    Reordered = Table.ReorderColumns(Indexed, {"Location_Key", "Region"})
in
    Reordered
```

### 4.7 `Dim_Date`
Generated independently (not from Staging) so it covers every calendar day in
range, not just days that have an application — required for continuous
trend lines with no gaps:
```m
let
    StartDate = #date(2025, 1, 1),
    EndDate = #date(2025, 12, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    ToTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"Full_Date"}),
    ChangedType = Table.TransformColumnTypes(ToTable, {{"Full_Date", type date}}),
    AddDateKey = Table.AddColumn(ChangedType, "Date_Key", each Date.Year([Full_Date])*10000 + Date.Month([Full_Date])*100 + Date.Day([Full_Date]), Int64.Type),
    AddDay = Table.AddColumn(AddDateKey, "Day", each Date.Day([Full_Date]), Int64.Type),
    AddMonth = Table.AddColumn(AddDay, "Month", each Date.Month([Full_Date]), Int64.Type),
    AddMonthName = Table.AddColumn(AddMonth, "Month_Name", each Date.MonthName([Full_Date]), type text),
    AddQuarter = Table.AddColumn(AddMonthName, "Quarter", each Date.QuarterOfYear([Full_Date]), Int64.Type),
    AddYear = Table.AddColumn(AddQuarter, "Year", each Date.Year([Full_Date]), Int64.Type),
    AddAppMonth = Table.AddColumn(AddYear, "Application_Month", each Date.ToText([Full_Date], "yyyy-MM"), type text),
    Reordered = Table.ReorderColumns(AddAppMonth, {"Date_Key", "Full_Date", "Day", "Month", "Month_Name", "Quarter", "Year", "Application_Month"})
in
    Reordered
```

---

## 5. Fact Table Query — `Fact_Loan_Application`

References `Staging_LoanApplications`, then merges each dimension query back
in (Left Outer Join on the natural key columns) purely to **pull back the
surrogate key**, and finally drops every non-key descriptive column (those
now live only in the dimensions):

```m
let
    Source = Staging_LoanApplications,

    MergeCustomer = Table.NestedJoin(Source, {"Customer_Age","Customer_Age_Group","Customer_Gender","Customer_Education","Annual_Income","Income_Category","Employment_Experience","Home_Ownership","Previous_Loan_Defaults"},
        Dim_Customer, {"Customer_Age","Customer_Age_Group","Customer_Gender","Customer_Education","Annual_Income","Income_Category","Employment_Experience","Home_Ownership","Previous_Loan_Defaults"}, "DimCustomer", JoinKind.LeftOuter),
    ExpandCustomer = Table.ExpandTableColumn(MergeCustomer, "DimCustomer", {"Customer_Key"}),

    MergeLoan = Table.NestedJoin(ExpandCustomer, {"Loan_Type","Loan_Amount","Loan_Size_Category","Interest_Rate","Loan_to_Income_Ratio","Credit_History_Length","Credit_Score","Credit_Risk_Category"},
        Dim_Loan, {"Loan_Type","Loan_Amount","Loan_Size_Category","Interest_Rate","Loan_to_Income_Ratio","Credit_History_Length","Credit_Score","Credit_Risk_Category"}, "DimLoan", JoinKind.LeftOuter),
    ExpandLoan = Table.ExpandTableColumn(MergeLoan, "DimLoan", {"Loan_Key"}),

    MergeEmployment = Table.NestedJoin(ExpandLoan, {"Employment_Experience","Experience_Band"},
        Dim_Employment, {"Employment_Experience","Experience_Band"}, "DimEmployment", JoinKind.LeftOuter),
    ExpandEmployment = Table.ExpandTableColumn(MergeEmployment, "DimEmployment", {"Employment_Key"}),

    MergeChannel = Table.NestedJoin(ExpandEmployment, {"Application_Platform"},
        Dim_Channel, {"Application_Platform"}, "DimChannel", JoinKind.LeftOuter),
    ExpandChannel = Table.ExpandTableColumn(MergeChannel, "DimChannel", {"Channel_Key"}),

    MergeProperty = Table.NestedJoin(ExpandChannel, {"Property_Related_Loan"},
        Dim_Property, {"Property_Related_Loan"}, "DimProperty", JoinKind.LeftOuter),
    ExpandProperty = Table.ExpandTableColumn(MergeProperty, "DimProperty", {"Property_Key"}),

    MergeLocation = Table.NestedJoin(ExpandProperty, {"Region"},
        Dim_Location, {"Region"}, "DimLocation", JoinKind.LeftOuter),
    ExpandLocation = Table.ExpandTableColumn(MergeLocation, "DimLocation", {"Location_Key"}),

    SelectFactColumns = Table.SelectColumns(ExpandLocation, {
        "Application_ID", "Customer_Key", "Loan_Key", "Employment_Key", "Channel_Key",
        "Property_Key", "Location_Key", "Application_Date_Key", "Verification_Date_Key",
        "Approval_Date_Key", "Processing_Days", "Processing_Duration_Category",
        "Application_Stage", "Approval_Status", "Fraud_Flag", "Rule_Score"
    }),

    RenamedAnomaly = Table.RenameColumns(SelectFactColumns, {{"Rule_Score", "Anomaly_Score"}})
in
    RenamedAnomaly
```

**Result:** `Fact_Loan_Application` has 45,000 rows and exactly the FK/measure
columns defined in `database/schema.sql`, with all descriptive attributes
normalized out into the 7 dimension tables.

---

## 6. Load Configuration

| Query | Load to report? | Notes |
|---|---|---|
| `Staging_LoanApplications` | ❌ No (Reference only) | Disable load — intermediate step |
| `P99_LoanAmount`, `P99_Income`, etc. | ❌ No | Blank queries used only as constants |
| `Dim_Customer` … `Dim_Location` | ✅ Yes | Mark each as a **Date table** only for `Dim_Date` (Modeling → Mark as Date Table → `Full_Date`) |
| `Fact_Loan_Application` | ✅ Yes | Set Storage Mode = Import |

After loading, build the relationships listed in
`PowerBI_Dashboard_Design.md` §1.2 in Model View, then proceed to
`DAX_Measures.md`.
