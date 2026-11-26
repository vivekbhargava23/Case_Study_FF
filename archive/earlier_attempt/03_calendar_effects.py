# 03 - Calendar effects: what moves demand on specific days
#
# Story: demand has a weekly rhythm, a pay-cycle rhythm within the month, and a few special days.
# Every effect is shown as an INDEX: 1.00 = a normal day, 1.18 = 18% above normal, 0.71 = 29% below.
#   1. national daily sales with the known shocks marked
#   2. what a "normal day" is
#   3. weekday index
#   4. day-of-month index (the pay cycle)
#   5. which holidays and events move sales
#   6. the Christmas run-up
#   7. the earthquake
#   8. how many dates identify each dummy
#   9. annual seasonality: which families have a yearly pattern?
#  10. school supplies: two school calendars, one per region
#  11. the seasonal step into the forecast window: does it repeat from year to year?
#
# The dummies built in 01 follow these results. Needs outputs/panel.pkl from 01_build_panel.py.

#%% 0. Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from common import DATA_DIR, PANEL_PATH, SAMPLE_START, QUAKE_SURGE, add_shock_markers

pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 60)
pd.set_option("display.max_columns", 30)
panel = pd.read_pickle(PANEL_PATH)
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])

# National total sales per day: every calendar effect below is measured on this series
daily = panel.groupby("date")["sales"].sum(min_count=1).to_frame("total")   # Christmas stays NaN
daily["total"] = daily["total"].where(daily["total"] > 0)                    # a day with zero total = all closed -> no observation
# Jan 1: almost every store is closed, like Christmas. Treat it as no observation too. (Needed explicitly:
# in 2017 the Jan 1 holiday was formally transferred to Jan 2, so a holiday filter alone misses it.)
daily.loc[(daily.index.month == 1) & (daily.index.day == 1), "total"] = np.nan

#%% 1. National daily sales with the known shocks marked
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(daily.index, daily["total"], lw=0.5)
add_shock_markers(ax)
ax.set_title("Total sales per day, all stores and families")
ax.legend(loc="upper left", fontsize=8)
plt.show()
# Collapses on Jan 1 (dotted lines) and the earthquake spike (red). Inside the grey band the level jumps
# around because whole families were not recorded (02): the step up at the start of 2014 and the dips in
# 2014 and early 2015 are the recording system, not demand. From mid-2015 the series is clean.

#%% 2. What is a "normal day"?
# Compare each day with the average of the 28 days around it (14 before, 14 after). 28 days hold exactly
# 4 Mondays, 4 Tuesdays, ... so this average is not tilted towards any weekday, and it follows the trend.
#   ratio = sales today / average daily sales of the 28 days around it
# We only use the clean sample (from SAMPLE_START) and leave out national holidays and the quake surge,
# so they do not distort the weekday and day-of-month patterns.
national_days = holidays.loc[(holidays["locale"] == "National") & ~holidays["transferred"], "date"]
daily["ratio"] = daily["total"] / daily["total"].rolling(28, center=True, min_periods=20).mean()
normal = daily.loc[SAMPLE_START:].copy()
normal = normal[~normal.index.isin(national_days)
                & ~((normal.index >= QUAKE_SURGE[0]) & (normal.index <= QUAKE_SURGE[1]))]
print("days used for the weekday and day-of-month indices:", len(normal))

#%% 3. Weekday index
weekday_index = normal.groupby(normal.index.dayofweek)["ratio"].mean()
weekday_index.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
print(weekday_index.round(3))

plt.figure(figsize=(7, 3.5))
plt.bar(weekday_index.index, weekday_index.values)
plt.axhline(1, color="black", lw=0.5)
plt.ylim(0.7, 1.4)
plt.title("Weekday index (1.00 = average day)")
plt.show()
# Weekend shopping: Saturday and Sunday well above average, Thursday the weakest day.

#%% 4. Day-of-month index: the pay cycle
# Divide each day's ratio by its weekday index first, so a month that happens to start on a Sunday does not
# look like a "day 1 effect". What remains is the day-of-month pattern alone.
normal["weekday_adj"] = normal["ratio"] / weekday_index.values[normal.index.dayofweek]
dom_index = normal.groupby(normal.index.day)["weekday_adj"].mean()
print("last day of month:", round(normal.loc[normal.index.is_month_end, "weekday_adj"].mean(), 3))
print(dom_index.round(3).rename("index"))

plt.figure(figsize=(12, 3.5))
plt.bar(dom_index.index, dom_index.values)
plt.axhline(1, color="black", lw=0.5)
plt.ylim(0.85, 1.2)
plt.xticks(range(1, 32))
plt.title("Day-of-month index (1.00 = normal; weekday and trend removed)")
plt.show()
# Wages are paid on the 15th and the last day of the month. The data does not show two one-day spikes:
# sales start rising on the last day (+4% to +8%), peak on day 1 (+24%) and fade over days 1-5, sit 5-9%
# below normal in the days before the next payday, and the 15th itself is flat (only day 16 is +3%).
# -> 'post_payday' (days 1-5) carries the effect; 'payday' (15th + last day) is kept because it is in the
#    data description, but the 15th adds almost nothing.

