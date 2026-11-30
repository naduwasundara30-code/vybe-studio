# VYBE Studio — Free KNIME ML Integration

This version uses KNIME Analytics Platform (free desktop) for visual model training and CSV/JSON exchange with VYBE.

## Operating model
- KNIME Desktop is free and runs locally on your computer.
- Train and run the models in KNIME workflows; VYBE imports exported results in the browser.
- This is not a hosted API and does not provide automatic, always-on predictions.
- The ML Lab does not upload imported result files to a server.
- Existing VYBE campaign generation, seven tabs, Supabase features and performance dashboard remain in place.

Download KNIME: https://www.knime.com/downloads

## 1. Prepare data
Use the four CSV templates in Dashboard → Machine Learning Lab.

Customer training columns: customer_id, age, purchases_90d, total_spend_90d, previous_clicks_90d, engagement_score, campaign_emails_30d, responded.
Customer scoring uses the same columns except responded.
Campaign training columns: campaign_id, budget, planned_impressions, audience_size, average_order_value, revenue.
Campaign scoring uses the same planning columns except revenue.

Use at least 100 rows as a technical starting point; several hundred or more representative records are preferable. Keep currency units consistent. Remove direct identifiers and sensitive attributes. K-Means uses the six numeric behavior features only; do not include customer_id or responded. Logistic Regression predicts responded. Linear Regression predicts revenue from the four pre-campaign planning fields.

## 2. Workflow A — K-Means Customer Segmentation
Create a KNIME workflow with these nodes:
1. CSV Reader — customer training CSV.
2. Column Filter — keep the six numeric behavior features; keep customer_id separately for output.
3. Missing Value — median imputation.
4. Normalizer — z-score scaling.
5. k-Means — start with k=4 and a fixed seed if available.
6. Cluster Assigner or the node's cluster output — attach cluster ID to each customer.
7. CSV Writer — export customer_segments.csv with customer_id and segment.
Inspect cluster means (purchases, spend, clicks, engagement) before giving segments business-friendly names. Cluster numbers have no inherent ranking. Reuse the same preprocessing configuration when scoring new customers.

## 3. Workflow B — Logistic Regression Response Prediction
1. CSV Reader — customer training CSV.
2. Column Filter — six numeric predictors plus responded; exclude customer_id from predictors.
3. Partitioning — stratified 80% train / 20% test split using responded.
4. Missing Value and Normalizer — fit on training data and apply the same settings to test data.
5. Logistic Regression Learner — target/class column responded.
6. Logistic Regression Predictor — score held-out test rows.
7. Scorer and ROC Curve — record confusion matrix, accuracy, precision, recall, F1 and ROC-AUC where supported.
8. Train the final model on all labelled rows after evaluation; apply it to customer scoring CSV.
9. CSV Writer — export response_predictions.csv with customer_id, response_probability and predicted_response.
Use the probability for class 1. Document the classification threshold (default 0.50). Do not report training accuracy as test accuracy.

## 4. Workflow C — Linear Regression Revenue Forecast
1. CSV Reader — campaign training CSV.
2. Column Filter — budget, planned_impressions, audience_size, average_order_value and revenue; keep campaign_id separately.
3. Partitioning — random 80% train / 20% test split.
4. Missing Value — fit on training data and apply consistently.
5. Linear Regression Learner — target revenue.
6. Regression Predictor — score held-out test rows.
7. Numeric Scorer — record MAE, RMSE and R².
8. Train final model on all labelled rows; apply to campaign scoring CSV.
9. CSV Writer — export revenue_predictions.csv with campaign_id and predicted_revenue.
Ordinary least squares can produce negative forecasts; flag them for review. Forecasts are estimates, not guarantees.

## 5. Export model_metrics.json
Export a JSON file containing the real evaluation values from the KNIME workflows. Use this shape and replace every null with a measured value:

    {
      "trained_at": "YYYY-MM-DD",
      "data_origin": "real_user_data",
      "training_rows": { "customers": 0, "campaigns": 0 },
      "models": {
        "kmeans": { "clusters": 4, "silhouette": null },
        "logistic_regression": { "accuracy": null, "precision": null, "recall": null, "f1": null, "roc_auc": null },
        "linear_regression": { "mae": null, "rmse": null, "r2": null }
      }
    }

Set data_origin to synthetic_demo_only if using generated demo records. Never present synthetic metrics as real customer or campaign results.

## 6. Import results into VYBE
1. Open VYBE → 06 Dashboard → Machine Learning Lab.
2. Run the workflows in KNIME.
3. Export customer_segments.csv, response_predictions.csv, revenue_predictions.csv and model_metrics.json.
4. Upload each file to its matching import card.
5. Review the imported rows and evaluation metrics.

Expected output columns:
- customer_segments.csv: customer_id, segment (optional segment_profile).
- response_predictions.csv: customer_id, response_probability, predicted_response.
- revenue_predictions.csv: campaign_id, predicted_revenue.

## 7. Data safety and free-tier boundary
- Do not commit private customer or campaign records to GitHub.
- Use pseudonymous IDs; remove names, emails, phone numbers and addresses.
- Ensure you have lawful rights and consent to use the records.
- Keep training and test data separate and prevent target leakage.
- Imported outputs are currently held in browser memory for this page session; re-import after reload.
- This setup intentionally avoids Render and paid cloud workflow deployment. Unattended scheduled inference requires a hosted runtime or separate compute service.