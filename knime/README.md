# VYBE Studio — Free In-Browser Machine Learning

The Machine Learning Lab trains three actual models locally in the user's browser using JavaScript. It requires no Python, KNIME, paid ML API, Render service or additional hosting.

## Models

1. **K-Means**: 4 customer clusters using purchases_90d, total_spend_90d, previous_clicks_90d, engagement_score and campaign_emails_30d. Numeric inputs are z-score standardized. The app displays cluster profiles and an approximate silhouette score based on up to 300 sampled records.
2. **Logistic Regression**: predicts responded (0/1) using the same behavioral predictors. It uses a deterministic 80/20 holdout split, standardized features, gradient descent with L2 regularization, and reports accuracy, precision, recall, F1, ROC-AUC and confusion matrix. Classification threshold is 0.50.
3. **Linear Regression**: predicts revenue from budget, planned_impressions, audience_size and average_order_value. It uses a deterministic 80/20 holdout split and reports MAE, RMSE and R².

## Use it

1. Open VYBE Studio → Dashboard → Machine Learning Lab.
2. Upload customer training CSV with columns: customer_id, purchases_90d, total_spend_90d, previous_clicks_90d, engagement_score, campaign_emails_30d, responded.
3. Upload campaign training CSV with columns: campaign_id, budget, planned_impressions, audience_size, average_order_value, revenue.
4. Optionally upload customer scoring CSV with the same customer feature columns but without responded, and campaign scoring CSV without revenue.
5. Click **Train all 3 models**.
6. Review evaluation metrics and prediction previews.
7. Download customer_segments.csv, response_predictions.csv, revenue_predictions.csv and model_metrics.json.

## Test mode

Click **Generate demo training data** to create 600 synthetic customer records and 300 synthetic campaign records. Then click Train all 3 models. Synthetic data is solely for testing the implementation; its metrics must never be described as real business performance.

## Data and privacy

All processing is local to the browser tab. The ML module makes no network requests and does not upload training or scoring CSVs to VYBE servers. Model parameters and uploaded data are held in memory and disappear when the page reloads. Use pseudonymous identifiers and remove direct identifiers or sensitive data. Store source datasets securely yourself.

## Important limitations

- Models retrain when the user clicks the train button; this is not continuous or scheduled training.
- The models run on the user's device and may be slower for very large datasets.
- K-Means uses a fixed k=4 starting configuration; inspect profiles and test alternative k values before business use.
- Holdout scores depend on data size, class balance, representativeness and leakage prevention. Do not treat metrics as proof of causal campaign lift.
- Logistic Regression estimates association, not causal incremental impact. A randomized holdout or uplift experiment is needed to estimate campaign treatment effect.
- Predictions are estimates, not guaranteed outcomes.
