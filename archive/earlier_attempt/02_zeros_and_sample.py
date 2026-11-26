# 02 - Zeros and the usable sample
#
# Story: a third of all rows are zeros, but most of them are not demand. Once you see WHICH zeros are
# missing data, you also see which period of the data can be trusted -> the sample starts 2015-07.
#   1. how the zeros split up
#   2. stores opening over time
#   3. zero types month by month -> the recording-gap period
#   4. one series, every day coloured by its zero type
#   5. which families have real intermittent demand
#   6. what is left for estimation
#
# Needs outputs/panel.pkl from 01_build_panel.py.

#%% 0. Setup
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import PANEL_PATH, SAMPLE_START, add_shock_markers

pd.set_option("display.width", 200)
panel = pd.read_pickle(PANEL_PATH)
print(panel.shape)

#%% 1. How the zeros split up
counts = panel["zero_type"].value_counts()
table = pd.DataFrame({"rows": counts, "share_of_all_%": (100 * counts / len(panel)).round(2)})
zero_rows = counts.drop("positive").sum()
table["share_of_zeros_%"] = (100 * table["rows"] / zero_rows).round(1)
table.loc["positive", "share_of_zeros_%"] = np.nan
print(table)
# Only 'genuine_zero' is demand (store open, family recorded, item in range). Roughly 4 in 5 zeros are
# missing data written as 0; fitting them as demand would pull every level down.

#%% 2. Stores opening over time
stores_selling = panel[panel["sales"] > 0].groupby("date")["store_nbr"].nunique()
openings = panel.groupby("store_nbr", observed=True)["store_first_sale"].first()
openings = openings[openings > "2013-01-02"].sort_values()     # everyone else starts on day 2 (Jan 1 closed)
print("stores opening during the sample:\n", openings)

fig, ax = plt.subplots(figsize=(12, 3.5))
ax.plot(stores_selling.index, stores_selling.values, lw=0.8)
add_shock_markers(ax)
for store, day in openings.items():
    ax.axvline(day, color="tab:orange", lw=0.8)
    ax.text(day, 41, f" {store}", color="tab:orange", fontsize=8)
ax.set_title("Stores with any sales per day (orange = store opening, number = store)")
ax.legend(loc="lower right", fontsize=8)
plt.show()
# Each opening adds 33 series that were 'store_not_open' before. Store 52 opens 2017-04-20: only ~4 months
# of history at the end of the data.

#%% 3. Zero types month by month -> the recording-gap period
month = panel["date"].dt.to_period("M").dt.to_timestamp()
shares = pd.crosstab(month, panel["zero_type"], normalize="index").drop(columns="positive")
shares = shares[shares.mean().sort_values(ascending=False).index]     # biggest type at the bottom

fig, ax = plt.subplots(figsize=(12, 5))
ax.stackplot(shares.index, shares.T.values, labels=shares.columns, alpha=0.85)
add_shock_markers(ax)
ax.set_title("Share of all rows that are zeros, by zero type and month")
ax.set_ylabel("share of rows")
ax.legend(loc="upper right", fontsize=8)
plt.show()
# The bottom band (family_not_recorded) is the key. In 2013 about a quarter of all rows are families that
# no store recorded at all; in 2014 and the first half of 2015 those families switch on and off month by
# month across ALL stores. That is the recording system, not customers (the jumps in total sales in 03,
# cell 1, are the same thing). From mid-2015 the band is close to zero -> SAMPLE_START = 2015-07-01.

#%% 4. One series, every day coloured by its zero type
# Change SERIES to look at others, e.g. (53, "GROCERY I") for a late-opening store, (1, "BOOKS") for never_sells.
SERIES = (1, "CELEBRATION")
s = panel[(panel["store_nbr"] == SERIES[0]) & (panel["family"] == SERIES[1])]
fig, ax = plt.subplots(figsize=(12, 4))
for name in ["positive", "genuine_zero", "family_not_recorded", "store_not_open", "pre_launch", "long_zero_run", "store_closed"]:
    part = s[s["zero_type"] == name]
    ax.scatter(part["date"], part["sales"], s=4, label=f"{name} ({len(part)})")
ax.set_ylim(0, s["sales"].quantile(0.995) * 1.2)     # cut the y-axis above rare outliers so the pattern is visible
add_shock_markers(ax)
ax.set_title(f"Store {SERIES[0]}, {SERIES[1]} - daily sales coloured by zero type")
ax.legend(fontsize=8, markerscale=3, loc="upper left")
plt.show()

#%% 5. Which families have real intermittent demand?
# Share of genuine zeros among usable rows in the last 12 months.
last_year = panel[(panel["date"] > panel["date"].max() - pd.Timedelta(days=365)) & (panel["use_in_fit"] == 1)]
intermittency = (last_year["zero_type"] == "genuine_zero").groupby(last_year["family"], observed=True).mean()
print(intermittency.sort_values(ascending=False).round(3))
# Fresh and staple families (PRODUCE, DAIRY, MEATS, BREAD, ...) have essentially no demand zeros.
# A handful of non-food families (BABY CARE, HOME APPLIANCES, BOOKS, HARDWARE, SCHOOL AND OFFICE SUPPLIES)
# are truly intermittent - they need separate treatment in the forecast.

#%% 6. What is left for estimation
usable = panel[(panel["use_in_fit"] == 1) & (panel["date"] >= SAMPLE_START)]
print("usable rows from", SAMPLE_START, ":", len(usable), " = ",
      round(100 * len(usable) / (panel["date"] >= SAMPLE_START).sum(), 1), "% of all rows in that period")
print("series with any usable data:", usable.groupby(["store_nbr", "family"], observed=True).ngroups, "of 1782")
