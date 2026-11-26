# Freshflow case study - Step 1: understand the data and build the analysis panel
#
# Run cell by cell in Spyder: put the cursor in a cell, Shift+Enter runs it and jumps to the next.
# There is no model in this file. The goal is one clean DataFrame `panel` (store x family x day) where
#   - every join (stores, holidays, oil, transactions) is done and checked,
#   - every zero is classified: is it demand, or is it missing data?
#   - every dummy is built from what the data shows, with its identifying variation printed.
#
# Notation used in the comments: y = sales of one store-family on one day, z = log(1 + y).

#%% 0. Setup
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_rows", 100)

DATA_DIR = os.path.expanduser("~/Desktop/Apps/Case_Study_FF/data")
LONG_ZERO_RUN = 28   # zero runs at least this long are treated as "not stocked / not recorded" (justified in cell 7)

#%% 1. Load all six files
train = pd.read_csv(os.path.join(DATA_DIR, "train.csv"), parse_dates=["date"])
test = pd.read_csv(os.path.join(DATA_DIR, "test.csv"), parse_dates=["date"])
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
holidays = pd.read_csv(os.path.join(DATA_DIR, "holidays_events.csv"), parse_dates=["date"])
oil = pd.read_csv(os.path.join(DATA_DIR, "oil.csv"), parse_dates=["date"])
transactions = pd.read_csv(os.path.join(DATA_DIR, "transactions.csv"), parse_dates=["date"])

for name, d in [("train", train), ("test", test), ("stores", stores), ("holidays", holidays),
                ("oil", oil), ("transactions", transactions)]:
    span = f"{d['date'].min().date()} .. {d['date'].max().date()}" if "date" in d else ""
    print(f"{name:13s} rows={len(d):>9,d}  cols={list(d.columns)}  {span}")

#%% 2. train: is it a clean, balanced panel?
# A panel model needs exactly one row per (date, store, family). Check keys, gaps and odd values first.
print("duplicate keys:", train.duplicated(["date", "store_nbr", "family"]).sum())
print("stores:", train["store_nbr"].nunique(), " families:", train["family"].nunique(), " dates:", train["date"].nunique())

rows_per_date = train.groupby("date").size()
print("rows per date (should always be 54 x 33 = 1782):")
print(rows_per_date.value_counts())

all_days = pd.date_range(train["date"].min(), train["date"].max())
missing_days = all_days.difference(pd.DatetimeIndex(train["date"].unique()))
print("calendar days missing from train:", [str(d.date()) for d in missing_days])   # Christmas: stores are closed

print("negative sales:", (train["sales"] < 0).sum())

# Fractional sales mean the family is sold by weight (kg), not units -> a count model (Poisson) is
# not the true data-generating process for those families. One more reason to model log(1 + y).
frac_share = (train["sales"] % 1 != 0).groupby(train["family"]).mean()
print("\nshare of rows with non-integer sales, by family:")
print(frac_share[frac_share > 0].sort_values(ascending=False).round(3))

#%% 3. test and stores: anything that will not join?
# Kaggle's test is 16 days. Freshflow asks for 28 days, so test is only needed for a Kaggle submission;
# our evaluation will be on 28-day windows cut out of train.
print("test:", test["date"].min().date(), "..", test["date"].max().date(), " days:", test["date"].nunique())
train_series = train[["store_nbr", "family"]].drop_duplicates()
test_series = test[["store_nbr", "family"]].drop_duplicates()
print("test series that also exist in train:", len(test_series.merge(train_series)), "of", len(test_series))

print("\nstores missing from stores.csv:", set(train["store_nbr"]) - set(stores["store_nbr"]))
print(stores["type"].value_counts().sort_index().to_dict())
print("stores per city:", stores["city"].value_counts().to_dict())

#%% 4. First look: national total sales and number of selling stores per day
daily_total = train.groupby("date")["sales"].sum()
stores_selling = train[train["sales"] > 0].groupby("date")["store_nbr"].nunique()

