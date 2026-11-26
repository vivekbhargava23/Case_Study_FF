# build_data.py - data audit and daily panel (README step 1)
#
#   1.1 load and audit train, stores, holidays
#   1.2 complete daily grid (store x family x day)
#   1.3 store information and region
#   1.4 holidays matched to stores by locale -> holiday dummies
#   1.5 calendar columns
#   1.6 zero classification: which zeros are demand
#   1.7 save to output/panel.pkl
#
# Input: Kaggle CSV files in ../data. Output: output/panel.pkl.

#%% 1.0 Setup
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
DATA_DIR = os.path.join(HERE, "..", "data")
OUT_DIR = os.path.join(HERE, "output")
os.makedirs(OUT_DIR, exist_ok=True)

# Mainland region by province (external geographic mapping)
REGION = {"Esmeraldas": "Costa", "Manabi": "Costa", "Santa Elena": "Costa", "Guayas": "Costa", "Los Rios": "Costa",
          "El Oro": "Costa", "Santo Domingo de los Tsachilas": "Costa",
          "Imbabura": "Sierra", "Pichincha": "Sierra", "Cotopaxi": "Sierra", "Tungurahua": "Sierra",
          "Bolivar": "Sierra", "Chimborazo": "Sierra", "Azuay": "Sierra", "Loja": "Sierra", "Pastaza": "Oriente"}

#%% 1.1 Load and audit
train = pd.read_csv(os.path.join(DATA_DIR, "train.csv"), parse_dates=["date"])
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])

if train.duplicated(["date", "store_nbr", "family"]).any():
    raise ValueError("duplicate (date, store, family) rows in train.csv")
if (train["sales"] < 0).any():
    raise ValueError("negative sales in train.csv")

all_days = pd.date_range(train["date"].min(), train["date"].max())
rows_per_date = train.groupby("date").size()
print("period:", all_days[0].date(), "..", all_days[-1].date(), f"({len(all_days)} days)")
print("stores:", train["store_nbr"].nunique(), " families:", train["family"].nunique(),
      " rows per date:", rows_per_date.unique())
print("calendar days missing:", [str(d.date()) for d in all_days.difference(rows_per_date.index)])
# Result: 1,688 days; 1,782 rows on every date; missing: 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25.

#%% 1.2 Complete daily grid
# Christmas rows added with sales = NaN (not 0). On the complete grid a shift of 7 rows = 7 days.
grid = pd.MultiIndex.from_product(
    [stores["store_nbr"].sort_values(), sorted(train["family"].unique()), all_days],
    names=["store_nbr", "family", "date"]).to_frame(index=False)
panel = grid.merge(train.drop(columns="id"), on=["store_nbr", "family", "date"], how="left", validate="one_to_one")
print("grid:", panel.shape, " Christmas rows added:", panel["sales"].isna().sum())

#%% 1.3 Store information and region
panel = panel.merge(stores, on="store_nbr", how="left", validate="many_to_one")
panel["region"] = panel["state"].map(REGION)

#%% 1.4 Holidays, matched to the stores they apply to
# National -> all stores; Regional -> stores in that province; Local -> stores in that city.
# Rows with transferred = True are dropped; the corresponding 'Transfer' row carries the day off.
print("local names without a store city:", set(holidays.loc[holidays["locale"] == "Local", "locale_name"]) - set(stores["city"]))
print("regional names without a store province:", set(holidays.loc[holidays["locale"] == "Regional", "locale_name"]) - set(stores["state"]))
hol = holidays[~holidays["transferred"]]
nat = hol[hol["locale"] == "National"].merge(stores[["store_nbr"]], how="cross")
reg = hol[hol["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = hol[hol["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
hol_store = pd.concat([nat, reg, loc], ignore_index=True)

hol_store["hol_national"] = ((hol_store["locale"] == "National") & hol_store["type"].isin(["Holiday", "Transfer", "Bridge"])).astype(int)
hol_store["hol_local"] = ((hol_store["locale"] != "National") & hol_store["type"].isin(["Holiday", "Transfer"])).astype(int)
hol_store["pre_christmas"] = hol_store["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"]).astype(int)
hol_store["mothers_day"] = ((hol_store["type"] == "Event") & (hol_store["description"] == "Dia de la Madre")).astype(int)
HOL_COLS = ["hol_national", "hol_local", "pre_christmas", "mothers_day"]

hol_store = hol_store.groupby(["date", "store_nbr"])[HOL_COLS].max().reset_index()   # one row per store-date
panel = panel.merge(hol_store, on=["date", "store_nbr"], how="left", validate="many_to_one")
panel[HOL_COLS] = panel[HOL_COLS].fillna(0).astype(int)

#%% 1.5 Calendar columns
panel["dow"] = panel["date"].dt.dayofweek     # 0 = Monday
panel["dom"] = panel["date"].dt.day
panel["quake_surge"] = panel["date"].between("2016-04-17", "2016-04-22").astype(int)   # earthquake 2016-04-16; elevated sales 04-17 to 04-22

#%% 1.6 Zero classification
# Rules in order, first match wins. Demand rows (use_in_fit = 1): positive sales and observed_zero.
panel = panel.sort_values(["store_nbr", "family", "date"]).reset_index(drop=True)
series_total = panel.groupby(["store_nbr", "family"])["sales"].transform("sum")
store_day_total = panel.groupby(["store_nbr", "date"])["sales"].transform("sum")
family_day_total = panel.groupby(["family", "date"])["sales"].transform("sum")
selling = panel[panel["sales"] > 0]
store_first = panel["store_nbr"].map(selling.groupby("store_nbr")["date"].min())                 # store opening
series_first = panel[["store_nbr", "family"]].merge(
    selling.groupby(["store_nbr", "family"])["date"].min().rename("first").reset_index(),
    on=["store_nbr", "family"], how="left")["first"]                                              # item launch in that store

rules = [
    ("missing_day",         panel["sales"].isna()),              # Christmas
    ("positive",            panel["sales"] > 0),
    ("never_sells",         series_total == 0),                  # store never carries the family
    ("store_not_open",      panel["date"] < store_first),        # before the store's first sale
    ("store_closed",        store_day_total == 0),               # the whole store sold nothing that day
    ("family_not_recorded", family_day_total == 0),              # no store in the country sold the family that day
    ("pre_launch",          panel["date"] < series_first),       # before the item's first sale in that store
]
panel["zero_type"] = np.select([c for _, c in rules], [n for n, _ in rules], default="observed_zero")
panel["use_in_fit"] = panel["zero_type"].isin(["positive", "observed_zero"]).astype(int)   # rows that count as demand

counts = panel["zero_type"].value_counts()
print(pd.DataFrame({"rows": counts, "share_%": (100 * counts / len(panel)).round(2)}))
# Result: positive 68.54%, family_not_recorded 11.05%, observed_zero 8.27%, store_not_open 7.13%,
#         never_sells 2.97%, pre_launch 1.16%, store_closed 0.64%, missing_day 0.24%.

#%% 1.7 Save
for col in ["family", "city", "state", "region", "type", "zero_type"]:
    panel[col] = panel[col].astype("category")
panel.to_pickle(os.path.join(OUT_DIR, "panel.pkl"))
print("saved:", panel.shape)
