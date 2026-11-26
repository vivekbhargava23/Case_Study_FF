#%% Cell 1 — Load train.csv and check its basic structure
# Why: before any analysis we need to know the panel's shape, its time span,
# and whether the calendar is complete (every day present, every series on every day).
import pandas as pd
import os
os.makedirs("outputs", exist_ok=True)   # derived files go here (not in Git)

train = pd.read_csv("data/train.csv.gz", parse_dates=["date"])

print("Shape:", train.shape)
print(train.dtypes, "\n")
print("Date range:", train["date"].min().date(), "->", train["date"].max().date())
print("Stores:", train["store_nbr"].nunique(),
      "| Families:", train["family"].nunique(),
      "| Series (store x family):", train.groupby(["store_nbr", "family"]).ngroups)

# Calendar completeness: which days between first and last date are absent?
# (Absent dates are observed; why they are absent is not established here.)
full_calendar = pd.date_range(train["date"].min(), train["date"].max(), freq="D")
missing_dates = full_calendar.difference(train["date"].unique())
print("\nDays in full calendar:", len(full_calendar),
      "| Days present:", train["date"].nunique(),
      "| Missing:", len(missing_dates))
print("Missing dates:", [d.date() for d in missing_dates])

# Is the panel balanced? Each present day should have exactly one row per series.
rows_per_day = train.groupby("date").size()
print("\nRows per day — min:", rows_per_day.min(), "max:", rows_per_day.max())
print("Duplicate date-store-family keys:", train.duplicated(["date", "store_nbr", "family"]).sum())

#%% Cell 2 — First positive sale, store-wide zero days, and zero structure per series
# Why: the panel is balanced, so a store that had not opened yet, a closed store and a
# product a store never sells all appear as sales = 0. We separate these before treating
# any zero as "demand was zero".
# NOTE: these are PROXIES from sales alone. First positive sale is not a verified opening
# date, and a store-wide zero day is not a verified physical closure.

# Store-level daily total sales: rows = dates, columns = stores
store_daily = train.groupby(["date", "store_nbr"])["sales"].sum().unstack("store_nbr")

# First date with positive store-total sales (proxy for opening)
first_sale = (store_daily > 0).idxmax()
print("First positive-sale date per store — distribution:")
print(first_sale.value_counts().sort_index().head(), "\n")
late_openers = first_sale[first_sale > pd.Timestamp("2013-01-31")].sort_values()
print("Stores whose first sale is after Jan 2013:", len(late_openers))
print(late_openers.dt.date.to_string(), "\n")

# Store-wide zero days: dates after first positive sale on which the whole store sold nothing
closed_days = {}
for store in store_daily.columns:
    active = store_daily.loc[store_daily.index >= first_sale[store], store]
    closed_days[store] = active.index[active == 0]
closed_count = pd.Series({s: len(d) for s, d in closed_days.items()})
print("Stores with store-wide zero days after first positive sale:", (closed_count > 0).sum())
print(closed_count[closed_count > 0].sort_values(ascending=False).to_string(), "\n")

# All store-wide zero dates pooled: shared dates (holidays) or store-specific?
all_closed = pd.Series([d for dates in closed_days.values() for d in dates])
print("Most common store-wide zero dates (number of stores with zero sales that day):")
print(all_closed.value_counts().head(10).to_string(), "\n")

# Series-level zero share, counted from the store's first positive sale onwards
train = train.merge(first_sale.rename("store_open").reset_index(), on="store_nbr")
active_rows = train[train["date"] >= train["store_open"]]
zero_share = active_rows.groupby(["store_nbr", "family"])["sales"].apply(lambda s: (s == 0).mean())

buckets = pd.cut(zero_share, bins=[-0.001, 0, 0.1, 0.5, 0.999, 1.0],
                 labels=["no zeros", "0-10%", "10-50%", "50-99.9%", "all zero"])
print("Series by share of zero days (after first positive store sale):")
print(buckets.value_counts().reindex(buckets.cat.categories).to_string(), "\n")

