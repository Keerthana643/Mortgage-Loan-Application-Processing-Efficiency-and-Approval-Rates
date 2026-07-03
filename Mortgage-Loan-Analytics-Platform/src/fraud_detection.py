"""
fraud_detection.py
Rule-based + statistical + ML (Isolation Forest) fraud/anomaly detection.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest


def rule_based_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Rule_Unusual_Loan_Amount"] = (
        df["Loan_Amount"] > df["Loan_Amount"].quantile(0.99)
    ).astype(int)

    df["Rule_Unrealistic_Income"] = (
        (df["Annual_Income"] > df["Annual_Income"].quantile(0.99))
        | (df["Annual_Income"] < 1000)
    ).astype(int)

    df["Rule_Abnormal_Credit_Score"] = (
        (df["Credit_Score"] < 400) | (df["Credit_Score"] > 850)
    ).astype(int)

    # Duplicate-style applications: same income/age/loan amount combo appearing >1x
    dup_key = (
        df["Customer_Age"].astype(str) + "_" + df["Annual_Income"].astype(str)
        + "_" + df["Loan_Amount"].astype(str)
    )
    df["Rule_Duplicate_Application"] = dup_key.duplicated(keep=False).astype(int)

    df["Rule_Unusual_Processing_Duration"] = (
        (df["Processing_Days"] < 2) | (df["Processing_Days"] > 28)
    ).astype(int)

    df["Rule_Score"] = df[[
        "Rule_Unusual_Loan_Amount", "Rule_Unrealistic_Income",
        "Rule_Abnormal_Credit_Score", "Rule_Duplicate_Application",
        "Rule_Unusual_Processing_Duration",
    ]].sum(axis=1)

    return df


def iqr_outliers(df: pd.DataFrame, cols) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        df[f"{col}_IQR_Outlier"] = ((df[col] < lower) | (df[col] > upper)).astype(int)
    return df


def zscore_outliers(df: pd.DataFrame, cols, threshold: float = 3.0) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        z = (df[col] - df[col].mean()) / df[col].std()
        df[f"{col}_Zscore_Outlier"] = (z.abs() > threshold).astype(int)
    return df


def isolation_forest_flags(df: pd.DataFrame, features, contamination=0.02) -> pd.DataFrame:
    df = df.copy()
    X = df[features].fillna(df[features].median())
    iso = IsolationForest(contamination=contamination, random_state=42)
    df["ISO_Anomaly"] = iso.fit_predict(X)
    df["ISO_Anomaly_Flag"] = (df["ISO_Anomaly"] == -1).astype(int)
    return df


def build_fraud_flag(df: pd.DataFrame) -> pd.DataFrame:
    """Combine rule-based, statistical, and ML signals into a single Fraud_Flag."""
    df = df.copy()
    num_cols = ["Loan_Amount", "Annual_Income", "Credit_Score", "Processing_Days"]

    df = rule_based_flags(df)
    df = iqr_outliers(df, num_cols)
    df = zscore_outliers(df, num_cols)
    df = isolation_forest_flags(df, num_cols)

    iqr_cols = [f"{c}_IQR_Outlier" for c in num_cols]
    z_cols = [f"{c}_Zscore_Outlier" for c in num_cols]

    df["Anomaly_Score"] = (
        df["Rule_Score"]
        + df[iqr_cols].sum(axis=1)
        + df[z_cols].sum(axis=1)
        + df["ISO_Anomaly_Flag"]
    )

    df["Fraud_Flag"] = (df["Anomaly_Score"] >= 3).astype(int)
    return df


if __name__ == "__main__":
    from preprocessing import load_data, clean_data

    df = clean_data(load_data())
    df = build_fraud_flag(df)
    print(df["Fraud_Flag"].value_counts())
    print(f"Fraud rate: {df['Fraud_Flag'].mean():.2%}")
