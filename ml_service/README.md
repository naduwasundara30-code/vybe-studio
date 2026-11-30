# VYBE Studio ML service

FastAPI inference service for three trainable scikit-learn pipelines:

- K-Means customer segmentation (StandardScaler + KMeans; silhouette score and cluster profiles)
- Logistic Regression response propensity (stratified holdout; precision, recall, F1, ROC-AUC, confusion matrix)
- Linear Regression revenue forecast (holdout MAE, RMSE, R²)

## Local run

From the repository root:

```bash
python -m venv .venv
# activate the virtual environment, then:
pip install -r ml_service/requirements.txt
python -m ml_service.generate_demo_data
python -m ml_service.train_all
ML_SERVICE_TOKEN=replace-with-a-long-random-secret uvicorn ml_service.main:app --reload --port 8000
```

The generated demo datasets are synthetic and metrics are labelled accordingly. Replace them with consented, representative customer-level and campaign-level CSVs for business use. See [data/README.md](data/README.md).

## API

- `GET /health` – deployment health check (no sensitive data)
- `POST /metrics` – model metrics (requires `X-ML-Service-Token`)
- `POST /segment` – customer rows to K-Means segment labels
- `POST /predict-response` – customer rows to response probabilities
- `POST /predict-revenue` – campaign planning rows to predicted revenue

All inference routes require `X-ML-Service-Token`. Public internet traffic should reach this service through the authenticated Netlify function, not directly from browser JavaScript.