#%% 5. Which holidays and events move sales?
# For single days the cleanest benchmark is local: the same weekday one week before and one week after.
#   index = sales today / average of (sales 7 days earlier, sales 7 days later)
daily["vs_neighbours"] = daily["total"] / (0.5 * (daily["total"].shift(7) + daily["total"].shift(-7)))

nat_days = holidays[(holidays["locale"] == "National") & ~holidays["transferred"]].copy()
nat_days["group"] = nat_days["type"] + " | " + nat_days["description"].str.replace(r"[+-]\d+$", "", regex=True)
nat_days = nat_days.merge(daily[["vs_neighbours"]], left_on="date", right_index=True, how="inner")
holiday_table = nat_days.groupby("group")["vs_neighbours"].agg(["count", "mean", "min", "max"]).dropna()
print(holiday_table.round(2).sort_values("mean"))
# Days off (Holiday / Transfer / Bridge) are mostly UP - people shop on a free day - but they differ a lot:
# Labour Day about +50%, Good Friday about 0. Mother's Day (a Sunday) is DOWN about 30% on all 5 occurrences.
# Black Friday / Cyber Monday do nothing; World Cup match days are 2014 only.

#%% 6. The Christmas run-up
xmas = nat_days[nat_days["group"] == "Additional | Navidad"].copy()
xmas["day"] = xmas["date"].dt.strftime("%b %d")
print(xmas.groupby("day")["vs_neighbours"].agg(["count", "mean"]).round(2))
# Dec 21-24 are consistently 20-30% above normal -> own dummy 'pre_christmas'. Dec 26 is below normal.

#%% 7. The earthquake (Saturday 2016-04-16, evening)
# Benchmark: the average of the SAME WEEKDAY in the 4 weeks before the quake. Uses only 2016, so the
# 2015 recording gaps cannot contaminate it.
pre = daily.loc["2016-03-19":"2016-04-15", "total"]
weekday_base = pre.groupby(pre.index.dayofweek).mean()
w = daily.loc["2016-04-01":"2016-05-31", ["total"]].copy()
w["vs_pre_quake"] = w["total"] / weekday_base.reindex(w.index.dayofweek).values
print(w.loc["2016-04-14":"2016-05-08", "vs_pre_quake"].round(2))

fig, ax = plt.subplots(figsize=(12, 3.5))
ax.bar(w.index, w["vs_pre_quake"] - 1, bottom=1)
ax.axhline(1, color="black", lw=0.5)
add_shock_markers(ax)
ax.set_xlim(w.index.min(), w.index.max())
ax.set_title("Sales vs same weekday in the 4 weeks before the quake (1.00 = normal)")
plt.show()
# Relief buying from Apr 17 to Apr 22 (up to about +90% on Apr 18), back to normal by Apr 25.
# The bump around May 1-7 is the month-start pay effect plus Labour Day, and May 8 2016 was Mother's Day.
# -> one dummy for the 6 surge days ('quake_surge'), not the 31-day window in the holidays file.

#%% 8. How many dates identify each dummy?
# A national dummy is identified by the number of DISTINCT DATES it covers, not by the number of rows:
# on one date every store and family gets the same shock.
DUMMY_COLS = ["hol_national", "hol_local", "pre_christmas", "hol_additional", "mothers_day",
              "event_other", "workday", "payday", "post_payday", "quake_surge"]
sample = panel[(panel["use_in_fit"] == 1) & (panel["date"] >= SAMPLE_START)]
print(pd.DataFrame({
    "dates_all_years": {c: panel.loc[panel[c] == 1, "date"].nunique() for c in DUMMY_COLS},
    "dates_in_sample": {c: sample.loc[sample[c] == 1, "date"].nunique() for c in DUMMY_COLS},
}))
# In the sample (from 2015-07) 'workday' has 1 date and 'mothers_day' 2: an estimate would be one or two
# days' noise. 'event_other' only has Black Friday / Cyber Monday, which do nothing (cell 5).

