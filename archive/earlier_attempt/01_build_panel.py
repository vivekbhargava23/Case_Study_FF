# 01 - Build the analysis panel
#
# Story: six raw files -> one clean table with one row per store x family x day.
#   1. load and check the raw files
#   2. build the complete daily grid (puts the missing Christmas days back)
#   3. join stores, transactions, oil and holidays (holidays matched by locale)
#   4. add calendar columns and dummies (the evidence for each dummy is in 03_calendar_effects.py)
#   5. classify every zero: real demand, or missing data written as 0? (the evidence is in 02)
#   6. save to outputs/panel.pkl, so files 02-05 start from the same table
#
# Run cell by cell (Shift+Enter). This file has no plots except one; the stories are in 02-05.

# %% 0. Setup
import os


import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import DATA_DIR, PANEL_PATH, QUAKE_SURGE, REGION

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

LONG_ZERO_RUN = 28  # zero runs at least this long count as "not stocked / not recorded" (justified in cell 10)

# %% 1. Load the six files
train = pd.read_csv(os.path.join(DATA_DIR, "train.csv"), parse_dates=["date"])
test = pd.read_csv(os.path.join(DATA_DIR, "test.csv"), parse_dates=["date"])
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])
oil = pd.read_csv(os.path.join(DATA_DIR, "oil.csv"), parse_dates=["date"])
transactions = pd.read_csv(os.path.join(DATA_DIR, "transactions.csv"), parse_dates=["date"])

for name, d in [("train", train), ("test", test), ("stores", stores), ("holidays", holidays), ("oil", oil), ("transactions", transactions)]:
    span = f"{d['date'].min().date()} .. {d['date'].max().date()}" if "date" in d else ""
    print(f"{name:13s} rows={len(d):>9,d}  cols={list(d.columns)}  {span}")

# %% 2. train: is it a clean, balanced panel?
# A panel needs exactly one row per (date, store, family). Check keys, gaps and odd values first.
print("duplicate keys:", train.duplicated(["date", "store_nbr", "family"]).sum())
print("stores:", train["store_nbr"].nunique(), " families:", train["family"].nunique(), " dates:", train["date"].nunique())

rows_per_date = train.groupby("date").size()
print("rows per date (should always be 54 x 33 = 1782):", rows_per_date.value_counts().to_dict())

all_days = pd.date_range(train["date"].min(), train["date"].max())
missing_days = all_days.difference(pd.DatetimeIndex(train["date"].unique()))
print("calendar days missing from train:", [str(d.date()) for d in missing_days])  # Christmas: stores closed

print("negative sales:", (train["sales"] < 0).sum())

# %% 3. test and stores: anything that will not join?
# Kaggle's test is 16 days; Freshflow asks for 28. We evaluate on 28-day windows cut out of train,
# so test only matters for a Kaggle submission.
print("test:", test["date"].min().date(), "..", test["date"].max().date(), " days:", test["date"].nunique())
train_series = train[["store_nbr", "family"]].drop_duplicates()
test_series = test[["store_nbr", "family"]].drop_duplicates()
print("test series that also exist in train:", len(test_series.merge(train_series)), "of", len(test_series))
print("stores in train but missing from stores.csv:", set(train["store_nbr"]) - set(stores["store_nbr"]))

# %% 4. Complete daily grid: every store x family x calendar day
# train has no rows for Dec 25 (stores closed). Later we use "sales 7 days ago"; in pandas shift(7) moves
# 7 ROWS, not 7 days, so with Christmas missing it would silently jump 8 days. A complete grid fixes that.
grid = pd.MultiIndex.from_product(
    [stores["store_nbr"].sort_values(), sorted(train["family"].unique()), all_days], names=["store_nbr", "family", "date"]
).to_frame(
    index=False
)  # 54 x 33 x 1688 = 3,008,016 rows
panel = grid.merge(train.drop(columns="id"), on=["store_nbr", "family", "date"], how="left")  # Christmas -> NaN
panel["missing_day"] = panel["sales"].isna().astype(int)  # NaN, not 0: the store was closed, there is no observation
print(panel.shape, " Christmas rows put back:", panel["missing_day"].sum())

# %% 5. Join store information and transactions
panel = panel.merge(stores, on="store_nbr", how="left")  # city, state, type, cluster: one store row -> many panel rows
panel["region"] = panel["state"].map(REGION)  # Costa / Sierra / Oriente (mapping in common.py)
print("states without a region:", panel.loc[panel["region"].isna(), "state"].unique())

