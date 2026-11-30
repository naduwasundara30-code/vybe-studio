"""Authenticated inference API for the VYBE Studio ML models."""
from __future__ import annotations
import hmac, json, os
from pathlib import Path
from typing import Literal
import joblib
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"
app = FastAPI(title="VYBE Studio ML API", version="1.0.0", docs_url=None, redoc_url=None)

class CustomerRow(BaseModel):
    customer_id: str | None = None
    age: float = Field(ge=13, le=110)
    purchases_90d: float = Field(ge=0)
    total_spend_90d: float = Field(ge=0)
    previous_clicks_90d: float = Field(ge=0)
    engagement_score: float = Field(ge=0, le=100)
    campaign_emails_30d: float = Field(ge=0)

class CampaignRow(BaseModel):
    campaign_id: str | None = None
    budget: float = Field(ge=0)
    planned_impressions: float = Field(ge=0)
    audience_size: float = Field(ge=0)
    average_order_value: float = Field(gt=0)

class CustomerBatch(BaseModel):
    rows: list[CustomerRow] = Field(min_length=1, max_length=5000)

class CampaignBatch(BaseModel):
    rows: list[CampaignRow] = Field(min_length=1, max_length=5000)


def require_service_token(x_ml_service_token: str | None = Header(default=None)):
    expected = os.getenv("ML_SERVICE_TOKEN", "")
    if not expected or not x_ml_service_token or not hmac.compare_digest(expected, x_ml_service_token):
        raise HTTPException(status_code=401, detail="Unauthorized ML service request")


def artifact(name: str):
    path = ARTIFACTS / f"{name}.joblib"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Models are not trained yet. Run python -m ml_service.train_all.")
    try:
        return joblib.load(path)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not load {name} model artifact") from exc

@app.get("/health")
def health():
    ready = all((ARTIFACTS / f"{name}.joblib").exists() for name in ("kmeans", "logistic", "linear"))
    return {"status": "ok" if ready else "warming", "models_ready": ready}

@app.post("/metrics", dependencies=[Depends(require_service_token)])
def metrics():
    path = ARTIFACTS / "metrics.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Evaluation metrics are not available yet")
    return json.loads(path.read_text(encoding="utf-8"))

@app.post("/segment", dependencies=[Depends(require_service_token)])
def segment(batch: CustomerBatch):
    bundle = artifact("kmeans")
    rows = [r.model_dump() for r in batch.rows]
    frame = pd.DataFrame(rows)[bundle["features"]]
    labels = bundle["pipeline"].predict(frame)
    return {"model": "KMeans", "data_origin": "model_training_dataset", "results": [
        {"customer_id": row.get("customer_id"), "segment": int(label), "segment_profile": bundle["profiles"].get(str(int(label)), bundle["profiles"].get(int(label), {}))}
        for row, label in zip(rows, labels)
    ]}

@app.post("/predict-response", dependencies=[Depends(require_service_token)])
def predict_response(batch: CustomerBatch):
    bundle = artifact("logistic")
    rows = [r.model_dump() for r in batch.rows]
    frame = pd.DataFrame(rows)[bundle["features"]]
    probabilities = bundle["pipeline"].predict_proba(frame)[:, 1]
    return {"model": "LogisticRegression", "results": [
        {"customer_id": row.get("customer_id"), "response_probability": round(float(prob), 5), "predicted_response": bool(prob >= 0.5)}
        for row, prob in zip(rows, probabilities)
    ]}

@app.post("/predict-revenue", dependencies=[Depends(require_service_token)])
def predict_revenue(batch: CampaignBatch):
    bundle = artifact("linear")
    rows = [r.model_dump() for r in batch.rows]
    frame = pd.DataFrame(rows)[bundle["features"]]
    predictions = bundle["pipeline"].predict(frame)
    return {"model": "LinearRegression", "results": [
        {"campaign_id": row.get("campaign_id"), "predicted_revenue": round(max(0.0, float(value)), 2)}
        for row, value in zip(rows, predictions)
    ]}
