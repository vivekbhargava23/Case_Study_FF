"""Transparent four-week demand forecast and walk-forward evaluation."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_prep import SAMPLE_START


FORECAST_HORIZON_DAYS = 28
RECENT_LEVEL_DAYS = 28
BACKTEST_ORIGINS = {
    "dev1": pd.Timestamp("2017-05-24"),
    "dev2": pd.Timestamp("2017-06-21"),
    "test": pd.Timestamp("2017-07-19"),
}
MODELS = ["baseline", "calendar_adjusted"]


def _day_of_month_factors(panel: pd.DataFrame, origin: pd.Timestamp) -> pd.Series:
    """Estimate recurring day-of-month effects using only pre-origin data.

    We first divide national sales by a four-week local average and then remove
    weekday differences.  The median effect for each calendar day is robust to
    isolated shocks.  Factors are clipped to avoid extreme adjustments.
    """
    history = panel[
        panel["date"].between(SAMPLE_START, origin - pd.Timedelta(days=1))
    ]
    daily = history.groupby("date")["sales"].sum().sort_index()
    full_dates = pd.date_range(daily.index.min(), daily.index.max())
    daily = daily.reindex(full_dates).replace(0, np.nan)

    local_level = daily.rolling(28, center=True, min_periods=20).mean()
    relative = daily / local_level
    weekday_effect = relative.groupby(relative.index.dayofweek).median()
    relative = relative / relative.index.dayofweek.map(weekday_effect)
    factors = relative.groupby(relative.index.day).median()
    return factors.clip(0.80, 1.25)


def forecast_one_origin(panel: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    """Forecast the 28 days beginning at origin without using future sales."""
    end = origin + pd.Timedelta(days=FORECAST_HORIZON_DAYS - 1)
    start_history = origin - pd.Timedelta(days=RECENT_LEVEL_DAYS)
    factors = _day_of_month_factors(panel, origin)

    history = panel[
        panel["date"].between(start_history, origin - pd.Timedelta(days=1))
        & panel["use_in_fit"]
    ].copy()
    target = panel[panel["date"].between(origin, end)].copy()

    history["calendar_factor"] = history["dom"].map(factors).fillna(1.0)
    target["calendar_factor"] = target["dom"].map(factors).fillna(1.0)

    baseline_level = history.groupby(
        ["store_nbr", "family", "dow"], observed=True
    )["sales"].mean()
    adjusted_level = (
        history["sales"] / history["calendar_factor"]
    ).groupby(
        [history["store_nbr"], history["family"], history["dow"]],
        observed=True,
    ).mean()

    target_index = pd.MultiIndex.from_frame(
        target[["store_nbr", "family", "dow"]]
    )
    target["baseline"] = np.nan_to_num(baseline_level.reindex(target_index).to_numpy())
    target["calendar_adjusted"] = (
        np.nan_to_num(adjusted_level.reindex(target_index).to_numpy())
        * target["calendar_factor"]
    )
    target["forecast_week"] = ((target["date"] - origin).dt.days // 7) + 1
    return target


def run_backtests(panel: pd.DataFrame) -> pd.DataFrame:
    forecasts = []
    for window, origin in BACKTEST_ORIGINS.items():
        result = forecast_one_origin(panel, origin)
        result["window"] = window
        forecasts.append(result)
    return pd.concat(forecasts, ignore_index=True)


def _wape(actual: pd.Series, forecast: pd.Series) -> float:
    return 100 * (forecast - actual).abs().sum() / actual.sum()


def _bias(actual: pd.Series, forecast: pd.Series) -> float:
    return 100 * (forecast - actual).sum() / actual.sum()


def evaluate(
    forecasts: pd.DataFrame, panel: pd.DataFrame, output_dir: Path
) -> dict[str, pd.DataFrame]:
    output_dir.mkdir(parents=True, exist_ok=True)

    score_rows = []
    for window in BACKTEST_ORIGINS:
        subset = forecasts[forecasts["window"].eq(window)]
        for model in MODELS:
            score_rows.append(
                {
                    "window": window,
                    "model": model,
                    "WAPE_%": _wape(subset["sales"], subset[model]),
                    "bias_%": _bias(subset["sales"], subset[model]),
                }
            )
    scores = pd.DataFrame(score_rows)

    test = forecasts[forecasts["window"].eq("test")]
    weekly_rows = []
    for week, group in test.groupby("forecast_week"):
        for model in MODELS:
            weekly_rows.append(
                {
                    "week": week,
                    "model": model,
                    "WAPE_%": _wape(group["sales"], group[model]),
                }
            )
    weekly = pd.DataFrame(weekly_rows)

    test_origin = BACKTEST_ORIGINS["test"]
    recent_volume = (
        panel[
            panel["date"].between(
                test_origin - pd.Timedelta(days=RECENT_LEVEL_DAYS),
                test_origin - pd.Timedelta(days=1),
            )
        ]
        .groupby(["store_nbr", "family"], observed=True)["sales"]
        .sum()
        .sort_values(ascending=False)
    )
    cumulative_share = recent_volume.cumsum() / recent_volume.sum()
    abc = pd.cut(
        cumulative_share,
        bins=[0, 0.80, 0.95, 1.0],
        labels=["A", "B", "C"],
        include_lowest=True,
    ).rename("abc").reset_index()
    test_abc = test.merge(abc, on=["store_nbr", "family"], how="left")
    abc_rows = []
    for segment, group in test_abc.groupby("abc", observed=True):
        abc_rows.append(
            {
                "segment": segment,
                "series": group.groupby(["store_nbr", "family"], observed=True).ngroups,
                "sales_share_%": 100 * group["sales"].sum() / test["sales"].sum(),
                "WAPE_%": _wape(group["sales"], group["calendar_adjusted"]),
            }
        )
    abc_summary = pd.DataFrame(abc_rows)

    score_plot = scores.pivot(index="window", columns="model", values="WAPE_%")
    ax = score_plot[MODELS].plot.bar(figsize=(8, 4), rot=0)
    ax.set(title="Walk-forward forecast performance", ylabel="WAPE (%)", xlabel="")
    ax.figure.tight_layout()
    ax.figure.savefig(output_dir / "03_backtest_wape.png", dpi=150)
    plt.close(ax.figure)

    weekly_plot = weekly.pivot(index="week", columns="model", values="WAPE_%")
    ax = weekly_plot[MODELS].plot(marker="o", figsize=(7, 4))
    ax.set(
        title="Final test: error increases with forecast horizon",
        xlabel="forecast week",
        ylabel="WAPE (%)",
        xticks=[1, 2, 3, 4],
    )
    ax.figure.tight_layout()
    ax.figure.savefig(output_dir / "04_test_wape_by_week.png", dpi=150)
    plt.close(ax.figure)

    return {"scores": scores, "weekly": weekly, "abc": abc_summary}


def print_evaluation(tables: dict[str, pd.DataFrame]) -> None:
    scores = tables["scores"]
    print("\nWALK-FORWARD RESULTS: WAPE (%)")
    print("--------------------------------")
    print(scores.pivot(index="model", columns="window", values="WAPE_%").round(2))
    print("\nBIAS (%)")
    print("--------")
    print(scores.pivot(index="model", columns="window", values="bias_%").round(2))
    print("\nFINAL TEST: WAPE BY FORECAST WEEK")
    print("---------------------------------")
    print(tables["weekly"].pivot(index="week", columns="model", values="WAPE_%").round(2))
    print("\nFINAL TEST: BUSINESS VOLUME SEGMENTS")
    print("------------------------------------")
    print(tables["abc"].round(1).to_string(index=False))

