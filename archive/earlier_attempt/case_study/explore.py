# explore.py - exploratory analysis (README steps 2, 3, 4, 7, 8, 9)
#
#   Step 2  national daily sales
#   Step 3  zero types over time; estimation sample
#   Step 4  weekday index, national and by store type
#   Step 7  day-of-month (pay-cycle) index
#   Step 8  special-day indices; distinct dates per holiday dummy
#   Step 9  seasonality: school supplies by region; seasonal step into the test window
#
# Indices: 1.00 = normal day. Input: output/panel.pkl (build_data.py).

#%% Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 40)

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
panel = pd.read_pickle(os.path.join(HERE, "output", "panel.pkl"))
holidays = pd.read_csv(os.path.join(HERE, "..", "data", "holidays_events.csv"), parse_dates=["date"])

SAMPLE_START = "2015-07-01"
QUAKE_SURGE = ("2016-04-17", "2016-04-22")
national_days = holidays.loc[(holidays["locale"] == "National") & ~holidays["transferred"], "date"]

# National daily total; zero totals and Jan 1 (stores closed) set to missing
daily = panel.groupby("date")["sales"].sum(min_count=1)
daily = daily.where(daily > 0)
daily[(daily.index.month == 1) & (daily.index.day == 1)] = np.nan

#%% Step 2. National daily sales
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(daily.index, daily.values, lw=0.5)
ax.axvline(pd.Timestamp("2016-04-16"), color="red", ls="--", lw=1.2, label="earthquake 2016-04-16")
for year in range(2013, 2018):
    ax.axvline(pd.Timestamp(f"{year}-01-01"), color="grey", ls=":", lw=0.8)   # Jan 1: stores closed
ax.set_title("Total sales per day, all stores and families")
ax.legend(loc="upper left", fontsize=8)
plt.show()
# Result: weekly cycle; level shifts between 2014-01 and 2015-06; spike after 2016-04-16; Jan 1 closures.

#%% Step 3. Zero types over time; estimation sample
month = panel["date"].dt.to_period("M").dt.to_timestamp()
shares = pd.crosstab(month, panel["zero_type"], normalize="index").drop(columns="positive")
shares = shares[shares.mean().sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(12, 4.5))
ax.stackplot(shares.index, shares.T.values, labels=shares.columns, alpha=0.85)
ax.axvline(pd.Timestamp(SAMPLE_START), color="black", ls="--", lw=1)
ax.set_title("Share of rows with zero sales, by zero type and month (dashed: estimation sample start)")
ax.legend(loc="upper right", fontsize=8)
plt.show()

counts = panel["zero_type"].value_counts()
print("share of zeros that are demand (observed_zero):", round(100 * counts["observed_zero"] / counts.drop("positive").sum(), 1), "%")
recent = panel[panel["date"] >= SAMPLE_START]
print("usable rows from", SAMPLE_START, ":", round(100 * recent["use_in_fit"].mean(), 1), "%")
# Result: family_not_recorded = 11.05% of all rows, concentrated before 2015-07 (level shifts in Step 2).
#         Zeros that are demand (observed_zero): 26.3% of zeros. Usable rows from 2015-07-01: 92.2%.
# Decision: estimation sample from 2015-07-01; demand rows only (use_in_fit = 1).

#%% Step 4. Weekday index, national and by store type
# Index = sales / centred 28-day average (4 of each weekday; removes trend), mean by weekday.
# Sample from 2015-07-01; national holidays, Jan 1 and the earthquake surge excluded.
by_type = recent.groupby(["type", "date"], observed=True)["sales"].sum().unstack("type")
by_type["national"] = by_type.sum(axis=1)
by_type = by_type.where(by_type > 0)
by_type[(by_type.index.month == 1) & (by_type.index.day == 1)] = np.nan
ratio = by_type / by_type.rolling(28, center=True, min_periods=20).mean()
ratio = ratio[~ratio.index.isin(national_days) & ~((ratio.index >= QUAKE_SURGE[0]) & (ratio.index <= QUAKE_SURGE[1]))]
weekday = ratio.groupby(ratio.index.dayofweek).mean()
weekday.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
print(weekday.round(2))

ax = weekday.drop(columns="national").plot(marker="o", figsize=(8, 4), alpha=0.7)
weekday["national"].plot(ax=ax, color="black", lw=3, label="national")
ax.axhline(1, color="black", lw=0.5)
ax.legend(fontsize=8)
ax.set_title("Weekday index: national (black) and by store type")
plt.show()
# Result: national Sun 1.30, Sat 1.20, Thu 0.78. Type A: Sun 1.41, Thu 0.72. Type C: Sun 1.17, Mon 1.04.
# Decision: weekday pattern taken from each store-family's own last 4 weeks.

