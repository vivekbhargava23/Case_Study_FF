# %% Cell 1 — Inputs for the EDA deck (presentation/01_data_eda.pptx)
# DEPENDENCY: Cells 5-6 read outputs/fixed_stores.csv and outputs/series_daily.csv (40-store aggregates).
# Both are included in the repository; they were written by archive/08_eda_unit_root.py Cell 1 (archived).
# The deck's slides 8, 10 and 11 depend on them.
# Why: figures and small tables only. Reads raw files and outputs of 01/02/08; no new analysis
# decisions are made here. Every number printed is one shown on a slide.
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

train = pd.read_csv("data/train.csv.gz", parse_dates=["date"])
tx = pd.read_csv("data/transactions.csv", parse_dates=["date"])
panel = pd.read_parquet("outputs/panel.parquet",
                        columns=["date", "store_nbr", "family", "sales", "split", "before_first_sale", "store_zero_day"])
panel = panel[panel["split"] == "train"].copy()
OUT = "presentation/"

# %% Cell 2 — Worked example: one store-day (Store 1, 2013-01-02)
ex = train[(train["store_nbr"] == 1) & (train["date"] == "2013-01-02")]
print(ex[ex["family"].isin(["GROCERY I", "MEATS", "BREAD/BAKERY"])][["family", "sales", "onpromotion"]].to_string(index=False))
print("families with zero sales that day:", (ex["sales"] == 0).sum(), "of", len(ex))
print("transactions.csv:", tx[(tx["store_nbr"] == 1) & (tx["date"] == "2013-01-02")]["transactions"].item())
print("share of train rows with non-integer sales:", round(((train["sales"] % 1) != 0).mean(), 3),
      "| top families:", ((train["sales"] % 1) != 0).groupby(train["family"]).sum().nlargest(4).index.tolist())

# %% Cell 3 — Zero typology over all 3,000,888 train rows (one category per row, first match wins)
z = panel["sales"] == 0
series_total = panel.groupby(["store_nbr", "family"])["sales"].transform("sum")
trading = ~panel["before_first_sale"] & ~panel["store_zero_day"]
family_total = panel[trading].groupby(["date", "family"])["sales"].sum().rename("family_total")
panel = panel.join(family_total, on=["date", "family"])
kind = np.select(
    [~z, panel["before_first_sale"], panel["store_zero_day"], series_total == 0, panel["family_total"] == 0],
    ["positive sales", "before store's first sale", "store-wide zero day", "series never sells",
     "family zero in every trading store"],
    "family zero, store trading")
zero_types = pd.Series(kind).value_counts().rename("rows").to_frame()
zero_types["share %"] = (100 * zero_types["rows"] / len(panel)).round(1)
print(zero_types)
zero_types.to_csv(OUT + "eda_zero_types.csv")

# %% Cell 4 — Stores trading per day (count of stores with positive sales)
stores_selling = panel.groupby(["date", "store_nbr"])["sales"].sum().gt(0).groupby("date").sum()
stores_selling = stores_selling.reindex(pd.date_range("2013-01-01", "2017-08-15"))   # 25 Dec -> NaN
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.plot(stores_selling, lw=0.8, color="#2C5F2D")
ax.set_ylabel("stores with sales > 0")
ax.set_ylim(0, 56)
ax.set_title("How many of the 54 stores record any sales, per day")
for d, label in [("2014-01-01", "1 Jan"), ("2016-04-16", "earthquake")]:
    ax.annotate(label, (pd.Timestamp(d), stores_selling.get(pd.Timestamp(d), 0) or 2), fontsize=8)
fig.tight_layout()
fig.savefig(OUT + "fig_eda_stores_selling.png", dpi=150)
print("stores selling: min on non-1-Jan days",
      stores_selling[~((stores_selling.index.month == 1) & (stores_selling.index.day == 1))].min(),
      "| on 1 Jan:", stores_selling[(stores_selling.index.month == 1) & (stores_selling.index.day == 1)].tolist())

# %% Cell 5 — Composition: all-store vs 40 fixed stores, yearly mean daily sales
fixed = pd.read_csv("outputs/fixed_stores.csv")["store_nbr"]
fam = panel[panel["family"].isin(["GROCERY I", "MEATS"])]
comp = pd.concat({
    "all 54 stores": fam.groupby(["family", fam["date"].dt.year])["sales"].sum()
                     / fam.groupby(["family", fam["date"].dt.year])["date"].nunique(),
    "40 fixed stores": fam[fam["store_nbr"].isin(fixed)].groupby(["family", fam["date"].dt.year])["sales"].sum()
                       / fam.groupby(["family", fam["date"].dt.year])["date"].nunique()}, axis=1).round(0)
print(comp)
comp.to_csv(OUT + "eda_composition.csv")

# %% Cell 6 — The two example series and their weekly shape by year (from 08_eda_unit_root.py)
y = pd.read_csv("outputs/series_daily.csv", parse_dates=["date"], index_col="date")
logy = np.log(y)
dev = 100 * (logy - logy.groupby(logy.index.year).transform("mean"))
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for j, (c, name) in enumerate([("grocery", "GROCERY I"), ("meats", "MEATS")]):
    prof = dev[c].groupby([dev.index.year, dev.index.dayofweek]).mean().unstack()
    for yr, row in prof.iterrows():
        ax[j].plot(days, row.values, marker="o", ms=3, label=yr)
    ax[j].axhline(0, color="grey", lw=0.5)
    ax[j].set_title(f"{name} (40 fixed stores)")
ax[0].set_ylabel("% vs that year's average day")
ax[1].legend(fontsize=8, ncol=2)
fig.tight_layout()
fig.savefig(OUT + "fig_eda_weekday_profiles.png", dpi=150)

fig, ax = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True)
for j, (c, name) in enumerate([("grocery", "GROCERY I"), ("meats", "MEATS")]):
    ax[j].plot(y[c], lw=0.3, color="grey")
    ax[j].plot(y[c].rolling(28, min_periods=20).mean(), color="black", lw=1)
    ax[j].set_ylabel("sales / day")
    ax[j].set_title(f"{name}, 40 fixed stores: daily sales and 28-day mean", fontsize=10)
fig.tight_layout()
fig.savefig(OUT + "fig_eda_series.png", dpi=150)
print("Saved figures and tables to", OUT)
