# ML dataset schemas

The Render build creates reproducible **synthetic demonstration datasets** using `python -m ml_service.generate_demo_data`. These are for verifying the training and API flow only; they are not real customer observations and their metrics must not be used as business claims.

## customers.csv (one row per customer)
Required columns:
- `age`: age in years (use only where legally appropriate and necessary)
- `purchases_90d`: purchase count in last 90 days
- `total_spend_90d`: spend in last 90 days
- `previous_clicks_90d`: historical marketing clicks
- `engagement_score`: documented 0–100 engagement score
- `campaign_emails_30d`: number of campaign emails in last 30 days
- `responded`: binary 0/1 label for Logistic Regression training

K-Means uses the six numeric behavior features and ignores the label. Logistic Regression predicts `responded`. Remove direct identifiers and sensitive attributes; the optional `customer_id` is only an opaque row key.

## campaigns.csv (one row per completed campaign)
Required columns:
- `budget`: planned campaign budget
- `planned_impressions`: forecast impressions available before launch
- `audience_size`: estimated addressable audience
- `average_order_value`: historical/expected order value
- `revenue`: observed revenue target after campaign completion

Linear Regression uses only the four planning-time features, avoiding post-launch clicks/conversions leakage. Keep currency and measurement units consistent across rows.

For real training, supply your own CSVs with these columns:

```bash
python -m ml_service.train_all --customers /path/to/customers.csv --campaigns /path/to/campaigns.csv
```

Use at least 100 rows for each dataset as a technical minimum; more is strongly preferred. Keep training and holdout data representative of the deployment population, validate consent and lawful use, and monitor performance after deployment.