fig, ax = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
ax[0].plot(daily_total.index, daily_total.values, lw=0.6)
ax[0].set_title("Total sales per day (all stores, all families)")
ax[1].plot(stores_selling.index, stores_selling.values, lw=0.8, color="tab:orange")
ax[1].set_title("Number of stores with any sales that day")
plt.tight_layout()
plt.show()
# What to look for: growth, the Jan-1 collapses, the 2016 earthquake spike,
# and the store count stepping up as new stores open (openings show up as zeros in the panel).

#%% 5. Build the full grid: every store x family x calendar day
# train skips the Christmas days. Lags (y[t-7], y[t-28]) only mean "one week / four weeks ago" on a
# complete daily grid, so we put those days back with sales = NaN and flag them.
grid = pd.MultiIndex.from_product(
    [stores["store_nbr"].sort_values(), sorted(train["family"].unique()), all_days],
    names=["store_nbr", "family", "date"]).to_frame(index=False)
panel = grid.merge(train.drop(columns="id"), on=["store_nbr", "family", "date"], how="left")
panel = panel.merge(stores, on="store_nbr", how="left")
panel["missing_day"] = panel["sales"].isna().astype(int)
print(panel.shape, " missing store-family-days (Christmas):", panel["missing_day"].sum())
print(panel.head())

#%% 6. Zero classification - the building blocks
# A zero is only a demand observation if the store was open, the family was being recorded and
# the item was on the shelf. Otherwise it is a missing value written as 0, and fitting it as demand
# drags levels down and creates fake structural breaks (in the earlier version, oil and trend
# picked up exactly such a break). So we classify every zero.
panel["series_total"] = panel.groupby(["store_nbr", "family"])["sales"].transform("sum")
panel["store_day_total"] = panel.groupby(["store_nbr", "date"])["sales"].transform("sum")
panel["family_day_total"] = panel.groupby(["family", "date"])["sales"].transform("sum")

store_first = panel[panel["sales"] > 0].groupby("store_nbr")["date"].min().rename("store_first_sale")
series_first = panel[panel["sales"] > 0].groupby(["store_nbr", "family"])["date"].min().rename("series_first_sale")
panel = panel.merge(store_first, on="store_nbr", how="left")
panel = panel.merge(series_first, on=["store_nbr", "family"], how="left")

# Length of each run of consecutive zeros within a series (panel is sorted by store, family, date)
is_zero = panel["sales"].eq(0)
new_series = panel["store_nbr"].ne(panel["store_nbr"].shift()) | panel["family"].ne(panel["family"].shift())
run_id = (new_series | is_zero.ne(is_zero.shift())).cumsum()
panel["run_len"] = panel.groupby(run_id)["sales"].transform("size")

print("stores that open during the sample (everyone else starts 2013-01-02, Jan 1 is closed):")
print(store_first[store_first > "2013-01-02"].sort_values())

#%% 7. Why 28 days for a "long zero run"? Look at the run-length distribution
# Logic: an item that sells on average lambda units a day produces k zeros in a row with
# probability roughly exp(-k * lambda). For anything that sells regularly, a month of zeros is
# not bad luck, it means the item was not stocked or not recorded.
in_scope = is_zero & (panel["date"] >= panel["series_first_sale"]) & (panel["store_day_total"] > 0)
run_lengths = panel.loc[in_scope, "run_len"].groupby(run_id[in_scope]).first()   # one number per run
print("zero runs after launch, on days the store was open:", len(run_lengths))
print(run_lengths.describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]).round(1))

plt.figure(figsize=(9, 4))
plt.hist(run_lengths.clip(upper=120), bins=120, log=True)
plt.axvline(LONG_ZERO_RUN, color="red", ls="--", label=f"cut-off = {LONG_ZERO_RUN} days")
plt.xlabel("length of zero run (days, capped at 120)")
plt.ylabel("number of runs (log scale)")
plt.title("Most zero runs are 1-3 days (intermittent demand); a long tail is something else")
plt.legend()
plt.show()