#%% Step 7. Day-of-month (pay-cycle) index
# National ratio from Step 4 divided by the national weekday index, mean by day of month.
r = ratio["national"]
dom = (r / weekday["national"].values[r.index.dayofweek]).groupby(r.index.day).mean()
print(dom.round(2).to_frame("index").T)
plt.figure(figsize=(12, 3.5))
plt.bar(dom.index, dom.values)
plt.axhline(1, color="black", lw=0.5)
plt.ylim(0.85, 1.3)
plt.xticks(range(1, 32))
plt.title("Day-of-month index, national (1.00 = normal; weekday and trend removed)")
plt.show()
# Result: day 1 = 1.24, days 2-5 = 1.17-1.06, days 9-14 = 0.93-0.96, day 15 = 0.98, day 26 = 0.91, day 31 = 1.08.
#         Wage dates (data description): 15th and last day of the month. Same shape in all regions and store
#         types (../04_regions_and_store_types.py).
# Decision: national day-of-month index as covariate.

#%% Step 8. Special-day indices; distinct dates per holiday dummy
# Index = sales on the day / mean of the same weekday 7 days before and 7 days after. All years.
vs_nb = daily / (0.5 * (daily.shift(7) + daily.shift(-7)))
hol = holidays[~holidays["transferred"] & (holidays["locale"] == "National")]
groups = {
    "National days off (avg)": hol.loc[hol["type"].isin(["Holiday", "Transfer", "Bridge"]), "date"],
    "Labour Day (May 1)": hol.loc[hol["description"] == "Dia del Trabajo", "date"],
    "Good Friday": hol.loc[hol["description"] == "Viernes Santo", "date"],
    "Dec 21-24": hol.loc[hol["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"]), "date"],
    "Mother's Day": hol.loc[(hol["type"] == "Event") & (hol["description"] == "Dia de la Madre"), "date"],
}
special = pd.Series({name: vs_nb.reindex(dates).mean() for name, dates in groups.items()})
print(special.round(2))
plt.figure(figsize=(9, 3.5))
plt.barh(special.index[::-1], special.values[::-1])
plt.axvline(1, color="black", lw=0.5)
plt.xlim(0.5, 1.7)
plt.title("Special days (1.00 = normal day)")
plt.tight_layout()
plt.show()

# Distinct dates per dummy in the estimation sample (a national effect is identified by dates, not rows)
sample = panel[(panel["use_in_fit"] == 1) & (panel["date"] >= SAMPLE_START)]
dummies = ["hol_national", "hol_local", "pre_christmas", "mothers_day"]
print(pd.Series({c: sample.loc[sample[c] == 1, "date"].nunique() for c in dummies}, name="dates from 2015-07"))
# Result: national days off 1.16, Labour Day 1.55, Good Friday 0.99, Dec 21-24 1.27, Mother's Day 0.71 (0.70-0.73
#         in all 5 years). Dates from 2015-07: national 22, local 53, Dec 21-24 8, Mother's Day 2.
# Decision: pooled index for national days off; pooled index for local holidays; separate indices for
#           Dec 21-24 and Mother's Day.

#%% Step 9. Seasonality: school supplies by region; seasonal step into the test window
# Monthly sales of SCHOOL AND OFFICE SUPPLIES relative to each region's average month (2015-07 to 2017-07).
usable = sample[sample["date"] < "2017-08-01"]
school = usable[usable["family"] == "SCHOOL AND OFFICE SUPPLIES"]
school_month = school.groupby(["region", school["date"].dt.to_period("M").dt.to_timestamp()], observed=True)["sales"].sum().unstack("region")
school_index = school_month[["Costa", "Sierra"]] / school_month[["Costa", "Sierra"]].mean()
ax = school_index.plot(marker="o", figsize=(12, 4))
ax.axhline(1, color="black", lw=0.5)
ax.set_title("SCHOOL AND OFFICE SUPPLIES: monthly sales vs the region's average month")
plt.show()

# Seasonal step = mean daily sales Jul 19 - Aug 15 / mean daily sales of the 28 days before, 2015 and 2016.
fam = panel[panel["use_in_fit"] == 1].groupby(["family", "date"], observed=True)["sales"].sum().unstack("family")
steps = pd.DataFrame({y: fam.loc[f"{y}-07-19":f"{y}-08-15"].mean() / fam.loc[f"{y}-06-21":f"{y}-07-18"].mean() for y in [2015, 2016]})
print(steps.loc[["GROCERY I", "BEVERAGES", "PRODUCE", "DAIRY", "SCHOOL AND OFFICE SUPPLIES", "HOME APPLIANCES"]].round(2))
# Result: school supplies peak Mar-May (Costa) and Aug-Sep (Sierra). Steps 2015/2016: GROCERY I 1.02/0.97,
#         BEVERAGES 0.96/1.00, PRODUCE 0.97/0.95, DAIRY 0.96/0.94, SCHOOL AND OFFICE SUPPLIES 3.88/2.86,
#         HOME APPLIANCES 7.13/1.07.
# Decision: seasonal step per family and region (same window one year earlier) tested in forecast.py, Step 11.
