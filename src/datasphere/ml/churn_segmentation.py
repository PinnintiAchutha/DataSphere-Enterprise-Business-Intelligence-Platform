"""Local ML models for Churn Prediction, Customer Segmentation, and Anomaly Detection."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from datasphere.core.exceptions import ValidationError


class CustomerMLService:
    """Runs Scikit-learn classification, clustering, and anomaly detection locally."""

    @staticmethod
    def train_and_predict_churn(df: pd.DataFrame) -> dict[str, Any]:
        """Train a RandomForestClassifier on customer features to predict churn probability."""
        feature_cols = ["tenure_months", "monthly_spend", "support_tickets", "nps_score"]
        needed = feature_cols + ["churned"]
        missing = [c for c in needed if c not in df.columns]
        if missing:
            raise ValidationError(f"Missing columns for churn model: {missing}")

        clean = df[needed].dropna()
        if len(clean) < 20 or clean["churned"].nunique() < 2:
            raise ValidationError("Need at least 20 rows with both churned=0 and churned=1.")

        x = clean[feature_cols].to_numpy(dtype=float)
        y = clean["churned"].to_numpy(dtype=int)

        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=0.25, random_state=42, stratify=y
        )
        clf = RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)
        clf.fit(x_train, y_train)
        preds = clf.predict(x_test)
        acc = float(accuracy_score(y_test, preds))

        all_probs = clf.predict_proba(x)[:, 1]
        high_risk_count = int((all_probs >= 0.6).sum())

        return {
            "model": "RandomForestClassifier",
            "accuracy": round(acc, 4),
            "total_scored": len(clean),
            "high_risk_customers": high_risk_count,
            "feature_importances": {
                col: round(float(imp), 4)
                for col, imp in zip(feature_cols, clf.feature_importances_, strict=True)
            },
        }

    @staticmethod
    def segment_customers(df: pd.DataFrame, n_clusters: int = 4) -> dict[str, Any]:
        """Segment customers using K-Means clustering on tenure, spend, and LTV."""
        feature_cols = ["tenure_months", "monthly_spend", "lifetime_value"]
        missing = [c for c in feature_cols if c not in df.columns]
        if missing:
            raise ValidationError(f"Missing columns for segmentation: {missing}")

        clean = df[feature_cols].dropna()
        if len(clean) < max(n_clusters + 2, 10):
            raise ValidationError("Insufficient rows for KMeans customer segmentation.")

        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(clean.to_numpy(dtype=float))
        kmeans = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
        labels = kmeans.fit_predict(x_scaled)
        sil = float(silhouette_score(x_scaled, labels))

        clustered = clean.copy()
        clustered["cluster"] = labels
        summary = (
            clustered.groupby("cluster", as_index=False)
            .agg(
                customers=("tenure_months", "count"),
                avg_tenure=("tenure_months", "mean"),
                avg_monthly_spend=("monthly_spend", "mean"),
                avg_ltv=("lifetime_value", "mean"),
            )
            .round(2)
            .to_dict(orient="records")
        )
        return {
            "n_clusters": n_clusters,
            "silhouette_score": round(sil, 4),
            "clusters": summary,
        }

    @staticmethod
    def detect_multivariate_anomalies(
        df: pd.DataFrame, feature_cols: list[str], contamination: float = 0.05
    ) -> dict[str, Any]:
        """Detect anomalous records using IsolationForest."""
        clean = df[feature_cols].dropna()
        if len(clean) < 10:
            raise ValidationError("Need at least 10 rows for IsolationForest.")
        iso = IsolationForest(contamination=contamination, random_state=42)
        preds = iso.fit_predict(clean.to_numpy(dtype=float))
        anomaly_indices = [int(idx) for idx, label in enumerate(preds) if label == -1]
        return {
            "total_evaluated": len(clean),
            "anomaly_count": len(anomaly_indices),
            "anomaly_indices": anomaly_indices[:50],
        }
