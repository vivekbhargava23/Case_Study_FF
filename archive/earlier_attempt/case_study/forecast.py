# forecast.py - validation, benchmarks, model, error analysis, forecast (README steps 5, 6, 11, 12, 13, 14)
#
#   Step 5   validation design and metrics
#   Engine   forecasts for all windows and methods
#   Step 6   benchmarks
#   Step 11  component-wise model selection
#   Step 12  error analysis: forecast week, family, volume class
#   Step 13  28-day forecast with 80% band
#   Step 14  asymmetric error weighting
#
# Input: output/panel.pkl (build_data.py). Output: output/forecast_next_28_days.csv.

#%% Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 40)

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
DATA_DIR = os.path.join(HERE, "..", "data")
OUT_DIR = os.path.join(HERE, "output")
panel = pd.read_pickle(os.path.join(OUT_DIR, "panel.pkl"))
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])

SAMPLE_START = "2015-07-01"
QUAKE_SURGE = ("2016-04-17", "2016-04-22")
HOL_COLS = ["hol_national", "hol_local", "pre_christmas", "mothers_day"]

#%% Step 5. Validation design and metrics
# Rolling origin: each window is forecast using only data before its start date. No random split.
#   dev1, dev2: method comparison and component selection
#   test:       evaluated once, after selection
#   final:      forecast after the end of the data (no actuals)
HORIZON = 28
WINDOWS = {"dev1": "2017-05-24", "dev2": "2017-06-21", "test": "2017-07-19", "final": "2017-08-16"}
for w, s in WINDOWS.items():
    print(f"{w:6s} {s} .. {(pd.Timestamp(s) + pd.Timedelta(days=HORIZON - 1)).date()}")

# Metrics over all store x family x day cells:
#   WAPE = sum|forecast - actual| / sum actual   (defined with zero actuals; volume-weighted)
#   bias = sum(forecast - actual) / sum actual   (> 0: over-forecast, < 0: under-forecast)
# Reported per window, per forecast week and per segment.


def wape(g, col):
    return 100 * (g[col] - g["sales"]).abs().sum() / g["sales"].sum()


def bias(g, col):
    return 100 * (g[col] - g["sales"]).sum() / g["sales"].sum()


#%% Engine 1: inputs for the calendar indices
# National and store daily totals; zero totals and Jan 1 (stores closed) set to missing.
national = panel.groupby("date")["sales"].sum(min_count=1)
national = national.where(national > 0)
national[(national.index.month == 1) & (national.index.day == 1)] = np.nan
store_tot = panel.groupby(["store_nbr", "date"])["sales"].sum(min_count=1).unstack("store_nbr")
store_tot = store_tot.where(store_tot > 0)
store_tot[(store_tot.index.month == 1) & (store_tot.index.day == 1)] = np.nan
nat_dates = panel.loc[panel["hol_national"] == 1, "date"].unique()
xmas_dates = panel.loc[panel["pre_christmas"] == 1, "date"].unique()
mothers_dates = panel.loc[panel["mothers_day"] == 1, "date"].unique()
local_pairs = panel.loc[panel["hol_local"] == 1, ["store_nbr", "date"]].drop_duplicates()

#%% Engine 2: rows for the 28 days after the data ends
# Weekday, day of month and holidays are known in advance; holiday matching as in build_data.py, cell 1.4.
future_days = pd.date_range(WINDOWS["final"], periods=HORIZON)
future = pd.MultiIndex.from_product([stores["store_nbr"].sort_values(), sorted(panel["family"].unique()), future_days],
                                    names=["store_nbr", "family", "date"]).to_frame(index=False)
