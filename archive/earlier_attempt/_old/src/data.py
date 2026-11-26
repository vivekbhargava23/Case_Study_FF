"""Load and validate the public Kaggle Store Sales files."""

from pathlib import Path

import pandas as pd


REQUIRED_FILES = {
    "train": "train.csv",
    "test": "test.csv",
    "stores": "stores.csv",
    "holidays": "holidays_events.csv",
    "oil": "oil.csv",
    "transactions": "transactions.csv",
}


def load_data(data_dir: str | Path = "data") -> dict[str, pd.DataFrame]:
    """Read the source tables, parsing every date column consistently."""
    data_dir = Path(data_dir)
    missing = [name for name in REQUIRED_FILES.values() if not (data_dir / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing required files in {data_dir}: {missing}")

    tables = {}
    for key, filename in REQUIRED_FILES.items():
        frame = pd.read_csv(data_dir / filename)
        if "date" in frame.columns:
            frame["date"] = pd.to_datetime(frame["date"])
        tables[key] = frame
    tables["train"]["family"] = tables["train"]["family"].astype("category")
    tables["test"]["family"] = tables["test"]["family"].astype("category")
    return tables


def validate_data(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Fail on core integrity problems and return a compact audit table."""
    train, test, stores = tables["train"], tables["test"], tables["stores"]
    keys = ["date", "store_nbr", "family"]
    required = set(keys + ["sales", "onpromotion"])
    if not required.issubset(train.columns):
        raise ValueError(f"train.csv lacks columns: {sorted(required - set(train.columns))}")
    if train[keys].duplicated().any():
        raise ValueError("train.csv has duplicate date/store/family rows")
    if train["sales"].isna().any() or (train["sales"] < 0).any():
        raise ValueError("Sales must be non-null and non-negative")
    if stores["store_nbr"].duplicated().any():
        raise ValueError("stores.csv has duplicate store numbers")

    n_dates = train["date"].nunique()
    n_stores = train["store_nbr"].nunique()
    n_families = train["family"].nunique()
    expected_rows = n_dates * n_stores * n_families
    if len(train) != expected_rows:
        raise ValueError(f"Training grid is incomplete: {len(train):,} of {expected_rows:,} rows")

    train_end = train["date"].max()
    test_start = test["date"].min()
    if test_start != train_end + pd.Timedelta(days=1):
        raise ValueError("Kaggle test does not start the day after training data")

    return pd.DataFrame(
        [
            ("train_rows", len(train)),
            ("train_start", train["date"].min().date().isoformat()),
            ("train_end", train_end.date().isoformat()),
            ("train_days", n_dates),
            ("stores", n_stores),
            ("families", n_families),
            ("series", n_stores * n_families),
            ("complete_daily_grid", True),
            ("zero_sales_share", float((train["sales"] == 0).mean())),
            ("test_days", test["date"].nunique()),
            ("transactions_end", tables["transactions"]["date"].max().date().isoformat()),
        ],
        columns=["check", "value"],
    )
