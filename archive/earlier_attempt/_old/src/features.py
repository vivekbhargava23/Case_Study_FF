"""Forecast-origin definitions and leakage-safe history segments."""

import pandas as pd


HORIZON_DAYS = 28


def backtest_windows(train_end: pd.Timestamp) -> pd.DataFrame:
    """Return two development windows and one untouched final 28-day test."""
    final_end = pd.Timestamp(train_end)
    rows = []
    for i, split in enumerate(["development_1", "development_2", "final_test"]):
        end = final_end - pd.Timedelta(days=28 * (2 - i))
        start = end - pd.Timedelta(days=HORIZON_DAYS - 1)
        rows.append((split, start, end, start - pd.Timedelta(days=1)))
    out = pd.DataFrame(rows, columns=["split", "forecast_start", "forecast_end", "origin"])
    expected_final_start = pd.Timestamp("2017-07-19")
    if final_end == pd.Timestamp("2017-08-15") and out.iloc[-1]["forecast_start"] != expected_final_start:
        raise AssertionError("Unexpected final backtest dates")
    return out


def origin_segments(train: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    """Classify series from information available at the forecast origin only."""
    history = train[(train["date"] <= origin) & (train["date"] > origin - pd.Timedelta(days=112))]
    stats = history.groupby(["store_nbr", "family"], observed=True)["sales"].agg(
        trailing_mean="mean", zero_rate=lambda s: float((s == 0).mean())
    ).reset_index()
    positive = stats["trailing_mean"] > 0
    stats["volume_bucket"] = "zero"
    if positive.any():
        stats.loc[positive, "volume_bucket"] = pd.qcut(
            stats.loc[positive, "trailing_mean"], q=3, labels=["low", "medium", "high"], duplicates="drop"
        ).astype(str)
    stats["zero_bucket"] = pd.cut(
        stats["zero_rate"], [-0.001, 0, 0.25, 0.75, 1.0],
        labels=["no_zeros", "occasional", "intermittent", "mostly_zero"], include_lowest=True,
    ).astype(str)
    return stats
