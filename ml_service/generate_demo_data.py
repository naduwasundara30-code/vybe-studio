"""Create reproducible SYNTHETIC development datasets. Never treat these as customer data."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
rng = np.random.default_rng(20261130)

# Customer-level rows: one row per synthetic customer, not daily aggregates.
n = 2400
age = rng.integers(18, 66, n)
engagement = np.clip(rng.normal(52, 22, n), 0, 100)
purchases = np.clip(rng.poisson(np.maximum(0.3, engagement / 18)), 0, 30)
spend = np.maximum(0, purchases * rng.lognormal(3.3, 0.55, n))
clicks = np.clip(rng.poisson(np.maximum(0.2, engagement / 8)), 0, 80)
emails = rng.integers(0, 9, n)
logit = -2.4 + 0.035 * engagement + 0.055 * clicks + 0.045 * purchases + 0.12 * emails - 0.018 * np.abs(age - 34)
prob = 1 / (1 + np.exp(-logit))
responded = rng.binomial(1, prob)
customers = pd.DataFrame({
    "customer_id": [f"SYN-{i:05d}" for i in range(1, n + 1)],
    "age": age,
    "purchases_90d": purchases,
    "total_spend_90d": np.round(spend, 2),
    "previous_clicks_90d": clicks,
    "engagement_score": np.round(engagement, 2),
    "campaign_emails_30d": emails,
    "responded": responded,
    "data_origin": "synthetic_demo_only",
})
customers.to_csv(DATA / "demo_customers.csv", index=False)

# Campaign-level rows: planned/pre-campaign predictors only; revenue is the target.
m = 900
budget = rng.uniform(100, 12000, m)
audience = rng.integers(1500, 180000, m)
aov = rng.uniform(8, 160, m)
planned_impressions = audience * rng.uniform(0.45, 2.8, m)
industry_lift = rng.normal(0, 0.16, m)
noise = rng.normal(0, 0.18, m)
revenue = np.maximum(0, (budget * 1.8 + planned_impressions * 0.018 + audience * 0.012) * (aov / 45) ** 0.28 * np.exp(industry_lift + noise))
campaigns = pd.DataFrame({
    "campaign_id": [f"SYN-C{i:05d}" for i in range(1, m + 1)],
    "budget": np.round(budget, 2),
    "planned_impressions": np.round(planned_impressions).astype(int),
    "audience_size": audience,
    "average_order_value": np.round(aov, 2),
    "revenue": np.round(revenue, 2),
    "data_origin": "synthetic_demo_only",
})
campaigns.to_csv(DATA / "demo_campaigns.csv", index=False)
print(f"Wrote {len(customers)} synthetic customers and {len(campaigns)} synthetic campaigns to {DATA}")