future = future.merge(panel.drop_duplicates("store_nbr")[["store_nbr", "region"]].astype({"region": str}), on="store_nbr")
future["dow"] = future["date"].dt.dayofweek
future["dom"] = future["date"].dt.day
hol = holidays[~holidays["transferred"] & holidays["date"].isin(future_days)]
nat = hol[hol["locale"] == "National"].merge(stores[["store_nbr"]], how="cross")
reg = hol[hol["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = hol[hol["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
fut_hol = pd.concat([nat, reg, loc], ignore_index=True)
print("holidays in the forecast period:\n", fut_hol[["date", "store_nbr", "locale", "description"]])
fut_hol["hol_national"] = ((fut_hol["locale"] == "National") & fut_hol["type"].isin(["Holiday", "Transfer", "Bridge"])).astype(int)
fut_hol["hol_local"] = ((fut_hol["locale"] != "National") & fut_hol["type"].isin(["Holiday", "Transfer"])).astype(int)
fut_hol["pre_christmas"] = fut_hol["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"]).astype(int)
fut_hol["mothers_day"] = ((fut_hol["type"] == "Event") & (fut_hol["description"] == "Dia de la Madre")).astype(int)
fut_hol = fut_hol.groupby(["date", "store_nbr"])[HOL_COLS].max().reset_index()
future = future.merge(fut_hol, on=["date", "store_nbr"], how="left")
future[HOL_COLS] = future[HOL_COLS].fillna(0).astype(int)
future["sales"] = np.nan
future["use_in_fit"] = 0
cols = ["store_nbr", "family", "date", "region", "dow", "dom", "sales", "use_in_fit"] + HOL_COLS
panel_fc = pd.concat([panel[cols].astype({"family": str, "region": str}), future[cols]], ignore_index=True)

#%% Engine 3: forecasts for every window and method
# Methods (inputs: data before the window start only):
#   naive_28d_mean   mean daily sales of the last 28 days
#   naive_last_week  same weekday, last week
#   baseline         mean of the last 4 same weekdays
#   +paycycle        baseline; day-of-month index divided out of history, applied to the target day
#   +holidays        +paycycle; holiday indices divided out of history, applied to the target day
#   +season          +holidays x seasonal step (family x region, same window one year earlier)
# Weekday and day-of-month indices: medians; day-of-month index clipped to [0.80, 1.25].
results = []
for window, start in WINDOWS.items():
    start = pd.Timestamp(start)
    end = start + pd.Timedelta(days=HORIZON - 1)
    last = start - pd.Timedelta(days=1)

    # Pay-cycle index: national sales / centred 28-day average, weekday removed, median by day of month.
    # The series is cut at the window start first, so no later day enters.
    nat = national.loc[SAMPLE_START:last]
    ratio = nat / nat.rolling(28, center=True, min_periods=20).mean()
    ratio = ratio[~ratio.index.isin(nat_dates) & ~((ratio.index >= QUAKE_SURGE[0]) & (ratio.index <= QUAKE_SURGE[1]))]
    weekday_idx = ratio.groupby(ratio.index.dayofweek).median()
    dom_idx = (ratio / weekday_idx.values[ratio.index.dayofweek]).groupby(ratio.index.day).median().clip(0.80, 1.25)

    # Holiday indices: sales on the day / average of the same weekday one week before and after
    vs_nb = nat / (0.5 * (nat.shift(7) + nat.shift(-7)))
    nat_idx = vs_nb[vs_nb.index.isin(nat_dates)].mean()
    xmas_idx = vs_nb[vs_nb.index.isin(xmas_dates)].mean()
    mothers_idx = vs_nb[vs_nb.index.isin(mothers_dates)].mean()
    st = store_tot.loc[SAMPLE_START:last]
    st_vs = (st / (0.5 * (st.shift(7) + st.shift(-7)))).stack().rename("vs_nb").reset_index()
    local_idx = st_vs.merge(local_pairs, on=["store_nbr", "date"])["vs_nb"].mean()

    rows = panel_fc[(panel_fc["date"] >= start - pd.Timedelta(days=HORIZON)) & (panel_fc["date"] <= end)].copy()
    rows["f_pay"] = rows["dom"].map(dom_idx).fillna(1.0)
    rows["f_hol"] = np.select([rows["pre_christmas"] == 1, rows["mothers_day"] == 1, rows["hol_national"] == 1, rows["hol_local"] == 1],
                              [xmas_idx, mothers_idx, nat_idx, local_idx], default=1.0)

    # Seasonal step: last year, average daily sales in the same 28 days / the 28 days before (364 days = 52 weeks back)
    ly = panel_fc[panel_fc["use_in_fit"] == 1].groupby(["family", "region", "date"])["sales"].sum()
    ly_dates = ly.index.get_level_values("date")
    ly_start = start - pd.Timedelta(days=364)
    after = ly[(ly_dates >= ly_start) & (ly_dates < ly_start + pd.Timedelta(days=HORIZON))].groupby(["family", "region"]).mean()
    before = ly[(ly_dates >= ly_start - pd.Timedelta(days=HORIZON)) & (ly_dates < ly_start)].groupby(["family", "region"]).mean()
    step = (after / before).replace([np.inf, -np.inf], np.nan).rename("f_season").reset_index()
    rows = rows.merge(step, on=["family", "region"], how="left")
    rows["f_season"] = rows["f_season"].fillna(1.0)

    # History = demand rows (use_in_fit = 1) in the 28 days before the start; target = 28 days from the start
    hist = rows[(rows["date"] < start) & (rows["use_in_fit"] == 1)]
    target = rows[rows["date"] >= start].copy()
    series_key = pd.MultiIndex.from_frame(target[["store_nbr", "family"]])
    weekday_key = pd.MultiIndex.from_frame(target[["store_nbr", "family", "dow"]])
    by_weekday = [hist["store_nbr"], hist["family"], hist["dow"]]

    def level(values):
        return np.nan_to_num(values.groupby(by_weekday).mean().reindex(weekday_key).values)   # no usable history -> 0

    target["naive_28d_mean"] = np.nan_to_num(hist.groupby(["store_nbr", "family"])["sales"].mean().reindex(series_key).values)
    last_week = hist[hist["date"] >= start - pd.Timedelta(days=7)]
    target["naive_last_week"] = np.nan_to_num(last_week.groupby(["store_nbr", "family", "dow"])["sales"].mean().reindex(weekday_key).values)
    target["baseline"] = level(hist["sales"])
    target["+paycycle"] = level(hist["sales"] / hist["f_pay"]) * target["f_pay"]
    target["+holidays"] = level(hist["sales"] / (hist["f_pay"] * hist["f_hol"])) * target["f_pay"] * target["f_hol"]
    target["+season"] = target["+holidays"] * target["f_season"]
    target["window"] = window
    target["week"] = (target["date"] - start).dt.days // 7 + 1
    results.append(target)

fc = pd.concat(results, ignore_index=True)
backtest = fc[fc["window"] != "final"]
final = fc[fc["window"] == "final"]
test = backtest[backtest["window"] == "test"]

#%% Step 6. Benchmarks
BENCHMARKS = ["naive_28d_mean", "naive_last_week", "baseline"]
bench = pd.DataFrame({m: backtest.groupby("window", sort=False).apply(lambda g: wape(g, m)) for m in BENCHMARKS}).T
print("WAPE %:\n", bench.round(2))
# Result (WAPE % dev1 / dev2 / test): 28-day mean 23.32 / 24.89 / 22.01; last week 16.75 / 17.32 / 17.24;
#         mean of last 4 same weekdays 15.71 / 14.16 / 16.51.
# Decision: mean of last 4 same weekdays = baseline.

#%% Step 11. Component-wise model selection
STEPS = ["baseline", "+paycycle", "+holidays", "+season"]
build = pd.DataFrame({m: backtest.groupby("window", sort=False).apply(lambda g: wape(g, m)) for m in STEPS}).T
build_bias = pd.DataFrame({m: backtest.groupby("window", sort=False).apply(lambda g: bias(g, m)) for m in STEPS}).T
build["dev_mean"] = build[["dev1", "dev2"]].mean(axis=1)
print("WAPE %:\n", build.round(2))
print("bias %:\n", build_bias.round(2))
# Selection rule (fixed before the test column is read): add components in order; keep a component only if it
# lowers the mean WAPE of dev1 and dev2 relative to the previous step.
FINAL = "baseline"
for m in STEPS[1:]:
    if build.loc[m, "dev_mean"] < build.loc[FINAL, "dev_mean"]:
        FINAL = m
    else:
        break
print("chosen model:", FINAL, " | dev mean WAPE:", build["dev_mean"].round(3).to_dict())
# Result: dev mean WAPE baseline 14.94, +paycycle 13.13, +holidays 12.626, +season 12.632 -> chosen: +holidays.
#         Test WAPE: baseline 16.51, +holidays 14.93 (bias +1.66%). +season test WAPE 14.31: not used for selection.

#%% Step 12. Error analysis (test window)
# (a) by forecast week (lead time)
by_week = pd.DataFrame({m: test.groupby("week").apply(lambda g: wape(g, m)) for m in ["baseline", FINAL]})
print(by_week.round(2))
ax = by_week.plot(marker="o", figsize=(7, 4))
ax.set_xticks([1, 2, 3, 4])
ax.set_xlabel("forecast week")
ax.set_ylabel("WAPE %")
ax.set_title("Test window (2017-07-19 to 2017-08-15): error by forecast week")
plt.show()

# (b) by family: ten largest, five largest WAPE
by_family = test.groupby("family").apply(lambda g: pd.Series({
    "share_of_sales_%": 100 * g["sales"].sum() / test["sales"].sum(),
    "WAPE_baseline_%": wape(g, "baseline"), "WAPE_model_%": wape(g, FINAL), "bias_model_%": bias(g, FINAL)}))
print(by_family.sort_values("share_of_sales_%", ascending=False).head(10).round(1))
print(by_family.sort_values("WAPE_model_%", ascending=False).head(5).round(1))

# (c) by volume class (sales in the 28 days before the test start): A = top 80% of volume, B = next 15%, C = last 5%
vol = panel[(panel["date"] >= pd.Timestamp(WINDOWS["test"]) - pd.Timedelta(days=HORIZON)) & (panel["date"] < WINDOWS["test"])]
vol = vol.groupby(["store_nbr", "family"], observed=True)["sales"].sum().sort_values(ascending=False)
abc = pd.cut(vol.cumsum() / vol.sum(), [0, 0.80, 0.95, 1.0], labels=["A", "B", "C"], include_lowest=True).rename("abc").reset_index()
abc["family"] = abc["family"].astype(str)
test_abc = test.merge(abc, on=["store_nbr", "family"], how="left")
print(test_abc.groupby("abc", observed=True).apply(lambda g: pd.Series({
    "series": g.groupby(["store_nbr", "family"]).ngroups,
    "share_of_sales_%": 100 * g["sales"].sum() / test["sales"].sum(),
    "WAPE_baseline_%": wape(g, "baseline"), "WAPE_model_%": wape(g, FINAL)})).round(1))
# Result: WAPE by week 13.51/15.20/15.50/22.34 (baseline) vs 11.63/13.53/15.50/19.41 (model).
#         GROCERY I 14.1 -> 11.6, BEVERAGES 17.2 -> 16.0, PRODUCE 11.2 -> 10.3, DAIRY 14.2 -> 12.6.
#         Model bias: DAIRY +8.2%, PRODUCE +5.3%, BREAD/BAKERY +5.1%, POULTRY +4.3%; SCHOOL AND OFFICE SUPPLIES -96.4%.
#         Volume class A (232 series, 79.7% of sales) 15.5 -> 13.8; B 16.9 -> 15.6; C (1,147 series) 29.9 -> 29.4.

#%% Step 13. 28-day forecast with 80% band
out = final[["date", "store_nbr", "family", FINAL]].rename(columns={FINAL: "forecast"})
out["forecast"] = out["forecast"].round(2)
out.to_csv(os.path.join(OUT_DIR, "forecast_next_28_days.csv"), index=False)
print("saved:", out.shape, out["date"].min().date(), "..", out["date"].max().date())

# 80% band for the national daily total: ratio actual / forecast in the three backtests, by forecast week
# (21 days per week); band = forecast x [10th, 90th percentile of the ratio]. Empirical prediction interval.
bt_nat = backtest.groupby(["window", "date", "week"])[["sales", FINAL]].sum().reset_index()
bt_nat["ratio"] = bt_nat["sales"] / bt_nat[FINAL]
band = bt_nat.groupby("week")["ratio"].quantile([0.10, 0.90]).unstack()
print("80% band (actual / forecast) by forecast week:\n", band.round(3))

fc_nat = final.groupby(["date", "week"])[FINAL].sum().reset_index()
fc_nat = fc_nat.merge(band, left_on="week", right_index=True)
hist_nat = panel[panel["date"] >= "2017-05-24"].groupby("date")["sales"].sum()
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(hist_nat.index, hist_nat.values, color="black", lw=1, label="actual")
ax.plot(fc_nat["date"], fc_nat[FINAL], color="tab:orange", lw=1.5, label="forecast")
ax.fill_between(fc_nat["date"], fc_nat[FINAL] * fc_nat[0.10], fc_nat[FINAL] * fc_nat[0.90], color="tab:orange", alpha=0.2, label="80% band (from backtest errors)")
ax.axvline(pd.Timestamp(WINDOWS["final"]), color="grey", ls="--", lw=0.8)
ax.set_title("Total sales: last 12 weeks of data and the 28-day forecast")
ax.legend(fontsize=8)
plt.show()

last28 = panel[panel["date"] >= pd.Timestamp(WINDOWS["final"]) - pd.Timedelta(days=HORIZON)].groupby("family", observed=True)["sales"].sum()
next28 = out.groupby("family")["forecast"].sum()
change = pd.DataFrame({"last_28_days": last28, "next_28_days": next28, "ratio": next28 / last28}).sort_values("last_28_days", ascending=False)
print(change.head(6).round(2))
print(change.loc[["SCHOOL AND OFFICE SUPPLIES"]].round(2))
# Result: band 0.94-1.02 (week 1), 0.94-1.08 (2), 0.93-1.04 (3), 0.84-1.03 (4). Next 28 days / last 28 days:
#         1.00 for the six largest families; SCHOOL AND OFFICE SUPPLIES 0.98.

#%% Step 14. Asymmetric error weighting (test window)
# Weighted error per cell = w_under x under-forecast units + w_over x over-forecast units, mean over all cells.
# Weights are scenarios, not cost estimates.
SCENARIOS = {"under:over = 3:1": (3, 1), "under:over = 1:1": (1, 1), "under:over = 1:3": (1, 3)}
asym = pd.DataFrame({name: {m: (w_u * (test["sales"] - test[m]).clip(lower=0) + w_o * (test[m] - test["sales"]).clip(lower=0)).mean()
                            for m in ["baseline", FINAL]} for name, (w_u, w_o) in SCENARIOS.items()}).T
asym["model_vs_baseline_%"] = 100 * (asym[FINAL] / asym["baseline"] - 1)
print(asym.round(2))
# Result: model vs baseline -10.3% (3:1), -9.6% (1:1), -8.9% (1:3).