#%% 8. Zero classification - assign one type to every row (first matching rule wins)
rules = [
    ("missing_day",          panel["sales"].isna()),                                  # Christmas, not in the data
    ("positive",             panel["sales"] > 0),
    ("never_sells",          panel["series_total"] == 0),                             # structural: store never carries it
    ("store_not_open",       panel["date"] < panel["store_first_sale"]),             # store opened later
    ("store_closed",         panel["store_day_total"] == 0),                          # whole store sold nothing that day
    ("family_not_recorded",  panel["family_day_total"] == 0),                         # no store sold this family that day
    ("pre_launch",           panel["date"] < panel["series_first_sale"]),            # store open, item not yet sold there
    ("long_zero_run",        panel["run_len"] >= LONG_ZERO_RUN),                      # >= 28 zeros in a row: not stocked / not recorded
]
panel["zero_type"] = np.select([cond for _, cond in rules], [name for name, _ in rules], default="genuine_zero")

counts = panel["zero_type"].value_counts()
print(pd.DataFrame({"rows": counts, "share_%": (100 * counts / len(panel)).round(2)}))

# Only positive sales and genuine zeros are demand observations. Everything else is excluded when we
# ESTIMATE. When we EVALUATE a forecast, the actual is the actual - nothing gets dropped there.
panel["use_in_fit"] = panel["zero_type"].isin(["positive", "genuine_zero"]).astype(int)
print("\nrows usable for estimation:", panel["use_in_fit"].sum(), "of", len(panel))

#%% 9. How the zero types move over time - this is the evidence for the choice of sample start
share_by_month = pd.crosstab(panel["date"].dt.to_period("M"), panel["zero_type"], normalize="index")
share_by_month = share_by_month.drop(columns="positive")
share_by_month.plot.area(figsize=(12, 5), lw=0, colormap="tab10")
plt.title("Share of all rows that are zeros, by zero type and month")
plt.ylabel("share of rows")
plt.legend(loc="upper right", fontsize=8)
plt.tight_layout()
plt.show()
# Read the blue band: in 2014 and the first half of 2015 whole families switch on and off month by month
# across ALL stores. That is the recording system, not customers. From mid-2015 it is close to zero.
# -> estimation should start around 2015-07; earlier data mixes demand with recording gaps.

# Intermittency by family: genuine zeros as a share of usable rows in the last 12 months
last_year = panel[(panel["date"] >= "2016-08-16") & (panel["use_in_fit"] == 1)]
intermittency = (last_year["zero_type"] == "genuine_zero").groupby(last_year["family"]).mean()
print("\nshare of genuine zeros among usable rows, last 12 months, by family:")
print(intermittency.sort_values(ascending=False).round(3))

#%% 10. Look at single series, every day coloured by its zero type (plotted on the log scale)
# Change SERIES to look at others, e.g. (53, "GROCERY I") for a late-opening store, (1, "BOOKS") for never_sells.
SERIES = (1, "CELEBRATION")   # not-recorded blocks in 2013-15, then normal selling with occasional genuine zeros
s = panel[(panel["store_nbr"] == SERIES[0]) & (panel["family"] == SERIES[1])]
plt.figure(figsize=(12, 4))
for name in ["positive", "genuine_zero", "family_not_recorded", "store_not_open", "pre_launch", "long_zero_run", "store_closed"]:
    part = s[s["zero_type"] == name]
    plt.scatter(part["date"], np.log1p(part["sales"]), s=4, label=f"{name} ({len(part)})")
plt.title(f"Store {SERIES[0]}, {SERIES[1]} - log(1 + sales), coloured by zero type")
plt.legend(fontsize=8, markerscale=3)
plt.show()