#%% 9. Annual seasonality: which families have a yearly pattern?
# Monthly index per family: average daily sales in a month divided by the average of the 12 months around
# it (a centred 13-month window). Dividing by the surrounding year removes growth, so what is left is the
# month's position in the year. Only clean data (from SAMPLE_START) and only real demand rows (use_in_fit).
# Limit: from 2015-07 to 2017-07 every calendar month appears only once or twice, so these are rough.
usable = panel[(panel["use_in_fit"] == 1) & (panel["date"] >= SAMPLE_START)]
fam_daily = usable.groupby(["family", "date"], observed=True)["sales"].sum().unstack("family")
fam_month = fam_daily.loc[:"2017-07-31"].resample("MS").mean()          # Aug 2017 is only half a month
month_ratio = fam_month / fam_month.rolling(13, center=True, min_periods=12).mean()
month_index = month_ratio.groupby(month_ratio.index.month).mean().T    # families x calendar month
month_index.columns = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
month_index["range"] = month_index.max(axis=1) - month_index.min(axis=1)
month_index = month_index.sort_values("range", ascending=False)
print(month_index.round(2))

plt.figure(figsize=(11, 9))
plt.imshow(month_index.drop(columns="range").values, cmap="RdBu_r", vmin=0.5, vmax=1.5, aspect="auto")
plt.colorbar(label="monthly index (1.00 = average month)")
plt.xticks(range(12), month_index.columns[:12])
plt.yticks(range(len(month_index)), month_index.index, fontsize=8)
plt.title("Annual seasonality by family (sorted: strongest pattern on top)")
plt.tight_layout()
plt.show()
# Top of the table: SCHOOL AND OFFICE SUPPLIES (school seasons, cell 10) and FROZEN FOODS / LIQUOR (December).
# Most food staples stay within about +-10% across the year, apart from December and the April 2016 quake.

#%% 10. School supplies: two school calendars, one per region
# Ecuador has two school years: the coast (Costa) starts around April, the highlands (Sierra) around September.
school = usable[usable["family"] == "SCHOOL AND OFFICE SUPPLIES"]
school_month = school.groupby(["region", school["date"].dt.to_period("M").dt.to_timestamp()], observed=True)["sales"].sum().unstack("region")
school_month = school_month.loc[:"2017-07-31"]
school_index = school_month / school_month.mean()                     # 1.00 = that region's average month
print(school_index.round(2))

fig, ax = plt.subplots(figsize=(12, 4))
for region in ["Costa", "Sierra"]:
    ax.plot(school_index.index, school_index[region], marker="o", label=region)
ax.axhline(1, color="black", lw=0.5)
ax.set_title("SCHOOL AND OFFICE SUPPLIES: monthly sales vs the region's average month")
ax.legend()
plt.show()
# Costa peaks in March-May, Sierra in August-September, and both are near zero in between. So the long zero
# stretches in this family are partly the off-season, not items missing from the shelf. Seasonality here
# has to be handled per region, and a forecast for August that only looks at June-July will miss the peak.

#%% 11. The seasonal step into the forecast window: does it repeat from year to year?
# The question a 28-day forecast actually faces: compared with the 4 weeks before the forecast starts, how
# much higher or lower are the next 4 weeks, just because of the time of year?
#   seasonal step = sales in the 28-day window / sales in the 28 days before it
# Shown for the final test window (Jul 19 - Aug 15) in 2015 and 2016. 2017 is the test itself and is NOT
# looked at here - decisions must not be tuned on the test period.
# If a family's step is about the same in 2015 and 2016, last year's step is a usable seasonal factor.
# The 2015 'before' window (Jun 21 - Jul 18) starts just before SAMPLE_START, so here we use all real-demand
# rows (use_in_fit) without the date cut, and compare AVERAGE daily sales, so a day without data does not count.
fam_daily_all = panel[panel["use_in_fit"] == 1].groupby(["family", "date"], observed=True)["sales"].sum().unstack("family")
steps_by_year = {}
for year in [2015, 2016]:
    after = fam_daily_all.loc[f"{year}-07-19":f"{year}-08-15"].mean()
    before = fam_daily_all.loc[f"{year}-06-21":f"{year}-07-18"].mean()
    steps_by_year[year] = after / before
steps = pd.DataFrame(steps_by_year).dropna()
print(steps.round(2).sort_values(2016, ascending=False))

plt.figure(figsize=(7, 7))
plt.scatter(steps[2015], steps[2016])
for family, row in steps.iterrows():
    if abs(row[2015] - 1) > 0.1 or abs(row[2016] - 1) > 0.1:      # label only families that move
        plt.annotate(family, (row[2015], row[2016]), fontsize=7)
plt.plot([0.5, 7], [0.5, 7], color="grey", ls="--", lw=0.8)       # on this line: same step both years
plt.xscale("log")
plt.yscale("log")
plt.xlabel("step in 2015")
plt.ylabel("step in 2016")
plt.title("Seasonal step Jul 19-Aug 15 vs the 4 weeks before (log axes)")
plt.show()
# Food and staples sit close together just below 1.00 (a small, repeatable summer dip); school supplies are
# far above 1 in both years (repeatable, large). A few non-food families jump around (e.g. HOME APPLIANCES)
# - for them last year's step is noise and would hurt. The forecast step (06) tests whether applying the
# step helps on the development windows before it is used on the test window.