# transactions = number of receipts per store and day. Coverage check before joining:
store_days = panel.groupby(["store_nbr", "date"])["sales"].sum(min_count=1).rename("store_sales").reset_index()
store_days = store_days.merge(transactions, on=["store_nbr", "date"], how="left")
print("store-days with sales > 0 but no transactions:", ((store_days["store_sales"] > 0) & store_days["transactions"].isna()).sum())
print("store-days with transactions but zero sales:", ((store_days["store_sales"] == 0) & store_days["transactions"].notna()).sum())
panel = panel.merge(transactions, on=["store_nbr", "date"], how="left")
# Kept for analysis only (05). Not usable for forecasting: unknown on future days.

# %% 6. Join oil
# Oil is quoted on trading days only. Fill weekends/holidays with the last known price.
oil_days = pd.DataFrame({"date": all_days}).merge(oil, on="date", how="left")
print("oil missing before filling:", oil_days["dcoilwtico"].isna().sum(), "of", len(oil_days))
oil_days["oil"] = oil_days["dcoilwtico"].ffill().bfill()  # bfill only for the very first day (2013-01-01)
panel = panel.merge(oil_days[["date", "oil"]], on="date", how="left")

# %% 7. Join holidays: match each holiday to the stores it applies to
# National -> every store; Regional -> stores whose state = locale_name; Local -> stores whose city = locale_name.
# Joining on date alone would give a Quito city holiday to the stores in Guayaquil.
print("local names with no store city:", set(holidays.loc[holidays["locale"] == "Local", "locale_name"]) - set(stores["city"]))
print("regional names with no store state:", set(holidays.loc[holidays["locale"] == "Regional", "locale_name"]) - set(stores["state"]))

hol = holidays[~holidays["transferred"]]  # transferred=True: the official date was NOT a day off; the 'Transfer' row is
nat = hol[hol["locale"] == "National"].merge(stores[["store_nbr"]], how="cross")
reg = hol[hol["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = hol[hol["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
hol_store = pd.concat([nat, reg, loc], ignore_index=True)[["date", "store_nbr", "type", "locale", "description"]]
print("holiday rows -> holiday x store rows:", len(hol), "->", len(hol_store))

# One 0/1 column per kind of day. They can overlap on the same day, so separate columns, not one categorical.
# Grouping follows the evidence in 03 (cells 4-5).
pre_xmas = hol_store["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"])
mothers = (hol_store["type"] == "Event") & (hol_store["description"] == "Dia de la Madre")
hol_store["hol_national"] = ((hol_store["locale"] == "National") & hol_store["type"].isin(["Holiday", "Transfer", "Bridge"])).astype(int)
hol_store["hol_local"] = ((hol_store["locale"] != "National") & hol_store["type"].isin(["Holiday", "Transfer"])).astype(int)
hol_store["pre_christmas"] = pre_xmas.astype(int)  # Dec 21-24
hol_store["hol_additional"] = ((hol_store["type"] == "Additional") & ~pre_xmas).astype(int)  # other days around holidays
hol_store["mothers_day"] = mothers.astype(int)
hol_store["event_other"] = ((hol_store["type"] == "Event") & ~mothers & ~hol_store["description"].str.contains("Terremoto")).astype(
    int
)  # quake gets its own dummy
hol_store["workday"] = (hol_store["type"] == "Work Day").astype(int)  # make-up working day

HOL_COLS = ["hol_national", "hol_local", "pre_christmas", "hol_additional", "mothers_day", "event_other", "workday"]
hol_store = hol_store.groupby(["date", "store_nbr"])[HOL_COLS].max().reset_index()  # two holidays on one day -> still 1
panel = panel.merge(hol_store, on=["date", "store_nbr"], how="left")
panel[HOL_COLS] = panel[HOL_COLS].fillna(0).astype(int)

# %% 8. Calendar columns, payday and earthquake dummies (evidence in 03)
panel["dow"] = panel["date"].dt.dayofweek  # 0 = Monday ... 6 = Sunday
panel["dom"] = panel["date"].dt.day  # day of month
panel["month"] = panel["date"].dt.month
panel["year"] = panel["date"].dt.year
panel["payday"] = (panel["dom"].eq(15) | panel["date"].dt.is_month_end).astype(int)  # wage dates from the data description
panel["post_payday"] = panel["dom"].between(1, 5).astype(int)  # days 1-5: where the payday effect actually shows (03)
panel["quake_surge"] = panel["date"].between(*QUAKE_SURGE).astype(int)  # the 6 days sales were up (03)

# %% 9. Zero classification - building blocks
# A zero is demand only if the store was open, the family was being recorded and the item was on the shelf.
# Everything else is a missing value written as 0. These totals tell them apart.
panel = panel.sort_values(["store_nbr", "family", "date"]).reset_index(drop=True)
panel["series_total"] = panel.groupby(["store_nbr", "family"])["sales"].transform("sum")
panel["store_day_total"] = panel.groupby(["store_nbr", "date"])["sales"].transform("sum")
panel["family_day_total"] = panel.groupby(["family", "date"])["sales"].transform("sum")

store_first = panel[panel["sales"] > 0].groupby("store_nbr")["date"].min().rename("store_first_sale")
series_first = panel[panel["sales"] > 0].groupby(["store_nbr", "family"])["date"].min().rename("series_first_sale")
panel = panel.merge(store_first, on="store_nbr", how="left")
panel = panel.merge(series_first, on=["store_nbr", "family"], how="left")

# Stretches: cut each series into blocks of consecutive days that are all zero or all non-zero,
# and count how long each block is. Example for one series:
#   sales:        3  0  0  0  5  0  2
#   new stretch?  T  T  F  F  T  T  T     (today zero/non-zero differs from yesterday; first day always T)
#   stretch:      1  2  2  2  3  4  5     (running count of the Ts)
#   stretch_len:  1  3  3  3  1  1  1     (days in that stretch)
# Everything is done within store x family groups, so one series never runs into the next.
is_zero = panel["sales"].eq(0)  # Christmas NaN -> False, so it ends a stretch
keys = [panel["store_nbr"], panel["family"]]
prev_is_zero = is_zero.groupby(keys).shift()  # yesterday, within the same store-family (first day: NaN)
new_stretch = is_zero.ne(prev_is_zero)  # True when today differs from yesterday, and on each series' first day
panel["stretch"] = new_stretch.groupby(keys).cumsum()
panel["stretch_len"] = panel.groupby(["store_nbr", "family", "stretch"])["sales"].transform("size")

# %% 10. Why 28 days for a "long zero run"?
# An item selling on average L units a day produces k zeros in a row with probability about exp(-k * L).
# For anything that sells regularly a month of zeros is not bad luck: it was off the shelf, not recorded,
# or out of season (school supplies, see 03 cell 10).
# Only zeros that could be demand: after the item's first sale, on days the store was open. One number per stretch.
in_scope = panel[is_zero & (panel["date"] >= panel["series_first_sale"]) & (panel["store_day_total"] > 0)]
zero_stretches = in_scope.groupby(["store_nbr", "family", "stretch"])["stretch_len"].first()
print("zero stretches after launch, store open:", len(zero_stretches))
print(zero_stretches.describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]).round(1))

