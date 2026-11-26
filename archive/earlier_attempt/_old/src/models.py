"""Transparent, forecast-origin-safe seasonal candidates."""

import numpy as np
import pandas as pd

from src.features import HORIZON_DAYS, origin_segments


MODEL_NAMES = ["previous_28_days", "last_week_repeated", "four_week_weekday_mean"]


def _wide_sales(train: pd.DataFrame) -> pd.DataFrame:
    return train.pivot(index="date", columns=["store_nbr", "family"], values="sales").sort_index()


def forecast_origin(train: pd.DataFrame, origin: pd.Timestamp, horizon: int = HORIZON_DAYS) -> pd.DataFrame:
    """Forecast one origin without reading target values after that origin."""
    origin = pd.Timestamp(origin)
    wide = _wide_sales(train[train["date"] <= origin])
    dates = pd.date_range(origin + pd.Timedelta(days=1), periods=horizon)
    if len(wide) < 28:
        raise ValueError("At least 28 history days are required")

    prior_28 = wide.iloc[-28:].to_numpy()
    previous_28 = np.vstack([prior_28[i % 28] for i in range(horizon)])
    prior_week = wide.iloc[-7:].to_numpy()
    last_week = np.vstack([prior_week[i % 7] for i in range(horizon)])
    last_four_weeks = wide.iloc[-28:].to_numpy().reshape(4, 7, -1)
    weekday_mean = last_four_weeks.mean(axis=0)
    matching_weekdays = np.vstack([weekday_mean[i % 7] for i in range(horizon)])

    pieces = []
    for name, values in zip(MODEL_NAMES, [previous_28, last_week, matching_weekdays]):
        matrix = pd.DataFrame(values, index=dates, columns=wide.columns)
        matrix.index.name = "date"
        frame = matrix.stack(["store_nbr", "family"], future_stack=True).rename("prediction").reset_index()
        frame["model"] = name
        pieces.append(frame)
    return pd.concat(pieces, ignore_index=True)


def run_backtests(train: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    """Run every candidate on fixed windows and attach actuals and origin-safe segments."""
    keys = ["date", "store_nbr", "family"]
    outputs = []
    for row in windows.itertuples(index=False):
        predictions = forecast_origin(train, row.origin)
        actual = train.loc[train["date"].between(row.forecast_start, row.forecast_end), keys + ["sales"]]
        result = predictions.merge(actual, on=keys, validate="many_to_one")
        result = result.merge(origin_segments(train, row.origin), on=["store_nbr", "family"], validate="many_to_one")
        result["split"] = row.split
        result["origin"] = row.origin
        result["horizon_day"] = (result["date"] - row.origin).dt.days
        result["forecast_week"] = ((result["horizon_day"] - 1) // 7 + 1).astype(int)
        outputs.append(result)
    return pd.concat(outputs, ignore_index=True)
