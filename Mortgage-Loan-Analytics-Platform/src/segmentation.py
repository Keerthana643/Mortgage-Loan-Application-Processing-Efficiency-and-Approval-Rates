"""
segmentation.py
RFM-based customer segmentation using K-Means clustering.
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score


def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    rfm = rfm.copy()
    rfm["R_Score"] = pd.qcut(rfm["Recency"], 4, labels=[4, 3, 2, 1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"], 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["RFM_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
    return rfm


def kmeans_segment(rfm: pd.DataFrame, k_range=range(2, 7)):
    features = rfm[["Recency", "Frequency", "Monetary"]]
    scaled = StandardScaler().fit_transform(features)

    scores = {}
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10).fit(scaled)
        scores[k] = silhouette_score(scaled, km.labels_)

    best_k = max(scores, key=scores.get)
    km_final = KMeans(n_clusters=best_k, random_state=42, n_init=10).fit(scaled)
    rfm = rfm.copy()
    rfm["Cluster"] = km_final.labels_
    return rfm, best_k, scores


def label_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    """Business-friendly labels based on cluster-level RFM averages."""
    rfm = rfm.copy()
    cluster_profile = rfm.groupby("Cluster")[["Recency", "Frequency", "Monetary"]].mean()

    labels = {}
    for cluster, row in cluster_profile.iterrows():
        if row["Monetary"] >= cluster_profile["Monetary"].median() and row["Recency"] <= cluster_profile["Recency"].median():
            labels[cluster] = "High-Value Active"
        elif row["Recency"] > cluster_profile["Recency"].median():
            labels[cluster] = "At-Risk / Dormant"
        elif row["Frequency"] >= cluster_profile["Frequency"].median():
            labels[cluster] = "Frequent Applicants"
        else:
            labels[cluster] = "Standard Applicants"

    rfm["Segment_Label"] = rfm["Cluster"].map(labels)
    return rfm


if __name__ == "__main__":
    from preprocessing import load_data, clean_data
    from feature_engineering import add_rfm_features

    df = clean_data(load_data())
    rfm = add_rfm_features(df)
    rfm = score_rfm(rfm)
    rfm, best_k, scores = kmeans_segment(rfm)
    rfm = label_segments(rfm)
    print(f"Best k: {best_k}, silhouette scores: {scores}")
    print(rfm["Segment_Label"].value_counts())
