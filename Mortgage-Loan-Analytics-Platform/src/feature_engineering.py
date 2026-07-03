"""
feature_engineering.py
Derive analytical features used across segmentation, fraud, and KPI modules.
"""
import pandas as pd
import numpy as np


def add_kpi_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Is_Approved"] = (df["Approval_Status"] == 1).astype(int)
    df["Is_Rejected"] = ((df["Approval_Status"] == 0) & (df["Application_Stage"] == "Rejected")).astype(int)
    df["Is_Pending"] = df["Application_Stage"].isin(
        ["Underwriting Review", "Document Verification"]
    ).astype(int)
    return df


def add_employment_band(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    bins = [-1, 2, 5, 10, np.inf]
    labels = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "10+ yrs"]
    df["Experience_Band"] = pd.cut(df["Employment_Experience"], bins=bins, labels=labels)
    return df


def add_rfm_features(df: pd.DataFrame, snapshot_date=None) -> pd.DataFrame:
    """
    RFM adapted for a mortgage-application context:
    Recency  = days since most recent application (per customer/application)
    Frequency = number of applications per customer profile bucket (proxy, since
                 there is no explicit Customer_ID — proxy key built from demographic+
                 financial profile)
    Monetary = total/average requested Loan_Amount
    """
    df = df.copy()
    if snapshot_date is None:
        snapshot_date = df["Application_Date"].max() + pd.Timedelta(days=1)

    # Proxy customer key (no Customer_ID column exists in source data)
    df["Customer_Proxy_Key"] = (
        df["Customer_Age"].astype(str)
        + "_" + df["Customer_Gender"].astype(str)
        + "_" + df["Annual_Income"].astype(str)
        + "_" + df["Employment_Experience"].astype(str)
    )

    rfm = df.groupby("Customer_Proxy_Key").agg(
        Recency=("Application_Date", lambda x: (snapshot_date - x.max()).days),
        Frequency=("Application_ID", "count"),
        Monetary=("Loan_Amount", "sum"),
    ).reset_index()

    return rfm


def add_credit_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["High_LTI_Flag"] = (df["Loan_to_Income_Ratio"] > df["Loan_to_Income_Ratio"].quantile(0.95)).astype(int)
    df["Low_Credit_Flag"] = (df["Credit_Score"] < 580).astype(int)
    return df


if __name__ == "__main__":
    from preprocessing import load_data, clean_data

    df = clean_data(load_data())
    df = add_kpi_features(df)
    df = add_employment_band(df)
    df = add_credit_features(df)
    rfm = add_rfm_features(df)
    print(df.head())
    print(rfm.head())