#%% 11. Target transform
# z = log(1 + y), for three reasons:
#   1. effects in retail are multiplicative (a holiday lifts sales by x%, not by x units) -> additive in logs;
#   2. variance grows with the level; logs make it roughly constant across big and small series;
#   3. the forecast exp(E[z]) - 1 is a median-type forecast. That is the optimum for absolute-error
#      metrics like WAPE, and it is exactly what RMSLE rewards. So both metrics point to logs.
panel["z"] = np.log1p(panel["sales"])

pos = panel.loc[panel["sales"] > 0, ["sales", "z"]].sample(200_000, random_state=0)
fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
ax[0].hist(pos["sales"].clip(upper=pos["sales"].quantile(0.99)), bins=100)
ax[0].set_title("sales (positive, capped at p99)")
ax[1].hist(pos["z"], bins=100)
ax[1].set_title("log(1 + sales)")
plt.show()

#%% 12. Calendar variables
panel["dow"] = panel["date"].dt.dayofweek            # 0 = Monday ... 6 = Sunday (enters a model as 6 dummies)
panel["dom"] = panel["date"].dt.day
panel["month"] = panel["date"].dt.month
panel["year"] = panel["date"].dt.year
panel["t"] = (panel["date"] - all_days[0]).dt.days / 365.25   # linear trend, in years

# All calendar checks below are done on the national daily total (log), so effects show up clearly
# before we decide which dummies to build.
daily = panel.groupby("date")["sales"].sum(min_count=1).to_frame("total")
daily["ltot"] = np.log(daily["total"].where(daily["total"] > 0))

#%% 13. Earthquake (Saturday 2016-04-16, ~19:00, Manabi)
# The holidays file flags the quake day + 30 days as events. Is the effect really 31 days long?
# Benchmark: for each day, compare log sales with the average of the SAME WEEKDAY in the 4 weeks
# before the quake. Uses only 2016 data, so the 2015 recording gaps cannot contaminate it.
quake_days = holidays.loc[holidays["description"].str.contains("Terremoto"), "date"]
print("earthquake window in holidays file:", quake_days.min().date(), "..", quake_days.max().date())

pre = daily.loc["2016-03-19":"2016-04-15", "ltot"]
weekday_base = pre.groupby(pre.index.dayofweek).mean()
w = daily.loc["2016-04-01":"2016-05-31", ["ltot"]].copy()
w["vs_pre_quake"] = w["ltot"] - weekday_base.reindex(w.index.dayofweek).values
print(w.loc["2016-04-14":"2016-05-08", "vs_pre_quake"].round(3))

plt.figure(figsize=(12, 3.5))
plt.bar(w.index, w["vs_pre_quake"])
plt.axvspan(quake_days.min(), quake_days.max(), color="red", alpha=0.12, label="window in holidays file")
plt.axhline(0, color="black", lw=0.5)
plt.title("log sales vs same weekday in the 4 pre-quake weeks")
plt.legend()
plt.show()
# What the data shows: a relief-buying surge of +0.2 to +0.65 log points from Apr 17 to Apr 22
# (the quake hit on Saturday evening, so Apr 16 itself is normal), then back to normal.
# The bump around May 1-7 is the month-start pattern (cell 14) plus Labour Day, not the quake.
# -> one dummy for the 6 surge days; a 31-day dummy would average +0.5 with 25 normal days.
panel["quake_surge"] = panel["date"].between("2016-04-17", "2016-04-22").astype(int)

#%% 14. Payday: public-sector wages are paid on the 15th and the last day of the month
# Measure for "normal" days: log total minus its centred 28-day moving average (removes trend;
# 28 days hold exactly 4 of each weekday), then minus the weekday mean. Sample from 2015-07 (clean
# recording, cell 9), excluding national holidays and the quake surge so they do not pollute it.
national_days = holidays.loc[(holidays["locale"] == "National") & ~holidays["transferred"], "date"]
cal = daily[["ltot"]].copy()
cal["r"] = cal["ltot"] - cal["ltot"].rolling(28, center=True, min_periods=20).mean()
cal = cal.loc["2015-07-01":]
cal = cal[~cal.index.isin(national_days) & ~((cal.index >= "2016-04-17") & (cal.index <= "2016-04-22"))]
cal["r"] = cal["r"] - cal["r"].groupby(cal.index.dayofweek).transform("mean")

