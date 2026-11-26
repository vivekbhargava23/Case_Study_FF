# 04 - Where demand lives: families, regions, store types, clusters
#
# Story: before modelling, know where the volume is and whether stores behave alike.
# If weekday and pay-cycle patterns are the same everywhere, one national index is enough (simple).
# If they differ by region or store type, the indices have to be estimated per group.
#   1. where the sales are (family, region, city, store type, cluster)
#   2. weekday index by region and by store type
#   3. day-of-month (pay-cycle) index by region and by store type
#   4. the earthquake, store by store
#   5. growth: did store types and regions grow at the same pace?
#   6. clusters: do they share a weekday pattern?
#
# Needs outputs/panel.pkl from 01_build_panel.py.

#%% 0. Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import DATA_DIR, PANEL_PATH, SAMPLE_START, QUAKE_SURGE

pd.set_option("display.width", 200)
panel = pd.read_pickle(PANEL_PATH)
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])
national_days = holidays.loc[(holidays["locale"] == "National") & ~holidays["transferred"], "date"]

# 'region' (Costa / Sierra / Oriente) is built in 01 from the mapping in common.py
print(panel.drop_duplicates("store_nbr").groupby(["region", "type"], observed=True).size().unstack(fill_value=0))

#%% 1. Where are the sales? (last 12 months)
last_year = panel[panel["date"] > panel["date"].max() - pd.Timedelta(days=365)]
total = last_year["sales"].sum()

by_family = (last_year.groupby("family", observed=True)["sales"].sum() / total).sort_values(ascending=False)
print("family share, top 10 (cumulative in brackets):")
print(pd.DataFrame({"share": by_family, "cumulative": by_family.cumsum()}).head(10).round(3))

fig, ax = plt.subplots(2, 2, figsize=(13, 8))
by_family.head(15).iloc[::-1].plot.barh(ax=ax[0, 0], title="Share of sales: top 15 families")
(last_year.groupby("city", observed=True)["sales"].sum() / total).sort_values().tail(12).plot.barh(ax=ax[0, 1], title="Share of sales: top 12 cities")
(last_year.groupby("type", observed=True)["sales"].sum() / total).plot.bar(ax=ax[1, 0], title="Share of sales by store type", rot=0)
(last_year.groupby("cluster")["sales"].sum() / total).plot.bar(ax=ax[1, 1], title="Share of sales by cluster", rot=0)
plt.tight_layout()
plt.show()

# Store type is mostly a SIZE class: average daily sales per store by type
per_store = last_year.groupby(["type", "store_nbr"], observed=True)["sales"].sum() / 365
print("\naverage daily sales per store, by type:")
print(per_store.groupby("type", observed=True).agg(["count", "mean", "min", "max"]).round(0))
print("\nshare of sales by region:", (last_year.groupby("region")["sales"].sum() / total).round(3).to_dict())
# Three families (GROCERY I, BEVERAGES, PRODUCE) are two thirds of all sales; the Sierra (mostly Quito)
# about 70%. A volume-weighted metric like WAPE will mostly reflect these. Type A stores are the biggest,
# type C the smallest; type D ranges widely, so 'type' is only partly a size class.

#%% 2. Weekday index by region and by store type
# Same method as 03, cells 2-3, done per group: each group's daily total divided by its own 28-day centred
# average, national holidays and the quake surge left out, averaged by weekday. 1.00 = that group's average day.
clean = panel[panel["date"] >= SAMPLE_START]
fig, ax = plt.subplots(1, 2, figsize=(13, 4), sharey=True)
weekday_by_group = {}
ratio_by_group = {}     # kept for cell 3
for i, col in enumerate(["region", "type"]):
    g = clean.groupby([col, "date"], observed=True)["sales"].sum().unstack(col)        # one column per group
    g = g.where(g > 0)
    g[(g.index.month == 1) & (g.index.day == 1)] = np.nan                               # Jan 1: stores closed (see 03)
    ratio = g / g.rolling(28, center=True, min_periods=20).mean()
    ratio = ratio[~ratio.index.isin(national_days)
                  & ~((ratio.index >= QUAKE_SURGE[0]) & (ratio.index <= QUAKE_SURGE[1]))]
    ratio_by_group[col] = ratio
    weekday_by_group[col] = ratio.groupby(ratio.index.dayofweek).mean()
    weekday_by_group[col].index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    weekday_by_group[col].plot(ax=ax[i], marker="o", title=f"Weekday index by {col}")
    ax[i].axhline(1, color="black", lw=0.5)
plt.show()
print(weekday_by_group["region"].round(2))
print(weekday_by_group["type"].round(2))
# Regions look alike (the Sierra has a slightly stronger weekend). Store types differ more: type A is very
# weekend-heavy (Sunday 1.41), type C is flat (Sunday 1.17, Monday 1.04). -> the weekday pattern should come
# from each store's own history, not one national index.

#%% 3. Day-of-month (pay-cycle) index by region and by store type
# As in 03 cell 4: divide by the group's own weekday index first, then average by day of month.
# Uses the daily ratios from cell 2.
fig, ax = plt.subplots(2, 1, figsize=(13, 7), sharex=True)
for i, col in enumerate(["region", "type"]):
    ratio = ratio_by_group[col]
    weekday_factor = weekday_by_group[col].values[ratio.index.dayofweek]                # one row of factors per day
    dom = (ratio / weekday_factor).groupby(ratio.index.day).mean()
    dom.plot(ax=ax[i], marker=".", title=f"Day-of-month index by {col}")
    ax[i].axhline(1, color="black", lw=0.5)
