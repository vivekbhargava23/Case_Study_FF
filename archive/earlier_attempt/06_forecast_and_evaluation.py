# 06 - Forecast and evaluation
#
# Note: earlier variant. case_study/forecast.py uses a median-based, clipped day-of-month index; there the
# seasonal step is not selected (dev mean WAPE 12.632 vs 12.626) and the selected model has test WAPE 14.93%.
#
# Story: does what we learned about demand (pay cycle, holidays, seasons) beat a plain seasonal baseline
# on realistic 28-day forecasts - and where does the forecast fail?
#
# The model, for one store x family on one day:
#   forecast = normal level for that weekday       (from the store-family's own last 4 weeks)
#            x pay-cycle index of the day           (national, 03 cell 4)
#            x holiday index of the day             (national / local / Christmas / Mother's Day, 03 cell 5)
#            x seasonal step of family and region   (last year's change into the same window, 03 cell 11)
# 'Normal level' = the last 4 same weekdays, after taking the pay-cycle and holiday effects OUT of those
# days. Logic: remove the known calendar effects from history, average, put back the effects of the day
# being forecast.
#
# Every index is estimated only from data BEFORE the forecast origin (no look-ahead).
# Each factor is added one at a time, so each has to earn its place:
#   baseline  -> + pay cycle -> + holidays -> + season
#
#   1. national and store daily totals (inputs for the indices)
#   2. the forecasts, for three 28-day windows
#   3. accuracy by window and model -> choose on the two development windows
#   4. test window: accuracy by forecast week
#   5. test window: accuracy by family
#   6. test window: accuracy by volume class (A/B/C)
#   7. test window: example series
#   8. THE forecast: the 28 days after the data ends (2017-08-16 to 2017-09-12), saved to outputs/
#
# Needs outputs/panel.pkl from 01_build_panel.py.

#%% 0. Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import DATA_DIR, PANEL_PATH, SAMPLE_START, QUAKE_SURGE, REGION

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
panel = pd.read_pickle(PANEL_PATH)

HORIZON = 28
# Forecast origins: the first day of each 28-day window. The last window is the final test and is only
# looked at after the model has been chosen on the two development windows.
WINDOWS = {"dev1": "2017-05-24", "dev2": "2017-06-21", "test": "2017-07-19"}
# The real forecast starts the day after the data ends. There are no actuals for it: Kaggle's test.csv has
# no sales column, and it only covers 16 days anyway. Its accuracy is what the backtests above estimate.
FINAL_ORIGIN = "2017-08-16"
# Which factors each model multiplies in
MODELS = {"baseline": [], "+paycycle": ["pay"], "+holidays": ["pay", "hol"], "+season": ["pay", "hol", "season"]}

#%% 1. National and store daily totals - the inputs for the indices
# Same definitions as in 03: a day with zero total counts as no observation, and Jan 1 is treated as closed.
national = panel.groupby("date")["sales"].sum(min_count=1)
national = national.where(national > 0)
national[(national.index.month == 1) & (national.index.day == 1)] = np.nan

store_tot = panel.groupby(["store_nbr", "date"])["sales"].sum(min_count=1).unstack("store_nbr")
store_tot = store_tot.where(store_tot > 0)
store_tot[(store_tot.index.month == 1) & (store_tot.index.day == 1)] = np.nan

# Which dates (or store-dates) carry which holiday dummy - from the panel built in 01
nat_dates = panel.loc[panel["hol_national"] == 1, "date"].unique()
xmas_dates = panel.loc[panel["pre_christmas"] == 1, "date"].unique()
mothers_dates = panel.loc[panel["mothers_day"] == 1, "date"].unique()
local_pairs = panel.loc[panel["hol_local"] == 1, ["store_nbr", "date"]].drop_duplicates()

#%% 1b. Rows for the 28 future days (they are not in the panel, which ends on 2017-08-15)
# The model only needs, per store x family x day: the weekday, the day of month, and the holiday dummies.
# Holidays are matched to stores by locale exactly as in 01 (cell 7); in this period there is only one
# (Fundacion de Ambato, 2017-08-24, local).
future_days = pd.date_range(FINAL_ORIGIN, periods=HORIZON)
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])
future = pd.MultiIndex.from_product(
    [stores["store_nbr"].sort_values(), sorted(panel["family"].unique()), future_days],
    names=["store_nbr", "family", "date"]).to_frame(index=False)
