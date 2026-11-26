#%% Cell 1 — Read the three daily series on a calendar index
# Why: a seven-day lag must mean seven calendar days, even across absent 25 December rows.
from pathlib import Path
import numpy as np
import pandas as pd

context = pd.read_csv("outputs/selected_daily_context.csv", parse_dates=["date"])
train = context[context["split"] == "train"]
assert not train.duplicated(["date", "series"]).any()

#%% Cell 2 — Compare scale and weekly dependence with and without 1 January
# Why: store-wide near-zero sales can dominate these checks; fixed aggregates already omit 1 January.
results = []
for name, group in train.groupby("series"):
    sales = group.set_index("date")["sales"].asfreq("D")
    jan1 = (sales.index.month == 1) & (sales.index.day == 1)
    without_jan1 = sales.mask(jan1)
    log_sales = np.log1p(sales)
    log_without_jan1 = np.log1p(without_jan1)
    log_change = log_without_jan1.diff()
    # Descriptive full-sample adjustment; a forecast model must relearn this in each fold.
    weekday_mean_change = log_change.groupby(log_change.index.dayofweek).transform("mean")
    weekday_adjusted_change = log_change - weekday_mean_change

    # Monthly mean–SD correlation is a simple variance diagnostic, not a formal test.
    level_months = without_jan1.resample("MS").agg(["mean", "std"])
    log_months = log_without_jan1.resample("MS").agg(["mean", "std"])
    prior_mean = sales.loc["2015-08-16":"2016-08-15"].mean()
    recent_mean = sales.loc["2016-08-16":"2017-08-15"].mean()
    results.append({
        "series": name,
        "recent/prior daily mean": recent_mean / prior_mean,
        "monthly mean-SD corr, level": level_months["mean"].corr(level_months["std"]),
        "monthly mean-SD corr, log": log_months["mean"].corr(log_months["std"]),
        "lag-7 corr of log change, as observed": log_sales.diff().autocorr(lag=7),
        "lag-7 corr of log change, Jan 1 aside": log_change.autocorr(lag=7),
        "lag-7 corr after weekday adjustment": weekday_adjusted_change.autocorr(lag=7)
    })

#%% Cell 3 — Save and report the small table for review
# Why: every number used in the interpretation should be reproducible from this script.
diagnostics = pd.DataFrame(results).set_index("series")
Path("outputs").mkdir(exist_ok=True)
diagnostics.to_csv("outputs/series_diagnostics.csv")
print("Missing or set-aside calendar values per series:",
      {name: int(group.set_index("date")["sales"].asfreq("D").isna().sum())
       for name, group in train.groupby("series")})
print(diagnostics.round(3).to_string())
