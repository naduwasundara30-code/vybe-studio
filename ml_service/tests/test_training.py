from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope="session", autouse=True)
def trained_models():
    subprocess.run([sys.executable, "-m", "ml_service.generate_demo_data"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "ml_service.train_all"], cwd=ROOT, check=True)


def test_training_outputs_are_complete(trained_models):
    artifacts = ROOT / "ml_service" / "artifacts"
    assert all((artifacts / f"{name}.joblib").is_file() for name in ("kmeans", "logistic", "linear"))
    import json
    metrics = json.loads((artifacts / "metrics.json").read_text())
    assert metrics["training_rows"]["customers"] >= 100
    assert metrics["training_rows"]["campaigns"] >= 100
    assert "roc_auc" in metrics["models"]["logistic_regression"]
    assert "rmse" in metrics["models"]["linear_regression"]
    assert metrics["data_origin"] == "synthetic_demo_only"


def test_authenticated_inference_endpoints(trained_models, monkeypatch):
    monkeypatch.setenv("ML_SERVICE_TOKEN", "test-token")
    from fastapi.testclient import TestClient
    from ml_service.main import app
    client = TestClient(app)
    assert client.get("/health").json()["models_ready"] is True
    headers = {"X-ML-Service-Token": "test-token"}
    customer = {"rows": [{
        "customer_id": "QA-1", "age": 30, "purchases_90d": 5,
        "total_spend_90d": 350, "previous_clicks_90d": 12,
        "engagement_score": 65, "campaign_emails_30d": 3
    }]}
    assert client.post("/segment", json=customer, headers=headers).status_code == 200
    response = client.post("/predict-response", json=customer, headers=headers)
    assert response.status_code == 200
    assert 0 <= response.json()["results"][0]["response_probability"] <= 1
    campaign = {"rows": [{"campaign_id": "QA-C1", "budget": 1000,
        "planned_impressions": 20000, "audience_size": 8000,
        "average_order_value": 45}]}
    revenue = client.post("/predict-revenue", json=campaign, headers=headers)
    assert revenue.status_code == 200
    assert revenue.json()["results"][0]["predicted_revenue"] >= 0
    assert client.post("/metrics", json={}, headers=headers).status_code == 200
    assert client.post("/metrics", json={}).status_code == 401
