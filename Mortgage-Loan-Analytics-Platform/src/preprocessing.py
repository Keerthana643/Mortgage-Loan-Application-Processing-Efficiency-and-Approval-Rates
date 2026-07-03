"""
preprocessing.py
Load, validate, and clean the mortgage loan dataset.
"""
import pandas as pd
import numpy as np

RAW_PATH = "data/processed/cleaned_mortgage_dataset.xlsx"


def load_data(path: str = RAW_PATH) -> pd.DataFrame:
    df = pd.read_excel(path)
    return df


def validate_data(df: pd.DataFrame) -> dict:
    """Return a data-quality report."""
    report = {
        "n_rows": len(df),
        "n_cols": df.shape[1],
        "missing_values": df.isnull().sum().to_dict(),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_application_ids": int(df.duplicated(subset=["Application_ID"]).sum()),
        "age_outliers_gt_100": int((df["Customer_Age"] > 100).sum()),
        "dtypes": df.dtypes.astype(str).to_dict(),
    }
    return report


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Apply light cleaning on top of the already-cleaned source file."""
    df = df.copy()

    # Fix implausible ages (cap at 100; treat as data-entry errors)
    df.loc[df["Customer_Age"] > 100, "Customer_Age"] = np.nan

    # Fill missing Customer_Age_Group using Customer_Age bands where possible
    def age_group(age):
        if pd.isna(age):
            return "Unknown"
        if age < 25:
            return "Young"
        if age < 40:
            return "Adult"
        if age < 60:
            return "Middle Age"
        return "Senior"

    mask = df["Customer_Age_Group"].isnull()
    df.loc[mask, "Customer_Age_Group"] = df.loc[mask, "Customer_Age"].apply(age_group)

    # Ensure date columns are datetime
    for col in ["Application_Date", "Verification_Date", "Approval_Date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    return df


def add_date_keys(df: pd.DataFrame) -> pd.DataFrame:
    """Generate integer date keys (YYYYMMDD) for the Dim_Date join."""
    df = df.copy()
    for col, key_name in [
        ("Application_Date", "Application_Date_Key"),
        ("Verification_Date", "Verification_Date_Key"),
        ("Approval_Date", "Approval_Date_Key"),
    ]:
        df[key_name] = df[col].dt.strftime("%Y%m%d").astype("Int64")
    return df


def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    """Build a calendar Dim_Date table spanning all dates present in the fact data."""
    all_dates = pd.concat(
        [df["Application_Date"], df["Verification_Date"], df["Approval_Date"]]
    ).dropna().unique()
    dim_date = pd.DataFrame({"Full_Date": pd.to_datetime(all_dates)}).sort_values("Full_Date")
    dim_date["Date_Key"] = dim_date["Full_Date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["Day"] = dim_date["Full_Date"].dt.day
    dim_date["Month"] = dim_date["Full_Date"].dt.month
    dim_date["Month_Name"] = dim_date["Full_Date"].dt.strftime("%B")
    dim_date["Quarter"] = dim_date["Full_Date"].dt.quarter
    dim_date["Year"] = dim_date["Full_Date"].dt.year
    dim_date["Application_Month"] = dim_date["Full_Date"].dt.strftime("%Y-%m")
    return dim_date.reset_index(drop=True)


if __name__ == "__main__":
    df = load_data()
    report = validate_data(df)
    print(report)
    clean = clean_data(df)
    clean = add_date_keys(clean)
    dim_date = build_dim_date(clean)
    print(f"Dim_Date rows: {len(dim_date)}")
