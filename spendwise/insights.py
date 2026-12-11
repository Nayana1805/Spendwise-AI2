"""Budget status and rule-based saving tips."""
import calendar

import pandas as pd


def month_slice(df, period):
    return df[df["date"].dt.to_period("M") == period]


def saving_insights(df, budget, today=None):
    today = pd.Timestamp(today or pd.Timestamp.today()).normalize()
    period = today.to_period("M")
    now = month_slice(df, period)
    now = now[now["date"] <= today]
    if now.empty:
        return ["Add this month's expenses to get insights."]
    spent = now["amount"].sum()
    days = calendar.monthrange(today.year, today.month)[1]
    tips = []
    if spent > budget:
        tips.append(f"You are over budget by ₹{spent - budget:,.0f}.")
    else:
        left = days - today.day + 1
        tips.append(f"₹{budget - spent:,.0f} left: about ₹{(budget - spent) / left:,.0f} "
                    f"per day for {left} day(s), including today.")
    by_cat = now.groupby("category")["amount"].sum().sort_values(ascending=False)
    top, value = by_cat.index[0], by_cat.iloc[0]
    tips.append(f"{top} is your biggest category ({value / spent:.0%}). "
                f"Cutting it by 10% saves ₹{value * 0.1:,.0f}.")
    # Compare with the same days of last month, so a partial month is fair.
    prev = month_slice(df, period - 1)
    prev = prev[prev["date"].dt.day <= today.day].groupby("category")["amount"].sum()
    for cat, amt in by_cat.items():
        before = prev.get(cat, 0)
        if before > 0 and amt > before * 1.25:
            tips.append(f"{cat} is up {amt / before - 1:.0%} on the same days last month.")
    return tips