dom_profile = cal.groupby(cal.index.day)["r"].mean()
print("last day of month:", round(cal.loc[cal.index.is_month_end, "r"].mean(), 3))
print(dom_profile.round(3).rename("log points vs normal"))

plt.figure(figsize=(12, 3.5))
plt.bar(dom_profile.index, dom_profile.values)
plt.axhline(0, color="black", lw=0.5)
plt.xticks(range(1, 32))
plt.title("Day-of-month profile (log points vs a normal day, weekday and trend removed)")
plt.show()
# What the data shows: not two one-day spikes. Spending jumps on day 2 (+0.17) and decays over
# days 2-5 after the month-end pay, sinks below normal in the days before the next payday, and the
# 15th itself is flat (only day 16 +0.03). The last day of the month is mildly up (+0.04).
# -> 'payday' (15th + last day) as stated in the data description, plus 'post_payday' for days 2-5,
#    which is where the effect actually sits. Day-of-month dummies would nest both - a model-stage test.
panel["payday"] = (panel["dom"].eq(15) | panel["date"].dt.is_month_end).astype(int)
panel["post_payday"] = panel["dom"].between(2, 5).astype(int)

#%% 15. Holidays: the important join - match each holiday to the stores it applies to
# locale = National -> every store; Regional -> stores whose state = locale_name; Local -> stores whose city = locale_name.
# Joining on date alone would give a Quito city holiday to the stores in Guayaquil.
print(holidays.groupby(["type", "locale"]).size().unstack(fill_value=0))
print("\nlocal names with no store city:", set(holidays.loc[holidays["locale"] == "Local", "locale_name"]) - set(stores["city"]))
print("regional names with no store state:", set(holidays.loc[holidays["locale"] == "Regional", "locale_name"]) - set(stores["state"]))

# transferred = True: the official date was NOT a day off (the 'Transfer' row is the day actually taken)
print("\ntransferred holidays (dropped) and where they moved to:")
print(holidays[holidays["transferred"] | (holidays["type"] == "Transfer")].sort_values("date")[["date", "type", "locale_name", "description"]].head(12))
hol = holidays[~holidays["transferred"]].copy()

nat = hol[hol["locale"] == "National"].merge(stores[["store_nbr"]], how="cross")
reg = hol[hol["locale"] == "Regional"].merge(stores[["store_nbr", "state"]], left_on="locale_name", right_on="state")
loc = hol[hol["locale"] == "Local"].merge(stores[["store_nbr", "city"]], left_on="locale_name", right_on="city")
hol_store = pd.concat([nat, reg, loc], ignore_index=True)[["date", "store_nbr", "type", "locale", "description"]]
print("\nholiday rows -> holiday x store rows:", len(hol), "->", len(hol_store))

#%% 16. Which national days actually move sales? Let the data decide how to group the dummies
# For single days the cleanest benchmark is local: dev = log total today minus the average of the same
# weekday one week before and one week after. Then strip the "+1 / -2" suffixes so e.g. all Christmas
# run-up days form one group, and average dev per group.
daily["dev"] = daily["ltot"] - 0.5 * (daily["ltot"].shift(7) + daily["ltot"].shift(-7))
nat_days = hol[hol["locale"] == "National"].copy()
nat_days["group"] = nat_days["type"] + " | " + nat_days["description"].str.replace(r"[+-]\d+$", "", regex=True)
nat_days["offset"] = nat_days["description"].str.extract(r"([+-]\d+)$")[0].fillna("0")
nat_days = nat_days.merge(daily[["dev"]], left_on="date", right_index=True, how="left")
nat_days = nat_days[nat_days["date"].between(all_days[0], all_days[-1])]
print(nat_days.groupby("group")["dev"].agg(["count", "mean", "min", "max"]).round(3).sort_values("mean"))