ax[1].set_xticks(range(1, 32))
plt.show()
# The pay cycle is the same shape everywhere: high on days 1-5, low before mid-month and before month-end,
# rising again on the last days. -> one national day-of-month pattern is enough.

#%% 4. The earthquake, store by store
# Hit the coast (Manabi province: stores in Manta and El Carmen). Was the surge local or national?
# Per store: sales on Apr 17-22 vs the same weekdays in the 4 weeks before the quake.
store_daily = panel.groupby(["store_nbr", "date"])["sales"].sum().unstack("store_nbr")
pre = store_daily.loc["2016-03-19":"2016-04-15"]
base = pre.groupby(pre.index.dayofweek).mean()                       # store x weekday baseline
surge = store_daily.loc[QUAKE_SURGE[0]:QUAKE_SURGE[1]]
surge_index = (surge / base.loc[surge.index.dayofweek].values).mean()   # average over the 6 days, per store
surge_index = surge_index.replace([np.inf, -np.inf], np.nan).dropna()   # stores not yet open in 2016

info = panel.drop_duplicates("store_nbr").set_index("store_nbr")[["city", "state", "region", "type", "cluster"]]
quake_table = info.join(surge_index.rename("surge_index"), how="inner").sort_values("surge_index")
print(quake_table.round(2))
print("\naverage surge index by region:", quake_table.groupby("region")["surge_index"].mean().round(2).to_dict())

colors = quake_table["region"].map({"Costa": "tab:blue", "Sierra": "tab:green", "Oriente": "tab:brown"})
plt.figure(figsize=(13, 4))
plt.bar(quake_table.index.astype(str), quake_table["surge_index"], color=colors)
plt.axhline(1, color="black", lw=0.5)
for k, (store, row) in enumerate(quake_table.iterrows()):
    if row["state"] == "Manabi":
        plt.text(k, row["surge_index"], "Manabi", rotation=90, ha="center", va="bottom", fontsize=8, color="red")
plt.title("Sales on Apr 17-22 2016 vs normal, per store (blue = Costa, green = Sierra, brown = Oriente)")
plt.xlabel("store")
plt.show()
# The surge was national, not local: Sierra stores (avg 1.54) rose about as much as Costa stores (avg 1.63),
# and the Manabi stores (Manta 1.65, El Carmen 1.53) are not outliers. It looks like nationwide relief buying,
# not local restocking - which supports one national quake_surge dummy.

#%% 5. Growth: did store types and regions grow at the same pace?
# Like-for-like: only stores open for the full two years, so new openings do not count as growth.
end = panel["date"].max()
cut = end - pd.Timedelta(days=365)
start = end - pd.Timedelta(days=730)
old_stores = info.index[panel.groupby("store_nbr")["store_first_sale"].first() <= start]
lfl = panel[panel["store_nbr"].isin(old_stores) & (panel["date"] > start)].copy()
lfl["period"] = np.where(lfl["date"] > cut, "last_12m", "prev_12m")

for col in ["region", "type"]:
    g = lfl.groupby([col, "period"], observed=True)["sales"].sum().unstack("period")
    g["growth_%"] = 100 * (g["last_12m"] / g["prev_12m"] - 1)
    print(f"\nlike-for-like growth by {col} ({len(old_stores)} stores):")
    print(g["growth_%"].round(1))
# Costa and Sierra grow at the same pace (6-7% a year). By type the range is wider (B and D about 4%, A about
# 9%, E about 11%), but that is 4-18 stores per type - a reason for each store to keep its own level.

#%% 6. Clusters: do they share a weekday pattern?
g = clean.groupby(["cluster", "date"])["sales"].sum().unstack("cluster")
g = g.where(g > 0)
g[(g.index.month == 1) & (g.index.day == 1)] = np.nan
ratio = g / g.rolling(28, center=True, min_periods=20).mean()
ratio = ratio[~ratio.index.isin(national_days) & ~((ratio.index >= QUAKE_SURGE[0]) & (ratio.index <= QUAKE_SURGE[1]))]
cluster_weekday = ratio.groupby(ratio.index.dayofweek).mean().T
cluster_weekday.columns = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
cluster_weekday["stores"] = info.groupby("cluster").size()
print(cluster_weekday.round(2))

plt.figure(figsize=(7, 7))
plt.imshow(cluster_weekday.drop(columns="stores").values, cmap="RdBu_r", vmin=0.7, vmax=1.3, aspect="auto")
plt.colorbar(label="weekday index")
plt.xticks(range(7), cluster_weekday.columns[:7])
plt.yticks(range(len(cluster_weekday)), [f"cluster {c} ({n} stores)" for c, n in cluster_weekday["stores"].items()])
plt.title("Weekday index by cluster (red = above average day)")
plt.show()
# Clusters split into two weekday shapes: some have a strong Wednesday (e.g. 1, 2, 8, 13, 17: Wed above 1.0),
# others a weak Wednesday and a stronger Monday/Tuesday (e.g. 3, 6, 10, 12, 16). Same conclusion as cell 2:
# weekday patterns are store-specific. The data does not say why.