future = future.merge(stores[["store_nbr", "state"]], on="store_nbr", how="left")
future["region"] = future["state"].map(REGION)
future["dow"] = future["date"].dt.dayofweek
future["dom"] = future["date"].dt.day

hol = holidays[~holidays["transferred"] & holidays["date"].isin(future_days)]
nat = hol[hol["locale"] == "National"].merge(stores[["store_nbr"]], how="cross")
reg = hol[hol["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = hol[hol["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
fut_hol = pd.concat([nat, reg, loc], ignore_index=True)[["date", "store_nbr", "type", "locale", "description"]]
print("holidays in the forecast period:\n", fut_hol)
fut_hol["hol_national"] = ((fut_hol["locale"] == "National") & fut_hol["type"].isin(["Holiday", "Transfer", "Bridge"])).astype(int)
fut_hol["hol_local"] = ((fut_hol["locale"] != "National") & fut_hol["type"].isin(["Holiday", "Transfer"])).astype(int)
fut_hol["pre_christmas"] = fut_hol["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"]).astype(int)
fut_hol["mothers_day"] = ((fut_hol["type"] == "Event") & (fut_hol["description"] == "Dia de la Madre")).astype(int)
FC_HOL = ["hol_national", "hol_local", "pre_christmas", "mothers_day"]
fut_hol = fut_hol.groupby(["date", "store_nbr"])[FC_HOL].max().reset_index()
future = future.merge(fut_hol, on=["date", "store_nbr"], how="left")
future[FC_HOL] = future[FC_HOL].fillna(0).astype(int)
future["sales"] = np.nan          # unknown
future["use_in_fit"] = 0
future["missing_day"] = 0

# The forecast loop reads from the panel plus these future rows
panel_fc = pd.concat([panel, future[["store_nbr", "family", "date", "region", "dow", "dom", "sales", "use_in_fit",
                                     "missing_day"] + FC_HOL]], ignore_index=True)
print(future.shape, " future rows:", future["date"].min().date(), "..", future["date"].max().date())

#%% 2. The forecasts, window by window
all_targets = []
for window, origin in {**WINDOWS, "final": FINAL_ORIGIN}.items():
    origin = pd.Timestamp(origin)
    end = origin + pd.Timedelta(days=HORIZON - 1)
    before_origin = origin - pd.Timedelta(days=1)

    # --- 2a. Pay-cycle index, from SAMPLE_START up to the day before the origin (as in 03, cells 2-4).
    # The series is cut at the origin BEFORE the centred average is taken, so no future day can enter.
    nat = national.loc[SAMPLE_START:before_origin]
    ratio = nat / nat.rolling(28, center=True, min_periods=20).mean()
    normal = ratio[~ratio.index.isin(nat_dates) & ~((ratio.index >= QUAKE_SURGE[0]) & (ratio.index <= QUAKE_SURGE[1]))]
    weekday_idx = normal.groupby(normal.index.dayofweek).mean()
    dom_idx = (normal / weekday_idx.values[normal.index.dayofweek]).groupby(normal.index.day).mean()

    # --- 2b. Holiday indices: sales on the day vs the same weekday one week before and after (as in 03, cell 5).
    vs_nb = nat / (0.5 * (nat.shift(7) + nat.shift(-7)))      # shift(-7) beyond the origin is NaN: no look-ahead
    nat_idx = vs_nb[vs_nb.index.isin(nat_dates)].mean()
    xmas_idx = vs_nb[vs_nb.index.isin(xmas_dates)].mean()
    mothers_idx = vs_nb[vs_nb.index.isin(mothers_dates)].mean()
    st = store_tot.loc[SAMPLE_START:before_origin]
    st_vs = (st / (0.5 * (st.shift(7) + st.shift(-7)))).stack().rename("vs_nb").reset_index()   # one row per store-date
    local_idx = st_vs.merge(local_pairs, on=["store_nbr", "date"])["vs_nb"].mean()                  # store-level, own city/state holidays
    print(f"\n{window}: origin {origin.date()}  holiday indices: national {nat_idx:.2f}  local {local_idx:.2f}  "
          f"pre-Christmas {xmas_idx:.2f}  Mother's Day {mothers_idx:.2f}")

    # --- 2c. Rows we need: the 28 days of history before the origin, and the 28 forecast days
    rows = panel_fc[(panel_fc["date"] >= origin - pd.Timedelta(days=HORIZON)) & (panel_fc["date"] <= end)].copy()
    rows["f_pay"] = rows["dom"].map(dom_idx).fillna(1.0)
    rows["f_hol"] = np.select(
        [rows["pre_christmas"] == 1, rows["mothers_day"] == 1, rows["hol_national"] == 1, rows["hol_local"] == 1],
        [xmas_idx, mothers_idx, nat_idx, local_idx], default=1.0)

    # --- 2d. Seasonal step per family and region: last year, average daily sales in the same 28 days vs the
    # 28 days before. 364 days back = exactly 52 weeks, so weekdays line up.
    ly = panel[panel["use_in_fit"] == 1]
    ly_daily = ly.groupby(["family", "region", "date"], observed=True)["sales"].sum()
    ly_origin = origin - pd.Timedelta(days=364)
    ly_dates = ly_daily.index.get_level_values("date")
    after = ly_daily[(ly_dates >= ly_origin) & (ly_dates <= ly_origin + pd.Timedelta(days=HORIZON - 1))]
    before = ly_daily[(ly_dates >= ly_origin - pd.Timedelta(days=HORIZON)) & (ly_dates < ly_origin)]
    step = (after.groupby(["family", "region"], observed=True).mean()
            / before.groupby(["family", "region"], observed=True).mean()).rename("f_season")
    step = step.replace([np.inf, -np.inf], np.nan)
    rows = rows.merge(step.reset_index(), on=["family", "region"], how="left")
    rows["f_season"] = rows["f_season"].fillna(1.0)        # no data last year -> no seasonal adjustment

    # --- 2e. Normal level and forecast for each model
    hist = rows[(rows["date"] < origin) & (rows["use_in_fit"] == 1)]     # only real demand enters the level
    target = rows[rows["date"] >= origin].copy()                          # all rows: the actual is the actual
    for model, factors in MODELS.items():
        hist_factor = np.ones(len(hist))
        target_factor = np.ones(len(target))
        if "pay" in factors:
            hist_factor = hist_factor * hist["f_pay"].values
            target_factor = target_factor * target["f_pay"].values
        if "hol" in factors:
            hist_factor = hist_factor * hist["f_hol"].values
            target_factor = target_factor * target["f_hol"].values
        if "season" in factors:
            target_factor = target_factor * target["f_season"].values   # season only changes the future, not history
        level = (hist["sales"] / hist_factor).groupby([hist["store_nbr"], hist["family"], hist["dow"]], observed=True).mean()
        target_level = level.reindex(pd.MultiIndex.from_frame(target[["store_nbr", "family", "dow"]])).values
        target[model] = np.nan_to_num(target_level, nan=0.0) * target_factor   # no usable history -> forecast 0

    target["window"] = window
    target["week"] = (target["date"] - origin).dt.days // 7 + 1          # forecast week 1..4
    all_targets.append(target)

fc = pd.concat(all_targets, ignore_index=True)
final = fc[fc["window"] == "final"].copy()     # the real forecast (cell 8)
fc = fc[(fc["window"] != "final") & (fc["missing_day"] == 0)]   # backtests only; Christmas safeguard
print("backtest rows:", fc.shape, " final forecast rows:", final.shape)

#%% 3. Accuracy by window and model -> choose the model on the development windows
# WAPE = sum |forecast - actual| / sum actual   (aggregate size of the error, volume weighted)
# bias = sum (forecast - actual) / sum actual   (> 0 = over-forecast, < 0 = under-forecast)
rows_out = []
for (window, model), g in fc.melt(id_vars=["window", "sales"], value_vars=list(MODELS), var_name="model", value_name="fcst").groupby(["window", "model"], sort=False):
    rows_out.append({"window": window, "model": model,
                     "WAPE_%": 100 * (g["fcst"] - g["sales"]).abs().sum() / g["sales"].sum(),
                     "bias_%": 100 * (g["fcst"] - g["sales"]).sum() / g["sales"].sum()})
scores = pd.DataFrame(rows_out)
print(scores.pivot(index="model", columns="window", values="WAPE_%").loc[list(MODELS)].round(2))
print(scores.pivot(index="model", columns="window", values="bias_%").loc[list(MODELS)].round(2))

dev_wape = scores[scores["window"] != "test"].groupby("model")["WAPE_%"].mean()
FINAL = dev_wape.idxmin()
print("\nmean WAPE on the development windows:", dev_wape.round(3).to_dict(), "-> chosen:", FINAL)

ax = scores.pivot(index="window", columns="model", values="WAPE_%")[list(MODELS)].plot.bar(figsize=(9, 4), rot=0)
ax.set_ylabel("WAPE %")
ax.set_title("WAPE by window and model (lower is better)")
plt.show()
# Reading the table (baseline reproduces the earlier version of this case study: 15.7 / 14.2 / 16.5):
#   + pay cycle  is the biggest single gain in every window (about 1.5-1.8 points of WAPE).
#   + holidays   helps on dev1 (May 26 day off in the window; May 1 and May 14 in its history) and dev2 (no
#                national holiday in the window: the gain comes mainly from cleaning May 26 out of the history);
#                slightly worse on test, where the national index (1.19) was applied to the Aug 11 day off.
#   + season     helps dev2 and test, hurts dev1; on the development windows it ties with '+holidays'
#                (12.70 vs 12.70), so the choice between the two is close - say so in the presentation.
# The chosen model also brings the bias close to zero on dev2 and test.

#%% 4. Test window: accuracy by forecast week
test = fc[fc["window"] == "test"]
by_week = pd.DataFrame({
    m: test.groupby("week").apply(lambda g: 100 * (g[m] - g["sales"]).abs().sum() / g["sales"].sum())
    for m in ["baseline", FINAL]})
print(by_week.round(2))
ax = by_week.plot(marker="o", figsize=(7, 4))
ax.set_xticks([1, 2, 3, 4])
ax.set_xlabel("forecast week")
ax.set_ylabel("WAPE %")
ax.set_title("Test window: error by forecast week")
plt.show()
# Error grows with the horizon for both: the history is 4 weeks old by week 4. The model gains most in
# week 4 (Aug 9-15; 22.3% -> 18.1%), through the pay cycle: the baseline's history (Jun 21 - Jul 18) contains the
# early-July month-start days, which inflate its level, while week 4 is in the low mid-month phase.
# Pay cycle alone: 18.7% in week 4; adding the holiday index raises it to 19.3% (the Aug 11 day off came out
# weaker than the average day off).

#%% 5. Test window: accuracy by family
by_fam = test.groupby("family", observed=True).apply(lambda g: pd.Series({
    "share_of_sales_%": 100 * g["sales"].sum() / test["sales"].sum(),
    "WAPE_baseline_%": 100 * (g["baseline"] - g["sales"]).abs().sum() / g["sales"].sum(),
    f"WAPE_{FINAL}_%": 100 * (g[FINAL] - g["sales"]).abs().sum() / g["sales"].sum(),
    f"bias_{FINAL}_%": 100 * (g[FINAL] - g["sales"]).sum() / g["sales"].sum()}))
print(by_fam.sort_values("share_of_sales_%", ascending=False).round(1))
# The big families decide the overall WAPE: GROCERY I, BEVERAGES, PRODUCE, DAIRY all improve by 1-4 points.
# Where it breaks: SCHOOL AND OFFICE SUPPLIES is under-forecast by about 90% (see cell 7), and tiny intermittent
# families (HOME APPLIANCES, BABY CARE, BOOKS) have huge percentage errors on almost no volume.
# LAWN AND GARDEN gets worse with the seasonal step (last year's step did not repeat).

#%% 6. Test window: accuracy by volume class (A / B / C)
# Classic retail ABC classes, from sales in the 28 days BEFORE the origin: the series that together make the
# top 80% of volume are A, the next 15% B, the last 5% C.
hist_vol = panel[(panel["date"] >= pd.Timestamp(WINDOWS["test"]) - pd.Timedelta(days=HORIZON))
                 & (panel["date"] < WINDOWS["test"])].groupby(["store_nbr", "family"], observed=True)["sales"].sum()
hist_vol = hist_vol.sort_values(ascending=False)
cum_share = hist_vol.cumsum() / hist_vol.sum()
abc = pd.cut(cum_share, [0, 0.80, 0.95, 1.0], labels=["A", "B", "C"], include_lowest=True).rename("abc").reset_index()
test_abc = test.merge(abc, on=["store_nbr", "family"], how="left")
by_abc = test_abc.groupby("abc", observed=True).apply(lambda g: pd.Series({
    "series": g.groupby(["store_nbr", "family"], observed=True).ngroups,
    "share_of_sales_%": 100 * g["sales"].sum() / test["sales"].sum(),
    "WAPE_baseline_%": 100 * (g["baseline"] - g["sales"]).abs().sum() / g["sales"].sum(),
    f"WAPE_{FINAL}_%": 100 * (g[FINAL] - g["sales"]).abs().sum() / g["sales"].sum()}))
print(by_abc.round(1))
# A few hundred A series carry 80% of volume and are forecast well; the C series (many, tiny, often
# intermittent) have large percentage errors - which matters little for stock in absolute terms.

#%% 7. Test window: example series, actual vs forecasts
EXAMPLES = [(44, "GROCERY I"), (44, "PRODUCE"), (45, "SCHOOL AND OFFICE SUPPLIES")]   # change to look at others
fig, ax = plt.subplots(len(EXAMPLES), 1, figsize=(12, 3.2 * len(EXAMPLES)), sharex=True)
for i, (store, family) in enumerate(EXAMPLES):
    s = test[(test["store_nbr"] == store) & (test["family"] == family)]
    ax[i].plot(s["date"], s["sales"], color="black", marker="o", ms=3, label="actual")
    ax[i].plot(s["date"], s["baseline"], ls="--", label="baseline")
    ax[i].plot(s["date"], s[FINAL], label=FINAL)
    ax[i].set_title(f"Store {store}, {family}")
    ax[i].legend(fontsize=8)
plt.tight_layout()
plt.show()
# GROCERY I / PRODUCE: the model follows the weekly rhythm and lifts the month-start days; the baseline
# over-shoots the weekends at the end of the window.
# SCHOOL AND OFFICE SUPPLIES, store 45: in 2017 the Sierra school season hit about 12x harder than in 2016,
# concentrated in a few large Quito stores (44-50). Last year's step (about x3) cannot see that coming:
# this is a structural change, and the honest answer is that a history-based forecast needs a planner's input
# (school-season assortment plan) for this family.

#%% 8. THE forecast: 28 days after the data ends (2017-08-16 to 2017-09-12)
# Same model as chosen in cell 3 (FINAL), history = the last 4 weeks before 2017-08-16, indices from data up
# to 2017-08-15. Its expected accuracy is the backtest result: about 14% WAPE overall, 12% in week 1 rising
# to 18% in week 4, worse for small and intermittent families.
out = final[["date", "store_nbr", "family", FINAL]].rename(columns={FINAL: "forecast"})
out["forecast"] = out["forecast"].round(2)
out_path = os.path.join(os.path.dirname(PANEL_PATH), "forecast_next_28_days.csv")
out.to_csv(out_path, index=False)
print("saved", out.shape, "->", out_path)
print("series forecast at 0 (no usable sales in the last 4 weeks):",
      (out.groupby(["store_nbr", "family"], observed=True)["forecast"].sum() == 0).sum(), "of 1782")

# National picture: the last 12 weeks of actuals followed by the forecast
hist_nat = panel[panel["date"] >= "2017-05-24"].groupby("date")["sales"].sum()
fc_nat = out.groupby("date")["forecast"].sum()
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(hist_nat.index, hist_nat.values, color="black", lw=1, label="actual")
ax.plot(fc_nat.index, fc_nat.values, color="tab:orange", lw=1.5, label=f"forecast ({FINAL})")
ax.axvline(pd.Timestamp(FINAL_ORIGIN), color="grey", ls="--", lw=0.8)
ax.set_title("Total sales: last 12 weeks of data and the 28-day forecast")
ax.legend()
plt.show()

# Forecast vs the last 4 weeks, by family: where does the model expect change, and why?
last4 = panel[panel["date"] >= pd.Timestamp(FINAL_ORIGIN) - pd.Timedelta(days=HORIZON)].groupby("family", observed=True)["sales"].sum()
next4 = out.groupby("family", observed=True)["forecast"].sum()
change = pd.DataFrame({"last_28_days": last4.round(0), "next_28_days": next4.round(0), "ratio": (next4 / last4).round(2)})
print(change.sort_values("last_28_days", ascending=False))
# The big families move only 0-7%: mostly the month-start pay days (Sep 1-5) and small seasonal steps.
# SCHOOL AND OFFICE SUPPLIES (x6.75) is the one to question. The Sierra step from 2016 is x6.85, because in 2016
# the season had not started yet in the 4 weeks before (late July - mid August). In 2017 the season started
# earlier and is already high in those 4 weeks (test window, cell 7). Multiplying an already-high level by last
# year's step very likely OVER-forecasts this family - the mirror image of the under-forecast in the test
# window. Same root cause: the season's timing and size changed between years; a planner's input is needed.
