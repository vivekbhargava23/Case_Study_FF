"""Small, decision-oriented EDA summaries."""

import numpy as np
import pandas as pd


def sales_concentration(train: pd.DataFrame) -> pd.DataFrame:
    out = train.groupby("family", observed=True)["sales"].sum().sort_values(ascending=False).rename("sales").reset_index()
    out["share"] = out["sales"] / out["sales"].sum()
    out["cumulative_share"] = out["share"].cumsum()
    out["rank"] = np.arange(1, len(out) + 1)
    return out


def weekday_profile(train: pd.DataFrame) -> pd.DataFrame:
    daily = train.groupby("date", observed=True)["sales"].sum().rename("sales").reset_index()
    daily["weekday_number"] = daily["date"].dt.weekday
    daily["weekday"] = daily["date"].dt.day_name()
    out = daily.groupby(["weekday_number", "weekday"], observed=True)["sales"].agg(["mean", "median"]).reset_index()
    out["mean_index"] = 100 * out["mean"] / daily["sales"].mean()
    return out.sort_values("weekday_number")


def structural_summary(train: pd.DataFrame) -> pd.DataFrame:
    """Monthly demand, zero rate, and active-store count expose structural change."""
    x = train.assign(month=train["date"].dt.to_period("M").dt.to_timestamp())
    out = x.groupby("month", observed=True).agg(
        sales=("sales", "sum"),
        zero_rate=("sales", lambda s: float((s == 0).mean())),
        active_stores=("store_nbr", lambda s: s[x.loc[s.index, "sales"].gt(0)].nunique()),
    ).reset_index()
    return out


def promotion_summary(train: pd.DataFrame) -> pd.DataFrame:
    x = train.assign(promoted=train["onpromotion"].gt(0))
    return x.groupby("promoted", observed=True)["sales"].agg(rows="size", mean_sales="mean", total_sales="sum").reset_index()


def run_eda(train: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "sales_concentration": sales_concentration(train),
        "weekday_profile": weekday_profile(train),
        "structural_summary": structural_summary(train),
        "promotion_summary": promotion_summary(train),
    }
