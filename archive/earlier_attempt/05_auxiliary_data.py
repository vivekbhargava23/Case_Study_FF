# 05 - Auxiliary data: oil, transactions, promotions
#
# Story: the extra files are tempting regressors, but each has a catch. What can each one tell us,
# and what can it NOT be used for in a 28-day forecast?
#   1. oil: one crash, overlapping the recording gaps
#   2. transactions: footfall vs basket size (example: the earthquake)
#   3. promotions: when they start being recorded, and which families promote
#
# Needs outputs/panel.pkl from 01_build_panel.py.

#%% 0. Setup
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import PANEL_PATH, QUAKE_SURGE, add_shock_markers

pd.set_option("display.width", 200)
panel = pd.read_pickle(PANEL_PATH)

#%% 1. Oil vs sales, monthly
daily = panel.groupby("date").agg(sales=("sales", "sum"), oil=("oil", "first"))
monthly = daily.resample("MS").mean()            # average per day, so the half month at the end is comparable

fig, ax1 = plt.subplots(figsize=(12, 4))
ax1.plot(monthly.index, monthly["sales"], label="average daily sales")
ax2 = ax1.twinx()
ax2.plot(monthly.index, monthly["oil"], color="tab:red", label="oil price (right axis)")
add_shock_markers(ax1)
ax1.set_title("Sales vs oil price, monthly")
fig.legend(loc="upper left", fontsize=8)
plt.show()
print(monthly.loc["2015-07":, "oil"].describe().round(1))
# Two catches:
#   1. Oil crashed in 2014-15, exactly the grey recording-gap period. On the full data, a regression would
#      'explain' missing records with oil.
#   2. The whole 4.5 years hold ONE oil episode; both series trend, so any correlation is one data point.
#      From mid-2015 oil just moves sideways (30-60), and over a 28-day horizon it is practically constant.
# -> oil stays in the panel but is not a forecasting variable.

#%% 2. Transactions: did the earthquake bring more customers or bigger baskets?
# sales = number of receipts (transactions) x average basket (sales per receipt). Splitting a shock into the
# two parts tells us what kind of shock it was.
store_day = panel.groupby(["store_nbr", "date"]).agg(sales=("sales", "sum"), transactions=("transactions", "first"))
store_day = store_day[store_day["transactions"] > 0]
nat = store_day.groupby("date")[["sales", "transactions"]].sum()
nat["basket"] = nat["sales"] / nat["transactions"]

pre = nat.loc["2016-03-19":"2016-04-15"]
base = pre.groupby(pre.index.dayofweek).mean()                  # same-weekday baseline, as in 03 cell 7
w = nat.loc["2016-04-10":"2016-05-08"]
idx = w / base.loc[w.index.dayofweek].values                    # 1.00 = normal for that weekday
print(idx.round(2))

fig, ax = plt.subplots(figsize=(12, 3.5))
ax.plot(idx.index, idx["sales"], marker="o", label="sales")
ax.plot(idx.index, idx["transactions"], marker="o", label="transactions (customers)")
ax.plot(idx.index, idx["basket"], marker="o", label="basket (sales per receipt)")
ax.axhline(1, color="black", lw=0.5)
add_shock_markers(ax)
ax.set_xlim(idx.index.min(), idx.index.max())
ax.set_title("Earthquake: sales split into customers x basket size (1.00 = normal)")
ax.legend(fontsize=8)
plt.show()
# Both moved, but mostly the basket: at the peak (Apr 18) customers were +29%, basket size +48%. People
# bought in bulk (water, food for donations), they did not just come more often. Side note: Mother's Day
# (May 8) shows the opposite - about as many receipts as normal, but baskets 23% smaller.
# Transactions are NOT a forecasting variable: they are unknown on future days and move together with sales.

#%% 3. Promotions: when are they recorded, and who promotes?
promo_share = panel.groupby(panel["date"].dt.to_period("M").dt.to_timestamp())["onpromotion"].apply(lambda x: (x > 0).mean())
fig, ax = plt.subplots(figsize=(12, 3.5))
ax.plot(promo_share.index, promo_share.values)
add_shock_markers(ax)
ax.set_title("Share of store-family-days with any item on promotion")
plt.show()
print("first day with any promotion recorded:", panel.loc[panel["onpromotion"] > 0, "date"].min().date())
# Before April 2014 promotions were simply not recorded: those zeros mean 'unknown', not 'no promotion'.

last_year = panel[panel["date"] > panel["date"].max() - pd.Timedelta(days=365)]
by_family = (last_year["onpromotion"] > 0).groupby(last_year["family"], observed=True).mean()
print("\nshare of days with any promotion, last 12 months:")
print(by_family.sort_values(ascending=False).round(2))
# Staples (BEVERAGES, GROCERY I, CLEANING, DAIRY) have something on promotion nearly every day, so 'on promo
# yes/no' carries no information there - only the NUMBER of items on promotion varies. Five families never
# promote, so no promotion effect can be measured for them.
# For a 28-day forecast, promotions are only usable if the promotion plan is known 28 days ahead.
