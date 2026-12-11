"""Generate repeatable, fictional demo expenses."""
import numpy as np
import pandas as pd

# category: (payments per month, typical amount)
PROFILE = {"Rent": (1, 10000), "Food": (18, 300), "Transport": (12, 150),
           "Shopping": (3, 1200), "Bills": (3, 800), "Entertainment": (3, 500),
           "Health": (1, 600), "Education": (1, 900)}


def generate(months=12, today=None, seed=42):
    rng = np.random.default_rng(seed)
    today = pd.Timestamp(today or pd.Timestamp.today()).normalize()
    current = today.to_period("M")
    rows = []
    for i, month in enumerate(pd.period_range(current - months, current, freq="M")):
        for category, (count, typical) in PROFILE.items():
            for _ in range(count):
                day = 1 if category == "Rent" else int(rng.integers(1, month.days_in_month + 1))
                date = pd.Timestamp(month.year, month.month, day)
                if date > today:
                    continue
                growth = 1 if category == "Rent" else (1 + 0.012 * i) * rng.uniform(0.7, 1.3)
                rows.append({"date": date.strftime("%Y-%m-%d"), "category": category,
                             "amount": round(float(typical * growth), 2), "note": "demo"})
    return pd.DataFrame(rows).sort_values("date", ignore_index=True)
