#%% Cell 1 — Use the recent year without the anomalous 1 January date
# Why: compare calendar patterns near the forecast origin, without settling closure treatment.
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

context = pd.read_csv("outputs/selected_daily_context.csv", parse_dates=["date"])
recent = context[(context["split"] == "train") &
                 (context["date"] >= pd.Timestamp("2016-08-16"))].copy()
recent = recent[recent["sales"].notna()]
recent = recent[~((recent["date"].dt.month == 1) & (recent["date"].dt.day == 1))]

#%% Cell 2 — Compare transparent, in-sample log-sales projections
# Why: test whether days 1–5 describe timing better than a payday-date flag.
results = []
for name, series in recent.groupby("series"):
    series = series.sort_values("date")
    log_sales = np.log1p(series["sales"])
    weekday = pd.get_dummies(series["weekday"], drop_first=True, dtype=float)
    other_terms = pd.DataFrame({
        "trend_days": (series["date"] - series["date"].min()).dt.days,
        "national_day_off": series["national_day_off"].astype(int),
        "additional_holiday": series["additional_holiday"].astype(int),
        "promotion_relative_to_mean": (series["promotion_items"] /
                                       series["promotion_items"].mean())
    }, index=series.index)
    payday = series["payday"].astype(int).rename("payday")
    month_start = series["date"].dt.day.le(5).astype(int).rename("days_1_to_5")
    designs = {"weekday only": weekday,
               "context + payday": pd.concat([weekday, other_terms, payday], axis=1),
               "context + days 1–5": pd.concat([weekday, other_terms, month_start], axis=1)}
    for label, features in designs.items():
        fit = LinearRegression().fit(features, log_sales)
        residual = pd.Series(log_sales.to_numpy() - fit.predict(features),
                             index=series["date"]).asfreq("D")
        results.append({"series": name, "design": label, "days": len(series),
                        "in_sample_R2": fit.score(features, log_sales),
                        "residual_lag7_corr": residual.autocorr(lag=7)})

#%% Cell 3 — Save the comparison for review
# Why: fitted values and R² here describe the sample; they are not forecast scores.
comparison = pd.DataFrame(results)
Path("outputs").mkdir(exist_ok=True)
comparison.to_csv("outputs/calendar_projection.csv", index=False)
print(comparison.round(3).to_string(index=False))
