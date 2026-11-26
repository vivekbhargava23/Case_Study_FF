#%% Cell 1 — Compare recent family aggregates before choosing examples
# Why: the demonstration series should differ in scale and zero structure,
# while reflecting conditions near the August 2017 forecast origin.
import pandas as pd

train = pd.read_csv("data/train.csv.gz", parse_dates=["date"])
last_date = train["date"].max()
recent = train[train["date"] >= last_date - pd.Timedelta(days=364)]
family_daily = recent.groupby(["date", "family"], as_index=False)["sales"].sum()
family_summary = family_daily.groupby("family")["sales"].agg(["mean", "std"])
family_summary["zero_share"] = family_daily["sales"].eq(0).groupby(
    family_daily["family"]
).mean()
family_summary["cv"] = family_summary["std"] / family_summary["mean"]
print("Recent window:", recent["date"].min().date(), "to", last_date.date(),
      "| observed days:", recent["date"].nunique())
print("\nTen largest family aggregates (daily sales):")
print(family_summary.sort_values("mean", ascending=False).head(10).round(3))
print("\nSCHOOL AND OFFICE SUPPLIES aggregate:")
print(family_summary.loc[["SCHOOL AND OFFICE SUPPLIES"]].round(3))

#%% Cell 2 — Check full-history availability of forecast and diagnostic examples
# Why: a zero before a family is sold cannot safely be treated as low demand.
chosen = pd.concat([
    train[train["family"] == "GROCERY I"].groupby("date", as_index=False)["sales"]
        .sum().assign(series="GROCERY I — all stores"),
    train[(train["store_nbr"] == 3) & (train["family"] == "GROCERY I")]
        [["date", "sales"]].assign(series="GROCERY I — store 3"),
    train[train["family"] == "MEATS"].groupby("date", as_index=False)["sales"]
        .sum().assign(series="MEATS — all stores"),
    train[train["family"] == "SCHOOL AND OFFICE SUPPLIES"]
        .groupby("date", as_index=False)["sales"]
        .sum().assign(series="SCHOOL AND OFFICE SUPPLIES — all stores")
], ignore_index=True)

for name, series in chosen.groupby("series"):
    first_positive = series.loc[series["sales"] > 0, "date"].min()
    recent_series = series[series["date"] >= last_date - pd.Timedelta(days=364)]
    print("\n", name)
    print("first positive:", first_positive.date(),
          "| full-history zero share:", round(series["sales"].eq(0).mean(), 3),
          "| recent zero share:", round(recent_series["sales"].eq(0).mean(), 3))
    print("mean sales by year:",
          series.groupby(series["date"].dt.year)["sales"].mean().round(1).to_dict())

#%% Cell 3 — Compare weekday shape for two aggregate forecast candidates
# Why: a distinct weekday pattern gives the second family a separate modeling question.
for family in ["GROCERY I", "MEATS"]:
    daily = recent[recent["family"] == family].groupby("date")["sales"].sum()
    weekday_mean = daily.groupby(daily.index.dayofweek).mean()
    print(family, "recent Friday/Tuesday mean ratio:",
          round(weekday_mean.loc[4] / weekday_mean.loc[1], 2))
