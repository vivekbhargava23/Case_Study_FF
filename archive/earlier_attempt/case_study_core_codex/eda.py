"""Only the exploratory outputs that directly support modelling decisions."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from data_prep import SAMPLE_START


def create_essential_eda(panel: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    # Figure 1: why the early history is not used for model fitting.
    month = panel["date"].dt.to_period("M").dt.to_timestamp()
    quality_excluded = ~panel["observation_type"].isin(["positive", "observed_zero"])
    excluded = quality_excluded.groupby(month).mean().mul(100)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(excluded.index, excluded.values, color="tab:red", lw=1.5)
    ax.axvline(SAMPLE_START, color="black", ls="--", label="modelling sample starts")
    ax.set(title="Rows excluded from model fitting", ylabel="share of rows (%)", xlabel="")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "01_data_quality.png", dpi=150)
    plt.close(fig)

    # Figure 2: weekday seasonality.  The forecast handles this by comparing
    # each target day with the same weekdays in the preceding four weeks.
    usable = panel[panel["use_in_fit"]]
    daily = usable.groupby("date")["sales"].sum()
    weekday_index = daily.groupby(daily.index.dayofweek).mean() / daily.mean()
    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(weekday_names, weekday_index.reindex(range(7)))
    ax.axhline(1, color="black", lw=0.8)
    ax.set(title="Recurring weekday pattern", ylabel="sales index (average day = 1)")
    fig.tight_layout()
    fig.savefig(output_dir / "02_weekday_pattern.png", dpi=150)
    plt.close(fig)


def print_eda_summary(panel: pd.DataFrame) -> None:
    usable = panel[panel["use_in_fit"]]
    intermittent = (
        usable["sales"]
        .eq(0)
        .groupby(usable["family"], observed=True)
        .mean()
        .sort_values(ascending=False)
    )
    print("\nMOST INTERMITTENT FAMILIES")
    print("--------------------------")
    print(intermittent.head(8).mul(100).round(1).rename("zero_days_%").to_string())

