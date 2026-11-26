#%% Cell 1 — Load all raw files
# Why: one merged daily panel (date x store x family) with all context attached, so later
# analysis never re-joins files ad hoc. Train and test are stacked so the 16 forecast days
# carry calendar/holiday/promotion information. NOT everything here is known at the forecast
# origin: oil on test dates is the realized price (see Cell 3), transactions are train-only.
import pandas as pd
import os
os.makedirs("outputs", exist_ok=True)   # derived files go here (not in Git)

train = pd.read_csv("data/train.csv.gz", parse_dates=["date"])
test = pd.read_csv("data/test.csv", parse_dates=["date"])
stores = pd.read_csv("data/stores.csv")
oil = pd.read_csv("data/oil.csv", parse_dates=["date"])
holidays = pd.read_csv("data/holidays_events.csv", parse_dates=["date"])
transactions = pd.read_csv("data/transactions.csv", parse_dates=["date"])

train["split"] = "train"
test["split"] = "test"          # sales column absent in test -> NaN after concat
panel = pd.concat([train, test], ignore_index=True)
print("Panel rows:", len(panel), "| train:", len(train), "| test:", len(test))

#%% Cell 2 — Store attributes
panel = panel.merge(stores, on="store_nbr", how="left")
print("Missing store attributes:", panel[["city", "state", "type", "cluster"]].isna().sum().sum())

#%% Cell 3 — Oil: daily calendar, forward-filled
# oil.csv has trading days only (no weekends/holidays) and 43 NaN prices.
# Forward fill = "last known price", the information actually available on that day.
# The first day (2013-01-01) has no earlier price and stays NaN (no back-fill: that would use
# the next day's price).
# WARNING: oil.csv runs to 2017-08-31, so test dates carry REALIZED prices that were not known
# at the 2017-08-15 forecast origin. Use oil only as historical context or via origin-available
# lags; never as an ex-ante regressor on test dates.
oil_daily = (oil.set_index("date")
                .reindex(pd.date_range(oil["date"].min(), oil["date"].max(), freq="D"))
                .rename_axis("date"))
print("Oil NaN before fill (daily calendar):", oil_daily["dcoilwtico"].isna().sum())
oil_daily["dcoilwtico"] = oil_daily["dcoilwtico"].ffill()
panel = panel.merge(oil_daily.reset_index(), on="date", how="left")
print("Oil NaN in panel after merge:", panel["dcoilwtico"].isna().sum())

#%% Cell 4 — Holidays: keep only days actually observed, then map to stores
# transferred=True rows mark the official date of a holiday that was moved: nothing
# happens that day, so they are dropped. The day it moved to is the 'Transfer' row.
# Day-off types: Holiday, Transfer, Bridge.  Additional = days around a holiday (e.g. Christmas run-up).
# Event = national events (earthquake aftermath, World Cup, Black Friday ...).
# Work Day = a weekend day worked to make up for a Bridge.
h = holidays[~holidays["transferred"]].copy()
h["day_off"] = h["type"].isin(["Holiday", "Transfer", "Bridge"])

# Which stores each row applies to: National -> all, Regional -> state, Local -> city
nat = h[h["locale"] == "National"]
reg = h[h["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = h[h["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
nat = nat.merge(stores[["store_nbr"]], how="cross")
h_store = pd.concat([nat, reg, loc], ignore_index=True)[["date", "store_nbr", "type", "locale", "day_off"]]

# One row per date x store (several holidays can fall on the same day)
flags = (h_store.assign(
            hol_national_off=(h_store["day_off"] & (h_store["locale"] == "National")),
            hol_local_off=(h_store["day_off"] & (h_store["locale"] != "National")),
            hol_additional=(h_store["type"] == "Additional"),
            event=(h_store["type"] == "Event"),
            work_day=(h_store["type"] == "Work Day"))
           .groupby(["date", "store_nbr"])[["hol_national_off", "hol_local_off",
                                            "hol_additional", "event", "work_day"]].any()
           .reset_index())
panel = panel.merge(flags, on=["date", "store_nbr"], how="left")
flag_cols = ["hol_national_off", "hol_local_off", "hol_additional", "event", "work_day"]
panel[flag_cols] = panel[flag_cols].eq(True)   # NaN (no holiday row) -> False
print("Store-days flagged (train+test):")
print(panel.drop_duplicates(["date", "store_nbr"])[flag_cols].sum().to_string())

#%% Cell 5 — Transactions (descriptive only: not available for the test period)
# Transactions are per date x store, so this merge repeats each value once per family (33x).
# Deduplicate to date x store before summing or correlating transactions.
panel = panel.merge(transactions, on=["date", "store_nbr"], how="left")
print("Train rows without a transactions value:",
      panel.loc[panel["split"] == "train", "transactions"].isna().sum())

#%% Cell 6 — Store status PROXIES from sales (not verified openings/closures)
# first_pos_sale = first date with positive store-total sales (proxy for opening).
# before_first_sale = date before that. store_zero_day = store-total sales are 0 on a date
# after first_pos_sale (proxy for closure). Train only; unknown for test.
store_total = panel[panel["split"] == "train"].groupby(["store_nbr", "date"])["sales"].sum().rename("store_total").reset_index()
first_sale = store_total[store_total["store_total"] > 0].groupby("store_nbr")["date"].min().rename("first_pos_sale")
panel = panel.merge(first_sale.reset_index(), on="store_nbr", how="left")
panel = panel.merge(store_total, on=["store_nbr", "date"], how="left")
panel["before_first_sale"] = panel["date"] < panel["first_pos_sale"]
panel["store_zero_day"] = (panel["split"] == "train") & ~panel["before_first_sale"] & (panel["store_total"] == 0)
panel = panel.drop(columns="store_total")
print("Rows before first sale:", panel["before_first_sale"].sum(), "| rows on store-wide zero days:", panel["store_zero_day"].sum())

#%% Cell 7 — Save
# Note: the panel keeps the original dates only (25 Dec still absent) — see PLAN.md O1.
panel = panel.sort_values(["store_nbr", "family", "date"]).reset_index(drop=True)
print(panel.dtypes)
print(panel.head())
panel.to_parquet("outputs/panel.parquet", index=False)
print("Saved outputs/panel.parquet:", panel.shape)

# Sanity checks: no rows lost or duplicated by the merges, sales untouched
assert len(panel) == len(train) + len(test)
assert not panel.duplicated(["date", "store_nbr", "family"]).any()
assert abs(panel["sales"].sum() - train["sales"].sum()) < 1e-6
print("Sanity checks passed")
