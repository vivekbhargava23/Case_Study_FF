# %% Cell 1 — The two modelling series on the full daily calendar
# Why: Steps 1-2 of PLAN.md. GROCERY I and MEATS fixed-composition aggregates (40 stores,
# from 01_data_audit cell 5). The target is sales on days all 40 stores trade; on 25 Dec
# (absent), 1 Jan (all 40 at zero) and dates where a store is at zero, demand is unobserved,
# so those days are set to missing — nothing is filled here.
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.tsa.stattools import adfuller, kpss
warnings.filterwarnings("ignore", module="statsmodels")   # version-change and p-value-table notices

agg = pd.read_csv("outputs/fixed_aggregates.csv", parse_dates=["date"])
panel = pd.read_parquet("outputs/panel.parquet",
                        columns=["date", "store_nbr", "split", "first_pos_sale", "before_first_sale", "store_zero_day"])

# Re-derive the 40-store set exactly as in 01_data_audit cell 5, then count trading stores per date
store_days = panel[panel["split"] == "train"].drop_duplicates(["date", "store_nbr"])
first_sale = store_days.groupby("store_nbr")["first_pos_sale"].first()
zero_days = store_days.groupby("store_nbr")["store_zero_day"].sum()
fixed_stores = first_sale[(first_sale <= "2013-01-31") & (zero_days <= 10)].index
assert len(fixed_stores) == 40
trading = store_days[store_days["store_nbr"].isin(fixed_stores)
                     & ~store_days["store_zero_day"] & ~store_days["before_first_sale"]]
n_trading = trading.groupby("date").size()

calendar = pd.date_range("2013-01-01", "2017-08-15", freq="D")
y = agg.pivot(index="date", columns="family", values="sales_clean").reindex(calendar)
y.columns = ["grocery", "meats"]
n_trading = n_trading.reindex(calendar, fill_value=0)
y[n_trading < 40] = np.nan
print("Calendar days:", len(y), "| missing (target unobserved):", y["grocery"].isna().sum())
print("  absent / all-zero (25 Dec, 1 Jan):", ((n_trading == 0)).sum(),
      "| partial (1-39 stores):", ((n_trading > 0) & (n_trading < 40)).sum())
print("  partial dates:", [d.date() for d in y.index[(n_trading > 0) & (n_trading < 40)]])
y.rename_axis("date").to_csv("outputs/series_daily.csv")
pd.Series(fixed_stores, name="store_nbr").to_csv("outputs/fixed_stores.csv", index=False)

# %% Cell 2 — Step 1: does variability grow with the level, and is the weekly pattern stable?
logy = np.log(y)
roll = lambda s, f: getattr(s.rolling(28, min_periods=20), f)()
scale = pd.DataFrame({
    "corr(mean, sd) in levels": [roll(y[c], "mean").corr(roll(y[c], "std")) for c in y],
    "corr(mean, sd) in logs": [roll(logy[c], "mean").corr(roll(logy[c], "std")) for c in y]},
    index=y.columns).round(2)
print("Rolling 28-day mean vs SD:\n", scale, "\n")

# Weekday profile per year: mean log deviation from that year's mean, in % (approx.)
dev = logy - logy.groupby(logy.index.year).transform("mean")
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
fig, ax = plt.subplots(2, 2, figsize=(12, 7))
for j, c in enumerate(y):
    ax[0, j].plot(y[c], lw=0.4, color="grey")
    ax[0, j].plot(roll(y[c], "mean"), color="black")
    ax[0, j].set_title(f"{c}: daily sales and 28-day mean")
    profile = (dev[c].groupby([dev.index.year, dev.index.dayofweek]).mean() * 100).unstack()
    profile.columns = days
    print(f"{c}: weekday profile by year (% vs year mean)\n", profile.round(0), "\n")
    for yr, row in profile.iterrows():
        ax[1, j].plot(days, row.values, marker="o", label=yr)
    ax[1, j].axhline(0, color="grey", lw=0.5)
    ax[1, j].set_title(f"{c}: weekday profile by year (%)")
ax[1, 0].legend(fontsize=8)
fig.tight_layout()
fig.savefig("outputs/fig_step1_series.png", dpi=120)

# %% Cell 3 — Step 2: integration order (ADF and KPSS), with two ways of filling the gaps
# Both tests need consecutive days. Diagnostic sample only: (a) same weekday one/two weeks
# earlier, (b) linear interpolation in logs. Weekday means are removed first (deterministic
# seasonal dummies do not change the asymptotic Dickey-Fuller distribution); constant and
# trend are in the test regressions ("ct"). ADF H0: unit root. KPSS H0: trend-stationary.
# ADF lag length by AIC up to 56 days (8 weeks): with a 21-day cap AIC chose the cap itself.
# KPSS p-values are table-interpolated and capped at 0.10 ("0.1" means >= 0.10).
results = []
for c in y:
    x = logy[c].loc["2013-01-02":]                       # 2013-01-01 has no earlier week to borrow from
    fills = {"same weekday earlier": x.fillna(x.shift(7)).fillna(x.shift(14)),
             "linear interpolation": x.interpolate()}
    for name, xf in fills.items():
        assert xf.notna().all()
        resid = xf - xf.groupby(xf.index.dayofweek).transform("mean")
        adf_stat, adf_p, adf_lags, *_ = adfuller(resid, maxlag=56, regression="ct", autolag="AIC")
        kpss_stat, kpss_p, *_ = kpss(resid, regression="ct", nlags="auto")
        results.append([c, name, round(adf_stat, 2), round(adf_p, 3), adf_lags, round(kpss_stat, 3), kpss_p])
print(pd.DataFrame(results, columns=["series", "gap fill", "ADF stat", "ADF p", "lags",
                                     "KPSS stat", "KPSS p"]).to_string(index=False))