xmas = nat_days[nat_days["group"] == "Additional | Navidad"]
print("\nChristmas days by offset (Navidad-4 = Dec 21 ... Navidad+1 = Dec 26):")
print(xmas.groupby("offset")["dev"].mean().round(3))
# What the data shows:
#   - days off (Holiday / Transfer / Bridge) are mostly UP (people shop on a free day), but heterogeneous:
#     Labour Day +0.43, Good Friday ~0. With ~4 dates per holiday, one pooled dummy is the bias/variance call.
#   - Dec 21-24 is a clean, consistent +0.18 to +0.28 -> its own dummy. Dec 26 is down (-0.09).
#   - Mother's Day (a Sunday) is DOWN -0.34 on all 5 occurrences -> its own dummy, it would cancel others out.
#   - other events (World Cup 2014, Black Friday, Cyber Monday) are small and mixed.

#%% 17. Holiday and event dummies (store x date), grouped by the evidence in cell 16
# These are 0/1 indicators that can overlap on the same day, so each gets its own column rather than
# one categorical. None of them is 1 on every row, so there is no dummy trap with an intercept.
pre_xmas = hol_store["description"].isin(["Navidad-4", "Navidad-3", "Navidad-2", "Navidad-1"])
mothers = (hol_store["type"] == "Event") & (hol_store["description"] == "Dia de la Madre")
hol_store["hol_national"] = ((hol_store["locale"] == "National") & hol_store["type"].isin(["Holiday", "Transfer", "Bridge"])).astype(int)
hol_store["hol_local"] = ((hol_store["locale"] != "National") & hol_store["type"].isin(["Holiday", "Transfer"])).astype(int)
hol_store["pre_christmas"] = pre_xmas.astype(int)                                                  # Dec 21-24 shopping
hol_store["hol_additional"] = ((hol_store["type"] == "Additional") & ~pre_xmas).astype(int)        # other days around holidays
hol_store["mothers_day"] = mothers.astype(int)
hol_store["event_other"] = ((hol_store["type"] == "Event") & ~mothers
                            & ~hol_store["description"].str.contains("Terremoto")).astype(int)    # quake has its own dummy
hol_store["workday"] = (hol_store["type"] == "Work Day").astype(int)                               # make-up working day

HOL_COLS = ["hol_national", "hol_local", "pre_christmas", "hol_additional", "mothers_day", "event_other", "workday"]
hol_store = hol_store.groupby(["date", "store_nbr"])[HOL_COLS].max().reset_index()   # two holidays on one day -> still 1
panel = panel.merge(hol_store, on=["date", "store_nbr"], how="left")
panel[HOL_COLS] = panel[HOL_COLS].fillna(0).astype(int)

# Identifying variation: a national dummy is identified by the number of DISTINCT DATES, not by the
# number of rows. 'workday' has 1782 rows per date but only a handful of dates -> its coefficient
# rests on a handful of shocks.
DUMMY_COLS = HOL_COLS + ["payday", "post_payday", "quake_surge"]
fit_rows = panel[(panel["use_in_fit"] == 1) & (panel["date"] >= "2015-07-01")]
dummy_check = pd.DataFrame({
    "dates_all": {c: panel.loc[panel[c] == 1, "date"].nunique() for c in DUMMY_COLS},
    "dates_from_2015_07": {c: fit_rows.loc[fit_rows[c] == 1, "date"].nunique() for c in DUMMY_COLS},
    "rows_from_2015_07": {c: int(fit_rows[c].sum()) for c in DUMMY_COLS},
})
print(dummy_check)
# Read the middle column: from mid-2015 on, workday has ONE date and mothers_day TWO. Their coefficients would
# be one or two days' residuals, not effects. Pool or drop them at the model stage, decided on this table.

