#%% Cell 1 — Identify the stable-history store set and its daily coverage
# Why: the selected aggregate must not grow just because new stores entered the data.
from pathlib import Path
import pandas as pd

panel = pd.read_parquet("outputs/panel.parquet")
fixed = pd.read_csv("outputs/fixed_aggregates.csv", parse_dates=["date"])
assert not panel.duplicated(["date", "store_nbr", "family"]).any()
store_day = panel.drop_duplicates(["date", "store_nbr"])
store_summary = store_day[store_day["split"] == "train"].groupby("store_nbr").agg(
    first_sale=("first_pos_sale", "first"), zero_days=("store_zero_day", "sum"))
fixed_ids = store_summary[(store_summary["first_sale"] <= pd.Timestamp("2013-01-31")) &
                          (store_summary["zero_days"] <= 10)].index
assert len(fixed_ids) == 40
contributing = store_day[(store_day["split"] == "train") &
                         store_day["store_nbr"].isin(fixed_ids) &
                         ~store_day["store_zero_day"] &
                         ~store_day["before_first_sale"]].groupby("date")["store_nbr"].nunique()

#%% Cell 2 — Form the two fixed-store aggregates and Store 3 example
# Why: use Claude's audited gross-outlier adjustment without repeating raw-file joins.
aggregate = panel[panel["store_nbr"].isin(fixed_ids) &
                  panel["family"].isin(["GROCERY I", "MEATS"])].groupby(
    ["date", "split", "family"], as_index=False
).agg(promotion_items=("onpromotion", "sum"),
      oil_price_filled=("dcoilwtico", "first"),
      national_day_off=("hol_national_off", "max"),
      additional_holiday=("hol_additional", "max"),
      event=("event", "max"), work_day=("work_day", "max"))
aggregate = aggregate.merge(fixed[["date", "family", "sales_clean"]],
                            on=["date", "family"], how="left", validate="m:1")
aggregate = aggregate.rename(columns={"sales_clean": "sales"})
aggregate = aggregate.merge(contributing.rename("contributing_stores"),
                            on="date", how="left", validate="m:1")
# Seven training dates have only 39 contributors; mark them missing pending review.
aggregate.loc[(aggregate["split"] == "train") &
              (aggregate["contributing_stores"] < 40), "sales"] = float("nan")
aggregate.loc[aggregate["split"] == "test", "oil_price_filled"] = float("nan")
aggregate["series"] = aggregate["family"] + " — fixed 40 stores"
aggregate["local_day_off"] = pd.NA

store3 = panel[(panel["store_nbr"] == 3) & (panel["family"] == "GROCERY I")][
    ["date", "split", "sales", "onpromotion", "dcoilwtico", "hol_national_off",
     "hol_local_off", "hol_additional", "event", "work_day"]].copy()
store3 = store3.rename(columns={
    "onpromotion": "promotion_items", "dcoilwtico": "oil_price_filled",
    "hol_national_off": "national_day_off", "hol_local_off": "local_day_off",
    "hol_additional": "additional_holiday"})
store3["series"] = "GROCERY I — store 3"
store3["contributing_stores"] = pd.NA
store3.loc[store3["split"] == "test", "oil_price_filled"] = float("nan")
selected = pd.concat([aggregate.drop(columns="family"), store3], ignore_index=True)

#%% Cell 3 — Add transaction context once per store-day
# Why: the full panel repeats a store's receipt count across 33 families.
tx_total = store_day.groupby("date")["transactions"].sum(min_count=1).rename("transactions_total")
reporting = store_day.groupby("date")["transactions"].count().rename("reporting_stores")
tx_store3 = store_day[store_day["store_nbr"] == 3][
    ["date", "transactions"]].rename(columns={"transactions": "transactions_store3"})
selected = selected.merge(tx_total, on="date", how="left", validate="m:1")
selected = selected.merge(reporting, on="date", how="left", validate="m:1")
selected = selected.merge(tx_store3, on="date", how="left", validate="m:1")
selected.loc[selected["split"] == "test", "reporting_stores"] = float("nan")
selected["weekday"] = selected["date"].dt.day_name()
selected["payday"] = selected["date"].dt.day.eq(15) | selected["date"].dt.is_month_end
selected = selected.sort_values(["series", "date"]).reset_index(drop=True)

#%% Cell 4 — Validate the grain and save the derived view
# Why: the 28-day business forecast must not inherit test sales, receipts, or future oil.
assert len(selected) == 3 * panel["date"].nunique()
assert not selected.duplicated(["date", "series"]).any()
assert selected.loc[selected["split"] == "test", "sales"].isna().all()
assert selected.loc[selected["split"] == "test", "transactions_total"].isna().all()
assert selected.loc[selected["split"] == "test", "oil_price_filled"].isna().all()
Path("outputs").mkdir(exist_ok=True)
selected.to_csv("outputs/selected_daily_context.csv", index=False)
print("Selected rows/series:", len(selected), "/", selected["series"].nunique())
print("Fixed stores:", len(fixed_ids), "| days with 39 contributors:", int(contributing.eq(39).sum()))
print("Train dates with missing fixed-aggregate sales:",
      selected[(selected["split"] == "train") &
               selected["series"].str.contains("fixed 40") &
               selected["sales"].isna()]["date"].nunique())
print("Train/test dates:", selected.groupby("split")["date"].nunique().to_dict())

#%% Cell 5 — Recheck recent calendar patterns on the corrected series
# Why: raw all-store ratios and correlations included entry and an extreme MEATS value.
last_train_date = selected.loc[selected["split"] == "train", "date"].max()
recent = selected[(selected["split"] == "train") &
                  (selected["date"] >= last_train_date - pd.Timedelta(days=364)) &
                  selected["sales"].notna()].copy()
recent["weekday_normalized"] = recent["sales"] / recent.groupby(
    ["series", "weekday"])["sales"].transform("mean")
for name, series in recent.groupby("series"):
    weekday_mean = series.groupby(series["date"].dt.dayofweek)["sales"].mean()
    payday_ratio = (series.loc[series["payday"], "weekday_normalized"].mean() /
                    series.loc[~series["payday"], "weekday_normalized"].mean())
    print(name, "days:", len(series),
          "| Friday/Tuesday:", round(weekday_mean.loc[4] / weekday_mean.loc[1], 2),
          "| promotion-sales correlation:", round(series["promotion_items"].corr(series["sales"]), 3),
          "| payday ratio:", round(payday_ratio, 3))

# The one suspect MEATS value changes both the weekday and promotion summaries.
meat_dates = recent[recent["series"] == "MEATS — fixed 40 stores"][
    ["date", "promotion_items"]]
meat_raw = fixed[fixed["family"] == "MEATS"].merge(
    meat_dates, on="date", how="inner", validate="1:1")
raw_weekday = meat_raw.groupby(meat_raw["date"].dt.dayofweek)["sales"].mean()
print("MEATS uncorrected sensitivity — Friday/Tuesday:",
      round(raw_weekday.loc[4] / raw_weekday.loc[1], 2),
      "| promotion-sales correlation:",
      round(meat_raw["sales"].corr(meat_raw["promotion_items"]), 3))
