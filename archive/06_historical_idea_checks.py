#%% Cell 1 — Check the month-start pattern on fixed-composition sales
# Why: the older case study suggested days 1–5, while our current payday flag uses pay dates.
import pandas as pd

fixed = pd.read_csv("outputs/fixed_aggregates.csv", parse_dates=["date"])
holidays = pd.read_csv("data/holidays_events.csv", parse_dates=["date"])
national_dates = set(holidays.loc[
    holidays["locale"].eq("National") & ~holidays["transferred"], "date"])

for family in ["GROCERY I", "MEATS"]:
    sales = fixed[fixed["family"] == family].set_index("date")["sales_clean"].asfreq("D")
    # Centred smoothing is descriptive and uses later dates; never use it in a forecast fold.
    ratio = sales / sales.rolling(28, center=True, min_periods=20).mean()
    ratio = ratio.loc["2015-07-01":].dropna()
    ratio = ratio[~ratio.index.isin(national_dates)]
    ratio = ratio[~ratio.index.to_series().between("2016-04-17", "2016-04-22")]
    weekday_mean = ratio.groupby(ratio.index.dayofweek).mean()
    adjusted = ratio / weekday_mean.loc[ratio.index.dayofweek].to_numpy()
    first_five = adjusted[adjusted.index.day <= 5]
    days_nine_to_fourteen = adjusted[(adjusted.index.day >= 9) & (adjusted.index.day <= 14)]
    day_fifteen = adjusted[adjusted.index.day == 15]
    print(family, "days 1–5:", len(first_five), round(first_five.mean(), 3),
          "| days 9–14:", len(days_nine_to_fourteen), round(days_nine_to_fourteen.mean(), 3),
          "| day 15:", len(day_fifteen), round(day_fifteen.mean(), 3))

#%% Cell 2 — Check the five Mother's Day events against nearby Sundays
# Why: a named event may behave differently from a pooled national holiday flag.
mothers_days = holidays.loc[(holidays["type"] == "Event") &
                            (holidays["description"] == "Dia de la Madre"), "date"]
for family in ["GROCERY I", "MEATS"]:
    sales = fixed[fixed["family"] == family].set_index("date")["sales_clean"].asfreq("D")
    comparisons = []
    for date in mothers_days:
        neighbours = sales.loc[[date - pd.Timedelta(days=7), date + pd.Timedelta(days=7)]]
        comparisons.append(sales.loc[date] / neighbours.mean())
    print(family, "Mother's Day dates:", len(comparisons),
          "| mean/nearby Sundays:", round(pd.Series(comparisons).mean(), 3),
          "| range:", tuple(pd.Series(comparisons).round(3).agg(["min", "max"])))

#%% Cell 3 — Decompose the earthquake sales surge into receipts and basket size
# Why: transactions describe the shock mechanism, but are unavailable for future forecasts.
panel = pd.read_parquet("outputs/panel.parquet")
store_day = panel[panel["split"] == "train"].groupby(["date", "store_nbr"]).agg(
    sales=("sales", "sum"), transactions=("transactions", "first")).reset_index()
store_day = store_day[store_day["transactions"] > 0]
daily = store_day.groupby("date").agg(
    sales=("sales", "sum"), transactions=("transactions", "sum"),
    reporting_stores=("store_nbr", "nunique"))
daily["basket_sales_per_receipt"] = daily["sales"] / daily["transactions"]
pre_quake = daily.loc["2016-03-19":"2016-04-15"]
weekday_base = pre_quake.groupby(pre_quake.index.dayofweek).mean()
quake_monday = daily.loc[pd.Timestamp("2016-04-18")]
normal_monday = weekday_base.loc[0]
print("2016-04-18 vs four prior Mondays — sales:",
      round(quake_monday["sales"] / normal_monday["sales"], 2),
      "| receipts:", round(quake_monday["transactions"] / normal_monday["transactions"], 2),
      "| basket:", round(quake_monday["basket_sales_per_receipt"] /
                         normal_monday["basket_sales_per_receipt"], 2),
      "| reporting stores:", int(quake_monday["reporting_stores"]))
print("First positive recorded promotion date:",
      panel.loc[panel["onpromotion"] > 0, "date"].min().date())
