"""Load the two required tables and create a defensible modelling panel."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SAMPLE_START = pd.Timestamp("2015-07-01")


def build_panel() -> pd.DataFrame:
    """Return one row per observed store-family-day with simple quality flags.

    The raw file contains zeros before stores open and before some families are
    recorded.  Those rows are retained for auditability but excluded when a
    demand level is estimated.  We deliberately avoid a complicated zero-run
    classifier: after a series has started, an observed zero remains demand.
    """
    train_path = DATA_DIR / "train.csv"
    stores_path = DATA_DIR / "stores.csv"
    if not train_path.exists() or not stores_path.exists():
        raise FileNotFoundError(
            "Expected data/train.csv and data/stores.csv inside case_study_core."
        )

    train = pd.read_csv(train_path, parse_dates=["date"])
    stores = pd.read_csv(stores_path)

    if train.duplicated(["date", "store_nbr", "family"]).any():
        raise ValueError("Duplicate date-store-family rows found in train.csv")
    if (train["sales"] < 0).any():
        raise ValueError("Negative sales found in train.csv")

    panel = train.drop(columns="id").merge(
        stores[["store_nbr", "city", "state", "type", "cluster"]],
        on="store_nbr",
        how="left",
        validate="many_to_one",
    )
    panel["dow"] = panel["date"].dt.dayofweek
    panel["dom"] = panel["date"].dt.day

    store_day_sales = panel.groupby(["store_nbr", "date"])["sales"].transform("sum")
    family_day_sales = panel.groupby(["family", "date"])["sales"].transform("sum")
    store_first_sale = (
        panel.loc[panel["sales"] > 0].groupby("store_nbr")["date"].min()
    )
    series_first_sale = (
        panel.loc[panel["sales"] > 0]
        .groupby(["store_nbr", "family"])["date"]
        .min()
    )
    panel["store_first_sale"] = panel["store_nbr"].map(store_first_sale)
    panel = panel.merge(
        series_first_sale.rename("series_first_sale"),
        on=["store_nbr", "family"],
        how="left",
    )

    conditions = [
        panel["sales"] > 0,
        panel["series_first_sale"].isna(),
        panel["date"] < panel["store_first_sale"],
        store_day_sales.eq(0),
        family_day_sales.eq(0),
        panel["date"] < panel["series_first_sale"],
    ]
    labels = [
        "positive",
        "never_sells",
        "store_not_open",
        "store_closed",
        "family_not_recorded",
        "before_series_start",
    ]
    panel["observation_type"] = np.select(
        conditions, labels, default="observed_zero"
    )
    panel["use_in_fit"] = (
        panel["date"].ge(SAMPLE_START)
        & panel["observation_type"].isin(["positive", "observed_zero"])
    )

    for column in ["family", "city", "state", "type", "observation_type"]:
        panel[column] = panel[column].astype("category")

    return panel


def print_data_summary(panel: pd.DataFrame) -> None:
    expected_series = panel["store_nbr"].nunique() * panel["family"].nunique()
    observed_series = panel.groupby(["store_nbr", "family"], observed=True).ngroups
    missing_dates = pd.date_range(panel["date"].min(), panel["date"].max()).difference(
        panel["date"].unique()
    )
    post_start = panel["date"].ge(SAMPLE_START)

    print("\nDATA SUMMARY")
    print("------------")
    print(f"Date range: {panel['date'].min().date()} to {panel['date'].max().date()}")
    print(f"Stores: {panel['store_nbr'].nunique()}")
    print(f"Families: {panel['family'].nunique()}")
    print(f"Series: {observed_series} of {expected_series}")
    print(f"Missing calendar dates: {[str(d.date()) for d in missing_dates]}")
    print(f"Modelling sample starts: {SAMPLE_START.date()}")
    print(
        "Usable rows after sample start: "
        f"{100 * panel.loc[post_start, 'use_in_fit'].mean():.1f}%"
    )
    summary = (
        panel["observation_type"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
        .rename("share_%")
    )
    print("\nObservation types (% of all rows):")
    print(summary.to_string())