plt.figure(figsize=(9, 4))
plt.hist(zero_stretches.clip(upper=120), bins=120, log=True)
plt.axvline(LONG_ZERO_RUN, color="red", ls="--", label=f"cut-off = {LONG_ZERO_RUN} days")
plt.xlabel("length of zero stretch (days, capped at 120)")
plt.ylabel("number of stretches (log scale)")
plt.title("Most zero runs last 1-3 days (intermittent demand); the long tail is something else")
plt.legend()
plt.show()

# %% 11. Assign one zero type to every row (first matching rule wins)
rules = [
    ("missing_day", panel["sales"].isna()),  # Christmas
    ("positive", panel["sales"] > 0),
    ("never_sells", panel["series_total"] == 0),  # store never carries the family
    ("store_not_open", panel["date"] < panel["store_first_sale"]),  # store opened later
    ("store_closed", panel["store_day_total"] == 0),  # whole store sold nothing that day
    ("family_not_recorded", panel["family_day_total"] == 0),  # no store sold this family that day
    ("pre_launch", panel["date"] < panel["series_first_sale"]),  # store open, item not yet sold there
    ("long_zero_run", panel["stretch_len"] >= LONG_ZERO_RUN),  # 28+ zeros in a row
]
panel["zero_type"] = np.select([cond for _, cond in rules], [name for name, _ in rules], default="genuine_zero")

# Only positive sales and genuine zeros are demand. Everything else is excluded when we ESTIMATE anything.
# When we EVALUATE a forecast, the actual is the actual - nothing is dropped there.
panel["use_in_fit"] = panel["zero_type"].isin(["positive", "genuine_zero"]).astype(int)

counts = panel["zero_type"].value_counts()
print(pd.DataFrame({"rows": counts, "share_%": (100 * counts / len(panel)).round(2)}))

# %% 12. Save the panel
panel = panel.drop(columns=["series_total", "store_day_total", "family_day_total", "stretch", "stretch_len"])
for col in ["family", "city", "state", "region", "type", "zero_type"]:
    panel[col] = panel[col].astype("category")  # text columns as categories: same content, a third of the memory
os.makedirs(os.path.dirname(PANEL_PATH), exist_ok=True)
panel.to_pickle(PANEL_PATH)
print(panel.shape, f"{panel.memory_usage(deep=True).sum() / 1e9:.2f} GB in memory -> saved to {PANEL_PATH}")
print(panel.dtypes)