print("All-zero series per family (families with any):")
dead = zero_share[zero_share == 1].reset_index()
print(dead["family"].value_counts().to_string())

#%% Cell 3 — Zero shares counted only on days the store sold something
# Why: cell 2 counted store-wide zero days (e.g. 1 January) as zero demand for every family.
# Here the denominator is "store-days with positive store-total sales", so a series' zero
# share reflects that family not selling while the store itself was trading.
store_total = store_daily.stack().rename("store_total").reset_index()
train = train.merge(store_total, on=["date", "store_nbr"], how="left")
trading = train[train["store_total"] > 0]
zero_share_trading = trading.groupby(["store_nbr", "family"])["sales"].apply(lambda s: (s == 0).mean())

buckets_trading = pd.cut(zero_share_trading, bins=[-0.001, 0, 0.1, 0.5, 0.999, 1.0],
                         labels=["no zeros", "0-10%", "10-50%", "50-99.9%", "all zero"])
print("Series by share of zero days (store-trading days only):")
print(pd.DataFrame({"after first sale (cell 2)": buckets.value_counts(),
                    "trading days only": buckets_trading.value_counts()})
        .reindex(buckets.cat.categories).to_string(), "\n")

#%% Cell 4 — Gross single-day outliers
# Why: one store-day can dominate an aggregate (store 39 MEATS on 2016-10-07). Rule: compare
# each value with the median of the same series over the surrounding 29 days (centred, trading
# days only) and flag values above a multiple of it. The multiple is a judgement call, so the
# count is shown for several thresholds; we only flag here, nothing is changed.
trading = trading.sort_values(["store_nbr", "family", "date"])
trading["local_median"] = (trading.groupby(["store_nbr", "family"])["sales"]
                                  .transform(lambda s: s.rolling(29, center=True, min_periods=15).median()))
trading["ratio"] = trading["sales"] / trading["local_median"].where(trading["local_median"] > 0)
for k in [5, 10, 20, 50]:
    print(f"Store-days above {k}x local median:", (trading["ratio"] > k).sum())
print("\nLargest ratios:")
print(trading.nlargest(10, "ratio")[["date", "store_nbr", "family", "sales", "local_median", "ratio"]]
      .round(1).to_string(index=False))

#%% Cell 5 — Fixed-composition aggregates for the selected families
# Why: summing over all stores mixes demand growth with store entries (8 late first sales) and
# with long store-wide zero spells (6 stores). A fixed set of stores trading throughout keeps
# the aggregate's dynamics about demand. Only gross errors (>50x local median) are replaced by
# the local median: a first try at 10x also removed store-level Friday promotion peaks in MEATS
# and the post-earthquake weeks in GROCERY I, which are real demand. (Judgement; see LOG.)
long_zero_stores = closed_count[closed_count > 10].index          # stores with long zero spells
fixed_stores = first_sale[(first_sale <= pd.Timestamp("2013-01-31"))].index.difference(long_zero_stores)
print("Stores with long zero spells:", sorted(long_zero_stores))
print("Fixed-composition stores:", len(fixed_stores))

trading["sales_clean"] = trading["sales"].where(~(trading["ratio"] > 50), trading["local_median"])
sel = trading[trading["store_nbr"].isin(fixed_stores) & trading["family"].isin(["GROCERY I", "MEATS"])]
fixed_agg = sel.groupby(["date", "family"])[["sales", "sales_clean"]].sum().reset_index()

yearly = fixed_agg.groupby(["family", fixed_agg["date"].dt.year])["sales_clean"].mean().unstack().round(0)
print("\nYearly mean daily sales, fixed composition, outliers replaced:")
print(yearly.to_string())
print("\nDays changed by outlier replacement:",
      (fixed_agg["sales"] != fixed_agg["sales_clean"]).groupby(fixed_agg["family"]).sum().to_dict())
fixed_agg.to_csv("outputs/fixed_aggregates.csv", index=False)
print("Saved outputs/fixed_aggregates.csv:", fixed_agg.shape)
