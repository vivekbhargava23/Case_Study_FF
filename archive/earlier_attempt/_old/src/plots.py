"""Create the small set of decision-relevant figures."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


MODEL_LABELS = {
    "previous_28_days": "Previous 28 days",
    "last_week_repeated": "Last week repeated",
    "four_week_weekday_mean": "4-week weekday mean",
}


def _save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_sales_concentration(data: pd.DataFrame, path: Path) -> None:
    top = data.head(12).copy()
    top["family"] = top["family"].astype(str)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=top, x="share", y="family", color="#2a6f97", ax=ax)
    ax.set(xlabel="Share of all recorded sales", ylabel="", title="Demand is concentrated in a few families")
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    _save(fig, path)


def plot_weekday_pattern(data: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.barplot(data=data, x="weekday", y="mean_index", color="#4d908e", ax=ax)
    ax.axhline(100, color="black", linewidth=1)
    ax.set(xlabel="", ylabel="Demand index (average day = 100)", title="Weekly seasonality supports weekday-aware baselines")
    ax.tick_params(axis="x", rotation=25)
    _save(fig, path)


def plot_structural_change(data: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(data["month"], data["zero_rate"], color="#d1495b", label="Zero-sales share")
    ax.set(ylabel="Zero-sales share", xlabel="", title="The history contains major structural change")
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax2 = ax.twinx()
    ax2.plot(data["month"], data["active_stores"], color="#2a6f97", label="Stores with sales")
    ax2.set_ylabel("Stores with positive sales")
    lines = ax.lines + ax2.lines
    ax.legend(lines, [line.get_label() for line in lines], loc="best")
    _save(fig, path)


def plot_model_comparison(by_week: pd.DataFrame, path: Path) -> None:
    x = by_week.copy()
    x["model_label"] = x["model"].map(MODEL_LABELS)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, split, title in zip(axes, ["development_2", "final_test"], ["Development window 2", "Untouched final test"]):
        sns.lineplot(data=x[x["split"] == split], x="forecast_week", y="wape", hue="model_label", marker="o", ax=ax)
        ax.set(title=title, xlabel="Forecast week", ylabel="WAPE")
        ax.yaxis.set_major_formatter(lambda value, _: f"{value:.0%}")
        ax.get_legend().set_title("")
    fig.suptitle("Accuracy varies by model and forecast horizon", y=1.02)
    _save(fig, path)


def plot_forecast_example(predictions: pd.DataFrame, path: Path) -> None:
    final = predictions[(predictions["split"] == "final_test") & (predictions["model"] == "four_week_weekday_mean")].copy()
    scores = final.groupby(["store_nbr", "family"], observed=True).apply(
        lambda g: np.abs(g["prediction"] - g["sales"]).sum() / g["sales"].sum() if g["sales"].sum() else np.nan,
        include_groups=False,
    ).rename("wape").dropna().reset_index()
    volume = final.groupby(["store_nbr", "family"], observed=True)["sales"].sum().rename("volume").reset_index()
    scores = scores.merge(volume, on=["store_nbr", "family"])
    eligible = scores[scores["volume"] >= scores["volume"].quantile(0.75)]
    chosen = pd.concat([eligible.nsmallest(1, "wape").assign(example="Lower-error example"), eligible.nlargest(1, "wape").assign(example="Higher-error example")])
    sample = final.merge(chosen[["store_nbr", "family", "example"]], on=["store_nbr", "family"])
    long = pd.concat([
        sample[["date", "store_nbr", "family", "example", "sales"]].rename(columns={"sales": "value"}).assign(series="Actual"),
        sample[["date", "store_nbr", "family", "example", "prediction"]].rename(columns={"prediction": "value"}).assign(series="Forecast"),
    ])
    long["panel"] = long["example"] + ": store " + long["store_nbr"].astype(str) + ", " + long["family"].astype(str)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for ax, panel in zip(axes, long["panel"].drop_duplicates()):
        sns.lineplot(data=long[long["panel"] == panel], x="date", y="value", hue="series", ax=ax)
        ax.set(title=panel, xlabel="", ylabel="Sales")
        ax.get_legend().set_title("")
    fig.suptitle("A simple seasonal forecast has clear success and failure modes", y=1.01)
    _save(fig, path)


def create_figures(eda: dict[str, pd.DataFrame], evaluations: dict[str, pd.DataFrame], predictions: pd.DataFrame, figure_dir: str | Path) -> None:
    figure_dir = Path(figure_dir)
    figure_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    plot_sales_concentration(eda["sales_concentration"], figure_dir / "01_sales_concentration.png")
    plot_weekday_pattern(eda["weekday_profile"], figure_dir / "02_weekday_pattern.png")
    plot_structural_change(eda["structural_summary"], figure_dir / "03_structural_change.png")
    plot_model_comparison(evaluations["by_week"], figure_dir / "04_model_horizon_comparison.png")
    plot_forecast_example(predictions, figure_dir / "05_forecast_examples.png")
