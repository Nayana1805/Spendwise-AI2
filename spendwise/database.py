"""SQLite storage for expenses and the monthly budget."""
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "spendwise.db"
CATEGORIES = ["Food", "Rent", "Transport", "Shopping", "Bills",
              "Entertainment", "Health", "Education", "Other"]
COLUMNS = ["id", "date", "category", "amount", "note"]


def _connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, "
                "date TEXT NOT NULL, category TEXT NOT NULL, "
                "amount REAL NOT NULL CHECK(amount > 0), note TEXT DEFAULT '')")
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value REAL)")
    return con


def _run(sql, rows, path):
    with closing(_connect(path)) as con, con:
        con.executemany(sql, rows)


def add_expenses(df, path=DB_PATH):
    """Validate and insert rows with date, category, amount and optional note."""
    missing = {"date", "category", "amount"} - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    amounts = pd.to_numeric(df["amount"], errors="coerce")
    if dates.isna().any():
        raise ValueError("Every date must be in YYYY-MM-DD format.")
    if not ((amounts > 0) & (amounts < float("inf"))).all():
        raise ValueError("Every amount must be a positive number.")
    categories = df["category"].fillna("Other").astype(str).str.strip()
    notes = df["note"].fillna("").astype(str) if "note" in df else [""] * len(df)
    rows = list(zip(dates.dt.strftime("%Y-%m-%d"), categories,
                    amounts.astype(float).tolist(), notes))
    _run("INSERT INTO expenses (date, category, amount, note) VALUES (?,?,?,?)", rows, path)
    return len(rows)


def add_expense(day: date, category: str, amount: float, note: str = "", path=DB_PATH):
    add_expenses(pd.DataFrame([{"date": day.isoformat(), "category": category,
                                "amount": amount, "note": note}]), path)


def load_expenses(path=DB_PATH):
    with closing(_connect(path)) as con:
        rows = con.execute("SELECT id, date, category, amount, note FROM expenses "
                           "ORDER BY date DESC, id DESC").fetchall()
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["amount"] = df["amount"].astype(float)
    return df


def delete_expense(expense_id: int, path=DB_PATH):
    _run("DELETE FROM expenses WHERE id = ?", [(int(expense_id),)], path)


def get_budget(path=DB_PATH, default=30000.0):
    with closing(_connect(path)) as con:
        row = con.execute("SELECT value FROM settings WHERE key='budget'").fetchone()
    return row[0] if row else default


def set_budget(value: float, path=DB_PATH):
    _run("INSERT OR REPLACE INTO settings VALUES ('budget', ?)", [(float(value),)], path)
