"""Forecast metrics and grouped diagnostics."""

import numpy as np
import pandas as pd


def wape(actual, prediction) -> float:
    """Aggregate absolute error divided by aggregate observed sales."""
    actual, prediction = np.asarray(actual), np.asarray(prediction)
    denominator = actual.sum()
    return float(np.abs(prediction - actual).sum() / denominator) if denominator else np.nan


def signed_bias(actual, prediction) -> float:
    """(forecast - actual) / actual; positive means overforecasting."""
    actual, prediction = np.asarray(actual), np.asarray(prediction)
    denominator = actual.sum()
    return float((prediction - actual).sum() / denominator) if denominator else np.nan


def rmsle(actual, prediction) -> float:
    actual, prediction = np.asarray(actual), np.maximum(np.asarray(prediction), 0)
    return float(np.sqrt(np.mean((np.log1p(prediction) - np.log1p(actual)) ** 2)))


def _metric_row(group: pd.DataFrame) -> pd.Series:
    return pd.Series({
        "wape": wape(group["sales"], group["prediction"]),
        "bias": signed_bias(group["sales"], group["prediction"]),
        "rmsle": rmsle(group["sales"], group["prediction"]),
        "actual_sales": group["sales"].sum(),
        "forecast_sales": group["prediction"].sum(),
        "rows": len(group),
    })


def evaluate_grouped(predictions: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    return predictions.groupby(group_columns, observed=True, sort=False).apply(_metric_row, include_groups=False).reset_index()


def evaluate_forecasts(predictions: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "overall": evaluate_grouped(predictions, ["split", "model"]),
        "by_week": evaluate_grouped(predictions, ["split", "model", "forecast_week"]),
        "by_family": evaluate_grouped(predictions, ["split", "model", "family"]),
        "by_volume": evaluate_grouped(predictions, ["split", "model", "volume_bucket"]),
        "by_zero_bucket": evaluate_grouped(predictions, ["split", "model", "zero_bucket"]),
    }
