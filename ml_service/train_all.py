"""Train, evaluate, and persist all VYBE models. Supports replacing demo CSVs with real data."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
    mean_squared_error, precision_score, recall_score, r2_score, roc_auc_score, silhouette_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"
CUSTOMER_FEATURES = ["age", "purchases_90d", "total_spend_90d", "previous_clicks_90d", "engagement_score", "campaign_emails_30d"]
CAMPAIGN_FEATURES = ["budget", "planned_impressions", "audience_size", "average_order_value"]


def load_csv(path: str, required: list[str], min_rows: int) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"{path}: missing required columns: {', '.join(missing)}")
    if len(df) < min_rows:
        raise ValueError(f"{path}: need at least {min_rows} rows; found {len(df)}")
    return df


def numeric_frame(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    frame = df[columns].apply(pd.to_numeric, errors="coerce")
    if frame.isna().all(axis=1).any():
        raise ValueError("Dataset contains rows with no usable numeric features.")
    return frame.replace([np.inf, -np.inf], np.nan)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--customers", default=str(DATA / "demo_customers.csv"))
    parser.add_argument("--campaigns", default=str(DATA / "demo_campaigns.csv"))
    parser.add_argument("--clusters", type=int, default=4)
    args = parser.parse_args()
    ARTIFACTS.mkdir(exist_ok=True)

    customers = load_csv(args.customers, CUSTOMER_FEATURES + ["responded"], 100)
    cx = numeric_frame(customers, CUSTOMER_FEATURES)
    # K-Means is unsupervised: the response label is deliberately excluded.
    kmeans_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")),
                            ("scale", StandardScaler()),
                            ("model", KMeans(n_clusters=args.clusters, random_state=42, n_init=20))])
    cluster_ids = kmeans_pipe.fit_predict(cx)
    silhouette = float(silhouette_score(kmeans_pipe[:-1].transform(cx), cluster_ids)) if len(set(cluster_ids)) > 1 else None
    cluster_profiles = customers.assign(cluster=cluster_ids).groupby("cluster")[CUSTOMER_FEATURES].mean().round(2).to_dict(orient="index")
    joblib.dump({"pipeline": kmeans_pipe, "features": CUSTOMER_FEATURES, "profiles": cluster_profiles}, ARTIFACTS / "kmeans.joblib")

    # Logistic Regression: a real binary target with stratified holdout evaluation.
    y = pd.to_numeric(customers["responded"], errors="coerce")
    valid = y.isin([0, 1]) & cx.notna().any(axis=1)
    Xc, yc = cx.loc[valid], y.loc[valid].astype(int)
    if yc.nunique() != 2 or yc.value_counts().min() < 10:
        raise ValueError("responded must contain both 0 and 1 with at least 10 examples per class.")
    X_train, X_test, y_train, y_test = train_test_split(Xc, yc, test_size=0.2, random_state=42, stratify=yc)
    logistic_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")),
                              ("scale", StandardScaler()),
                              ("model", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))])
    logistic_pipe.fit(X_train, y_train)
    pred = logistic_pipe.predict(X_test)
    proba = logistic_pipe.predict_proba(X_test)[:, 1]
    logistic_metrics = {
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "precision": round(float(precision_score(y_test, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, pred, labels=[0, 1]).tolist(),
        "test_rows": int(len(y_test)),
    }
    joblib.dump({"pipeline": logistic_pipe, "features": CUSTOMER_FEATURES}, ARTIFACTS / "logistic.joblib")

    # Linear Regression predicts revenue using only planning-time inputs (no clicks/conversions leakage).
    campaigns = load_csv(args.campaigns, CAMPAIGN_FEATURES + ["revenue"], 100)
    Xr = numeric_frame(campaigns, CAMPAIGN_FEATURES)
    yr = pd.to_numeric(campaigns["revenue"], errors="coerce")
    valid_r = yr.notna() & Xr.notna().any(axis=1)
    Xr, yr = Xr.loc[valid_r], yr.loc[valid_r]
    if len(Xr) < 100:
        raise ValueError("Need at least 100 complete campaign records for revenue training.")
    Xr_train, Xr_test, yr_train, yr_test = train_test_split(Xr, yr, test_size=0.2, random_state=42)
    linear_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("model", LinearRegression())])
    linear_pipe.fit(Xr_train, yr_train)
    revenue_pred = linear_pipe.predict(Xr_test)
    linear_metrics = {
        "mae": round(float(mean_absolute_error(yr_test, revenue_pred)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(yr_test, revenue_pred))), 2),
        "r2": round(float(r2_score(yr_test, revenue_pred)), 4),
        "test_rows": int(len(yr_test)),
    }
    joblib.dump({"pipeline": linear_pipe, "features": CAMPAIGN_FEATURES}, ARTIFACTS / "linear.joblib")

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "data_origin": "synthetic_demo_only" if ("synthetic_demo_only" in customers.get("data_origin", pd.Series(dtype=str)).astype(str).unique() and "synthetic_demo_only" in campaigns.get("data_origin", pd.Series(dtype=str)).astype(str).unique()) else "user_supplied_or_mixed",
        "training_rows": {"customers": int(len(customers)), "campaigns": int(len(campaigns))},
        "models": {
            "kmeans": {"algorithm": "KMeans", "clusters": args.clusters, "silhouette": round(silhouette, 4) if silhouette is not None else None, "profiles": cluster_profiles},
            "logistic_regression": {"algorithm": "LogisticRegression", **logistic_metrics},
            "linear_regression": {"algorithm": "LinearRegression", **linear_metrics},
        },
    }
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))

if __name__ == "__main__":
    main()
