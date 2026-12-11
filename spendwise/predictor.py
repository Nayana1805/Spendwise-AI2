"""Linear Regression forecast of next month's spending."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

MIN_MONTHS = 3


@dataclass
class Forecast:
    month: pd.Period
    amount: float
    mae: float | None         # backtest error of the regression
    naive_mae: float | None   # error of "same as last month", for comparison
    history: pd.Series
    fitted: np.ndarray


def monthly_totals(df, today=None):
    """Totals per completed month. The current month is partial, so it is excluded."""
    current = pd.Timestamp(today or pd.Timestamp.today()).to_period("M")
    months = df["date"].dt.to_period("M")
    past = df[months < current]
    if past.empty:
        return pd.Series(dtype=float)
    totals = past.groupby(past["date"].dt.to_period("M"))["amount"].sum()
    full = pd.period_range(totals.index.min(), current - 1, freq="M")
    return totals.reindex(full, fill_value=0.0)


def _fit(values):
    x = np.arange(len(values)).reshape(-1, 1)
    return LinearRegression().fit(x, values)


def forecast_next_month(df, today=None):
    """Forecast the month after the last completed one (the current month).

    Returns None with fewer than MIN_MONTHS of history.
    """
    history = monthly_totals(df, today)
    if len(history) < MIN_MONTHS:
        return None
    y = history.to_numpy()
    model = _fit(y)
    amount = max(0.0, float(model.predict([[len(y)]])[0]))
    # Walk-forward backtest: train on the past only, predict one month ahead.
    errors, naive = [], []
    for i in range(MIN_MONTHS, len(y)):
        guess = max(0.0, float(_fit(y[:i]).predict([[i]])[0]))
        errors.append(abs(guess - y[i]))
        naive.append(abs(y[i - 1] - y[i]))
    return Forecast(
        month=history.index[-1] + 1,
        amount=amount,
        mae=float(np.mean(errors)) if errors else None,
        naive_mae=float(np.mean(naive)) if naive else None,
        history=history,
        fitted=model.predict(np.arange(len(y)).reshape(-1, 1)),
    )
