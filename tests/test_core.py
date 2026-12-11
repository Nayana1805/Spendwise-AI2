import pandas as pd
import pytest

from spendwise import database as db
from spendwise.insights import saving_insights
from spendwise.predictor import forecast_next_month
from spendwise.sample_data import generate


def frame(rows):
    return pd.DataFrame({"date": pd.to_datetime([r[0] for r in rows]),
                         "category": [r[1] for r in rows],
                         "amount": [float(r[2]) for r in rows]})


def test_add_load_delete_and_budget(tmp_path):
    path = tmp_path / "t.db"
    db.add_expenses(pd.DataFrame([{"date": "2026-01-05", "category": "Food", "amount": 100}]), path)
    df = db.load_expenses(path)
    assert df["amount"].tolist() == [100.0]
    db.delete_expense(df["id"].iloc[0], path)
    assert db.load_expenses(path).empty
    db.set_budget(5000, path)
    assert db.get_budget(path) == 5000


@pytest.mark.parametrize("day,amount", [("bad", 10), ("2026-01-01", -1), ("2026-01-01", "x")])
def test_invalid_rows_rejected(tmp_path, day, amount):
    with pytest.raises(ValueError):
        db.add_expenses(pd.DataFrame([{"date": day, "category": "Food", "amount": amount}]),
                        tmp_path / "t.db")


def test_linear_trend_ignores_partial_month():
    df = frame([("2026-01-10", "Food", 100), ("2026-02-10", "Food", 200),
                ("2026-03-10", "Food", 300), ("2026-04-10", "Food", 400),
                ("2026-05-01", "Food", 5)])
    result = forecast_next_month(df, today="2026-05-03")
    assert result.amount == pytest.approx(500)
    assert str(result.month) == "2026-05"
    assert result.mae == pytest.approx(0, abs=1e-6)


def test_too_little_history():
    assert forecast_next_month(frame([("2026-01-10", "Food", 100)]), today="2026-02-01") is None


def test_over_budget_insight():
    tips = saving_insights(frame([("2026-05-01", "Food", 900)]), 500, today="2026-05-02")
    assert "over budget by ₹400" in tips[0]


def test_demo_data_has_no_future_dates():
    data = generate(today="2026-12-03")
    assert data["date"].max() <= "2026-12-03"
    assert forecast_next_month(data.assign(date=pd.to_datetime(data["date"])),
                               today="2026-12-03") is not None
