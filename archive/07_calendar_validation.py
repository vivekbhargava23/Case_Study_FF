#%% Cell 1 — Set seven historical four-week forecast origins
# Why: test calendar timing on future days, not by in-sample R².
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

context = pd.read_csv("outputs/selected_daily_context.csv", parse_dates=["date"])
origins = pd.date_range("2017-01-18", periods=7, freq="28D")
observed = context[(context["split"] == "train") & context["sales"].notna()].copy()
observed = observed[~((observed["date"].dt.month == 1) &
                      (observed["date"].dt.day == 1))]

# Check that the 40-store cohort was already identifiable before every 2017 origin.
status = pd.read_parquet("outputs/panel.parquet", columns=[
    "date", "store_nbr", "split", "first_pos_sale", "store_zero_day"])
status = status[status["split"] == "train"].drop_duplicates(["date", "store_nbr"])
full = status.groupby("store_nbr").agg(first=("first_pos_sale", "first"),
                                        zero_days=("store_zero_day", "sum"))
early = status[status["date"] <= pd.Timestamp("2016-12-31")].groupby("store_nbr").agg(
    first=("first_pos_sale", "first"), zero_days=("store_zero_day", "sum"))
full_ids = set(full[(full["first"] <= pd.Timestamp("2013-01-31")) &
                    (full["zero_days"] <= 10)].index)
early_ids = set(early[(early["first"] <= pd.Timestamp("2013-01-31")) &
                      (early["zero_days"] <= 10)].index)
assert full_ids == early_ids and len(early_ids) == 40

#%% Cell 2 — Forecast each window using only its preceding year
# Why: compare an origin-safe four-week weekday mean with two calendar timing terms.
results = []
for name, series in observed.groupby("series"):
    series = series.sort_values("date")
    weekday = pd.get_dummies(series["weekday"], drop_first=True, dtype=float)
    common = weekday.copy()
    common["trend_days"] = (series["date"] - series["date"].min()).dt.days
    common["national_day_off"] = series["national_day_off"].astype(int)
    common["additional_holiday"] = series["additional_holiday"].astype(int)
    common["local_day_off"] = series["local_day_off"].fillna(False).astype(int)

    for origin in origins:
        history = series[(series["date"] >= origin - pd.Timedelta(days=365)) &
                         (series["date"] < origin)]
        target = series[(series["date"] >= origin) &
                        (series["date"] < origin + pd.Timedelta(days=28))]
        assert len(target) == 28
        assert history["date"].max() < target["date"].min()

        baseline = []
        for date in target["date"]:
            same_weekday = history[history["date"].dt.dayofweek == date.dayofweek]
            baseline.append(same_weekday["sales"].tail(4).mean())
        forecasts = {"four-week weekday mean": np.array(baseline)}

        for label, timing in [("calendar + payday", series["payday"].astype(int)),
                              ("calendar + days 1–5", series["date"].dt.day.le(5).astype(int))]:
            features = common.assign(timing=timing)
            fit = LinearRegression().fit(features.loc[history.index],
                                         np.log1p(history["sales"]))
            forecasts[label] = np.expm1(fit.predict(features.loc[target.index])).clip(0)

        actual = target["sales"].to_numpy()
        for label, predicted in forecasts.items():
            results.append({"series": name, "origin": origin.date(), "method": label,
                            "absolute_error": np.abs(predicted - actual).sum(),
                            "signed_error": (predicted - actual).sum(),
                            "actual_sales": actual.sum(), "days": len(actual)})

#%% Cell 3 — Report size and direction of error across the seven windows
# Why: WAPE measures units missed; signed bias shows over- versus under-forecasting.
windows = pd.DataFrame(results)
summary = windows.groupby(["series", "method"], as_index=False)[
    ["absolute_error", "signed_error", "actual_sales", "days"]].sum()
summary["WAPE"] = summary["absolute_error"] / summary["actual_sales"]
summary["bias"] = summary["signed_error"] / summary["actual_sales"]
Path("outputs").mkdir(exist_ok=True)
windows.to_csv("outputs/calendar_validation_windows.csv", index=False)
summary.to_csv("outputs/calendar_validation_summary.csv", index=False)
print("Origins:", [date.date() for date in origins])
print(summary[["series", "method", "days", "WAPE", "bias"]].round(3).to_string(index=False))
