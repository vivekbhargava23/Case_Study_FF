# %% Cell 1 — Setup: calendar design for any dates, rolling 28-day origins
# Why: Step 5 of PLAN.md. Does the econometric model beat simple benchmarks on the actual task —
# a 28-day forecast — and do its forecasts behave as Step 2 predicts at longer horizons?
# Every model is re-estimated at each origin on data before it only. Calendar terms are known in
# advance (date, holiday file); promotions and oil are not used.
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.statespace.sarimax import SARIMAX
warnings.filterwarnings("ignore")

y = pd.read_csv("outputs/series_daily.csv", parse_dates=["date"], index_col="date").asfreq("D")
arma = pd.read_csv("outputs/arma_choice.csv").set_index("series")
hol = pd.read_csv("data/holidays_events.csv", parse_dates=["date"])
nat_off_dates = hol.loc[(hol["locale"] == "National") & ~hol["transferred"]
                        & hol["type"].isin(["Holiday", "Transfer", "Bridge"]), "date"]

def design(dates):
    """Calendar regressors of 09_calendar_regression.py for any dates (history or future)."""
    X = pd.DataFrame(index=dates)
    X["const"] = 1.0
    for k in range(1, 7):                                            # Monday is the base
        X[f"wd{k}"] = (dates.dayofweek == k).astype(float)
    for m in range(2, 13):                                           # January is the base
        X[f"m{m}"] = (dates.month == m).astype(float)
    X["t"] = (dates - pd.Timestamp("2013-01-01")).days / 365.25
    X["m15"] = (dates.day <= 5).astype(float)
    X["quake"] = ((dates >= "2016-04-17") & (dates <= "2016-04-22")).astype(float)
    X["nat_off"] = dates.isin(nat_off_dates).astype(float)
    X["pre_xmas"] = ((dates.month == 12) & dates.day.isin([21, 22, 23, 24])).astype(float)
    return X

H = 28
origins = pd.date_range(end="2017-07-19", periods=6, freq=f"{H}D")    # last window ends 2017-08-15
print("Forecast windows:", [f"{o.date()}..{(o + pd.Timedelta(days=H-1)).date()}" for o in origins])

# %% Cell 2 — Rolling-origin forecasts for five models
def forecasts(c, origin):
    """All five models' 28-day point forecasts (and 80% intervals where a model gives them)."""
    hist = y[c].loc[:origin - pd.Timedelta(days=1)].loc["2013-01-02":]
    future = pd.date_range(origin, periods=H, freq="D")
    lh, Xh, Xf = np.log(hist), design(hist.index), design(future)
    out = pd.DataFrame(index=future)
    last_weeks = [hist.iloc[-7 * k:len(hist) - 7 * (k - 1)].values for k in range(1, 5)]
    out["seasonal naive"] = np.tile(pd.Series(last_weeks[0]).ffill().bfill().values, 4)
    out["4-week weekday mean"] = np.tile(np.nanmean(last_weeks, axis=0), 4)
    ols = sm.OLS(lh, Xh, missing="drop").fit()
    out["calendar regression"] = np.exp(ols.predict(Xf))
    p, d_, q, P, D, Q = arma.loc[c]
    start = np.r_[ols.params.values, [0.1] * (p + q + P), ols.mse_resid]
    reg = SARIMAX(lh, exog=Xh, order=(p, d_, q), seasonal_order=(P, D, Q, 7)).fit(
        start_params=start, disp=False, maxiter=500, method="lbfgs")
    air = SARIMAX(lh, order=(0, 1, 1), seasonal_order=(0, 1, 1, 7)).fit(disp=False)
    for name, fc in [("regression + ARMA errors", reg.get_forecast(H, exog=Xf)),
                     ("airline SARIMA", air.get_forecast(H))]:
        ci = fc.conf_int(alpha=0.2)                                  # 80% interval, log scale
        out[name] = np.exp(fc.predicted_mean.values)                 # exp(mean log) = median forecast
        out[name + " lo"], out[name + " hi"] = np.exp(ci.iloc[:, 0].values), np.exp(ci.iloc[:, 1].values)
    return out

runs = []
for c in y:
    for o in origins:
        f = forecasts(c, o)
        f["actual"], f["series"], f["origin"] = y[c].reindex(f.index), c, o
        f["horizon week"] = np.arange(H) // 7 + 1
        runs.append(f)
bt = pd.concat(runs).rename_axis("date").reset_index()
bt.to_csv("outputs/backtest_forecasts.csv", index=False)

# %% Cell 3 — Scores: WAPE, bias, interval coverage; and accuracy by horizon week
models = ["seasonal naive", "4-week weekday mean", "calendar regression",
          "regression + ARMA errors", "airline SARIMA"]
ok = bt.dropna(subset=["actual"])
rows = []
for (c, m) in [(c, m) for c in y for m in models]:
    s = ok[ok["series"] == c]
    err = s[m] - s["actual"]
    cover = (((s["actual"] >= s[m + " lo"]) & (s["actual"] <= s[m + " hi"])).mean()
             if m + " lo" in s else np.nan)
    rows.append([c, m, 100 * err.abs().sum() / s["actual"].sum(), 100 * err.sum() / s["actual"].sum(),
                 100 * cover])
score = pd.DataFrame(rows, columns=["series", "model", "WAPE %", "bias %", "80% PI coverage %"]).round(1)
print(f"Pooled over {len(origins)} windows x {H} days:")
print(score.to_string(index=False), "\n")

by_week = pd.DataFrame({m: ok.groupby(["series", "horizon week"]).apply(
    lambda s: 100 * (s[m] - s["actual"]).abs().sum() / s["actual"].sum()) for m in models}).round(1)
print("WAPE % by week of the forecast horizon:")
print(by_week.to_string())

# %% Cell 4 — The final 28-day forecast after the data ends, and how the two ARIMA views differ
# One figure: last 8 weeks of data, then 2017-08-16..2017-09-12 from the regression with ARMA
# errors (trend-stationary: bands settle) and the airline model (unit roots: bands keep widening).
origin = pd.Timestamp("2017-08-16")
fig, ax = plt.subplots(2, 1, figsize=(11, 7))
final = []
for j, c in enumerate(y):
    f = forecasts(c, origin)
    ax[j].plot(y[c].loc["2017-06-20":], color="black", lw=1, label="actual")
    for name, col in [("regression + ARMA errors", "tab:blue"), ("airline SARIMA", "tab:orange")]:
        ax[j].plot(f[name], color=col, label=name)
        ax[j].fill_between(f.index, f[name + " lo"], f[name + " hi"], color=col, alpha=0.15)
    ax[j].set_title(f"{c}: 28-day forecast with 80% intervals")
    final.append(f[["regression + ARMA errors", "regression + ARMA errors lo",
                    "regression + ARMA errors hi"]].assign(series=c))
    width = (f["airline SARIMA hi"] / f["airline SARIMA lo"]).iloc[[0, 6, 13, 20, 27]].round(2).tolist()
    width_r = (f["regression + ARMA errors hi"] / f["regression + ARMA errors lo"]).iloc[[0, 6, 13, 20, 27]].round(2).tolist()
    print(f"{c}: 80% interval hi/lo ratio at days 1, 7, 14, 21, 28 — regression+ARMA {width_r}, airline {width}")
ax[0].legend(fontsize=8)
fig.tight_layout()
fig.savefig("outputs/fig_step5_forecast.png", dpi=120)
pd.concat(final).rename_axis("date").reset_index().to_csv("outputs/forecast_next_28_days.csv", index=False)
print("Saved outputs/forecast_next_28_days.csv")