#%% 18. Oil: daily WTI price, weekdays only, with gaps
oil_days = pd.DataFrame({"date": all_days}).merge(oil, on="date", how="left")
print("oil missing before filling:", oil_days["dcoilwtico"].isna().sum(), "of", len(oil_days))
oil_days["oil"] = oil_days["dcoilwtico"].ffill().bfill()     # carry the last price over weekends; bfill only for 2013-01-01
panel = panel.merge(oil_days[["date", "oil"]], on="date", how="left")

monthly = daily["total"].resample("MS").mean().to_frame("sales").join(oil_days.set_index("date")["oil"].resample("MS").mean())
fig, ax1 = plt.subplots(figsize=(12, 3.5))
ax1.plot(monthly.index, np.log(monthly["sales"]), label="log average daily sales")
ax2 = ax1.twinx()
ax2.plot(monthly.index, monthly["oil"], color="tab:red", label="oil price")
ax1.set_title("Sales vs oil price, monthly")
fig.legend(loc="upper center")
plt.show()
# Two warnings:
#   1. The sales dips in 2014 and early 2015 are the recording gaps from cell 9, not demand.
#      Oil crashed in exactly that period, so a regression on the full sample would 'explain' recording
#      gaps with oil.
#   2. Both series trend (plausibly I(1)) and 2013-2017 contains essentially ONE oil episode, so a level
#      regression fits one episode, not an effect. Over a 28-day horizon oil barely moves anyway.
# Kept in the panel so it can be tested, not assumed useful.

#%% 19. Transactions: store x day footfall
# Coverage check: transactions should exist exactly when the store sold something.
store_days = panel.groupby(["store_nbr", "date"])["sales"].sum(min_count=1).rename("store_sales").reset_index()
store_days = store_days.merge(transactions, on=["store_nbr", "date"], how="left")
print("store-days with sales > 0 but no transactions record:", ((store_days["store_sales"] > 0) & store_days["transactions"].isna()).sum())
print("store-days with transactions but zero sales:", ((store_days["store_sales"] == 0) & store_days["transactions"].notna()).sum())

# sales = transactions x basket size. Useful to ask "did the holiday bring more customers or bigger baskets?"
# NOT a regressor: it is unknown on forecast days and determined jointly with sales (simultaneity).
panel = panel.merge(transactions, on=["store_nbr", "date"], how="left")

#%% 20. Promotions: onpromotion = number of items in the family on promotion that day
promo_by_month = panel.groupby(panel["date"].dt.to_period("M"))["onpromotion"].apply(lambda x: (x > 0).mean())
plt.figure(figsize=(12, 3))
promo_by_month.plot()
plt.title("Share of store-family-days with any item on promotion")
plt.show()
first_promo = panel.loc[panel["onpromotion"] > 0, "date"].min()
print("first day with any promotion recorded:", first_promo.date())
# Before that date promotions were not recorded - the zeros are missing values, not 'no promotion'.
# Any promo coefficient must be estimated on data after this date.

panel["lpromo"] = np.log1p(panel["onpromotion"])
print("\nshare of days with any promotion, by family (last 12 months):")
print((last_year["onpromotion"] > 0).groupby(last_year["family"]).mean().sort_values(ascending=False).round(2))
# Forecast-time caveat for Freshflow: a promo regressor is only legitimate if the 28-day promo plan is known
# at the forecast origin. The model step will report results with and without it.

#%% 21. The final analysis panel
panel = panel.drop(columns=["series_total", "store_day_total", "family_day_total", "run_len"])
panel = panel.sort_values(["store_nbr", "family", "date"]).reset_index(drop=True)
print(panel.shape, f"{panel.memory_usage(deep=True).sum() / 1e9:.2f} GB")
print(panel.dtypes)
print(panel[panel["use_in_fit"] == 1][["sales", "z", "lpromo", "oil"] + DUMMY_COLS].describe().T.round(3))
print(panel[(panel["store_nbr"] == 44) & (panel["family"] == "GROCERY I")].tail(10))
