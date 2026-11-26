# %% Cell 0 — Load the merged panel (from 02_build_panel.py)
# One row = one store x product family x day. Columns used here:
#   sales        recorded sales quantity of that family in that store that day (units; decimals for
#                goods sold by weight). NOT money.
#   onpromotion  number of items of that family on promotion
#   transactions receipts in the whole store that day (repeated on all 33 family rows of a store-day)
#   dcoilwtico   oil price (USD/barrel), carried over weekends
# "Total sales" below = sum over stores and/or families. It adds kg of meat to units of groceries, so
# it shows timing and shape well but is not a revenue or physical volume.
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

p = pd.read_parquet("outputs/panel.parquet")
p = p[p["split"] == "train"]
FIG = "figures/eda/"   # tracked in git
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
daily = p.groupby("date")["sales"].sum()                         # total sales per day, all stores and families
daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max()))   # 25 Dec -> NaN (no rows)
normal = daily[~((daily.index.month == 1) & (daily.index.day == 1))]         # 1 Jan: stores barely sell
last2 = normal.loc["2015-08-16":]                                 # last two years, for calendar patterns
print("rows:", len(p), "| days:", p["date"].nunique(), "| stores:", p["store_nbr"].nunique(),
      "| families:", p["family"].nunique())

# %% Cell 1 — Total sales over time
fig, ax = plt.subplots(figsize=(11, 3.5))
ax.plot(daily, lw=0.4, color="grey", label="daily total")
ax.plot(daily.rolling(28, min_periods=20).mean(), color="black", lw=1.2, label="28-day mean")
ax.set_ylabel("recorded sales (all families)")
ax.set_title("1. Total sales per day, all 54 stores and 33 families")
ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(FIG + "01_total_sales.png", dpi=130)
yearly = normal.groupby(normal.index.year).mean()
print("Mean daily total by year:", yearly.round(0).to_dict())
print("Growth 2013 -> 2016 (full years):", f"{100*(yearly[2016]/yearly[2013]-1):.0f}%")
print("1 January totals:", daily[(daily.index.month == 1) & (daily.index.day == 1)].round(0).tolist())
# Meaning: the chain's recorded sales roughly grow over time, with peaks every December and a drop to
# almost nothing on 1 January; 25 December is absent (no rows). The doubling 2013->2016 is NOT all demand:
# 8 stores join (Cell 6) and several families are not recorded before 2014-2015 (Cell 5).

# %% Cell 2 — Which product families matter?
recent = p[p["date"] >= "2016-08-16"]                             # last 12 months
fam = recent.groupby("family")["sales"].sum().sort_values(ascending=False)
share = 100 * fam / fam.sum()
fig, ax = plt.subplots(figsize=(10, 6))
share.sort_values().plot.barh(ax=ax, color="#2C5F2D")
ax.set_xlabel("% of total recorded sales, last 12 months")
ax.set_title("2. Share of sales by product family")
fig.tight_layout(); fig.savefig(FIG + "02_family_share.png", dpi=130)
print("Top 5 families (% of sales):", share.head(5).round(1).to_dict())
print("Top 3 together:", round(share.head(3).sum(), 1), "% | top 10:", round(share.head(10).sum(), 1), "%")
print("Families below 0.1% each:", (share < 0.1).sum())
# Meaning: demand is concentrated — a few staple families carry most of the volume. Errors on those
# families dominate any volume-weighted accuracy measure (WAPE). Shares mix units (kg vs pieces).

# %% Cell 3 — Which stores matter? (by store type)
st = recent.groupby(["store_nbr", "type"])["sales"].sum().reset_index()
st["per_day"] = st["sales"] / recent["date"].nunique()
st = st.sort_values("per_day", ascending=False)
colors = {"A": "#2C5F2D", "B": "#97BC62", "C": "#50808E", "D": "#D9A441", "E": "#B85042"}
fig, ax = plt.subplots(figsize=(12, 4))
ax.bar(st["store_nbr"].astype(str), st["per_day"], color=st["type"].map(colors))
for t, c in colors.items():
    ax.bar(0, 0, color=c, label=f"type {t}")
ax.legend(fontsize=8)
ax.set_xlabel("store number (sorted by size)"); ax.set_ylabel("mean daily sales")
ax.set_title("3. Mean daily sales per store, last 12 months")
fig.tight_layout(); fig.savefig(FIG + "03_store_size.png", dpi=130)
by_type = st.groupby("type")["per_day"].agg(["count", "mean"]).round(0)
print("Stores per type and mean daily sales:\n", by_type)
print("Largest / smallest store ratio:", round(st["per_day"].max() / st["per_day"].min(), 1))
# Meaning: stores differ hugely in size; type A stores are the largest on average. A pooled model
# must work in relative (log) terms or be dominated by the big stores.

# %% Cell 4 — Distribution of one day's sales in one store-family (positive values)
pos = p.loc[p["sales"] > 0, "sales"]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
ax[0].hist(pos.clip(upper=pos.quantile(0.99)), bins=80, color="grey")
ax[0].set_title("4a. Positive daily sales (clipped at 99th pct)")
ax[1].hist(np.log(pos), bins=80, color="#2C5F2D")
ax[1].set_title("4b. log of positive daily sales")
fig.tight_layout(); fig.savefig(FIG + "04_distribution.png", dpi=130)
print("Positive sales: median", round(pos.median(), 1), "| mean", round(pos.mean(), 1),
      "| 99th pct", round(pos.quantile(0.99), 1), "| skewness", round(pos.skew(), 1),
      "| skewness of log", round(np.log(pos).skew(), 2))
print("Share of rows that are zero:", round(100 * (p["sales"] == 0).mean(), 1), "%")
# Meaning: the mean is far above the median — a few very large store-families pull it up. On the log
# scale the distribution is roughly symmetric: effects are multiplicative, so models work in logs.

# %% Cell 5 — Where and when are the zeros? (share of zero rows, family x year)
zero = (p.assign(zero=p["sales"] == 0, year=p["date"].dt.year)
          .groupby(["family", "year"])["zero"].mean().unstack() * 100)
zero = zero.loc[zero.mean(axis=1).sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(8, 8))
im = ax.imshow(zero.values, aspect="auto", cmap="Greens", vmin=0, vmax=100)
ax.set_yticks(range(len(zero)), zero.index, fontsize=7); ax.set_xticks(range(zero.shape[1]), zero.columns)
fig.colorbar(im, ax=ax, label="% of rows with zero sales")
ax.set_title("5. Zero sales by family and year")
fig.tight_layout(); fig.savefig(FIG + "05_zero_heatmap.png", dpi=130)
print("Zero share by year, all rows:", (p.groupby(p["date"].dt.year)["sales"].apply(lambda s: (s == 0).mean()) * 100).round(1).to_dict())
print("Families with >95% zeros in 2013 but <20% in 2016:",
      zero.index[(zero[2013] > 95) & (zero[2016] < 20)].tolist())
# Meaning: zeros cluster in a few non-food families and in 2013-2015. A family that is zero in every
# store for a whole year was most likely not recorded yet — those zeros are not "no demand".

# %% Cell 6 — How many stores record sales each day?
n_stores = p.groupby(["date", "store_nbr"])["sales"].sum().gt(0).groupby("date").sum()
fig, ax = plt.subplots(figsize=(11, 3))
ax.plot(n_stores, lw=0.8, color="#2C5F2D")
ax.set_ylim(0, 56); ax.set_ylabel("stores with sales > 0")
ax.set_title("6. Stores recording any sales, per day (of 54)")
fig.tight_layout(); fig.savefig(FIG + "06_stores_selling.png", dpi=130)
first = p[p["sales"] > 0].groupby("store_nbr")["date"].min()
print("Stores whose first sale is after Jan 2013:", first[first > "2013-01-31"].dt.date.to_dict())
print("Stores selling on 1 January each year:", n_stores[(n_stores.index.month == 1) & (n_stores.index.day == 1)].tolist())
# Meaning: the number of stores grows from 46 to 54 — chain totals partly grow because stores join.
# Dips mark stores with long runs of zero days (renovation or data gaps; the data cannot tell).

# %% Cell 7 — Weekly pattern
r7 = last2 / last2.rolling(28, center=True, min_periods=20).mean()   # day / its 4-week neighbourhood
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.boxplot([r7[r7.index.dayofweek == k].dropna() for k in range(7)], showfliers=False)
ax.set_xticks(range(1, 8), DAYS)
ax.axhline(1, color="grey", lw=0.5)
ax.set_ylabel("sales / centred 28-day mean")
ax.set_title("7. Day-of-week pattern (last 2 years)")
fig.tight_layout(); fig.savefig(FIG + "07_weekday.png", dpi=130)
print("Median ratio to 28-day mean by weekday:", {DAYS[k]: round(float(r7[r7.index.dayofweek == k].median()), 2) for k in range(7)})
# Meaning: a value of 1.30 for Sunday = Sundays sell about 30% more than an average day around them.
# The 28-day window holds exactly four of each weekday, so it does not favour any day and follows the trend.

# %% Cell 8 — Day of the month (salary timing)
# Public-sector wages are paid on the 15th and the last day of the month.
wd_adj = r7 / r7.groupby(r7.index.dayofweek).transform("mean")      # remove the weekday pattern first
dom = wd_adj.groupby(wd_adj.index.day).mean()
fig, ax = plt.subplots(figsize=(9, 3.5))
ax.bar(dom.index, dom.values, color=["#B85042" if d in (15, 31) else "#2C5F2D" for d in dom.index])
ax.axhline(1, color="grey", lw=0.5); ax.set_ylim(0.8, 1.3)
ax.set_xlabel("day of month"); ax.set_ylabel("relative sales")
ax.set_title("8. Day-of-month pattern, weekday-adjusted (red: 15th, 31st)")
fig.tight_layout(); fig.savefig(FIG + "08_day_of_month.png", dpi=130)
print("Relative sales days 1-5:", dom.loc[1:5].round(2).tolist(), "| 15th:", round(dom[15], 2),
      "| 16th:", round(dom[16], 2), "| days 20-28 mean:", round(dom.loc[20:28].mean(), 2))
# Meaning: sales are highest right after the month starts and lowest just before it ends; the salary
# day itself is not special. Spending follows money arriving, with a lag of a few days.

# %% Cell 9 — Month of the year
mon = normal.loc["2014":"2016"]
mrel = mon.groupby(mon.index.month).mean() / mon.groupby(mon.index.year).transform("mean").groupby(mon.index.month).mean()
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.bar(range(1, 13), mrel.values, color=["#B85042" if m == 12 else "#2C5F2D" for m in range(1, 13)])
ax.axhline(1, color="grey", lw=0.5); ax.set_xticks(range(1, 13))
ax.set_xlabel("month"); ax.set_ylabel("mean day / year's mean day")
ax.set_title("9. Month-of-year pattern (2014-2016)")
fig.tight_layout(); fig.savefig(FIG + "09_month.png", dpi=130)
print("Relative mean daily sales by month:", mrel.round(2).to_dict())
# Meaning: December days sell clearly more than an average day of the year; the rest of the year is fairly flat.

# %% Cell 10 — Holidays and the 2016 earthquake
hol = p.groupby("date")["hol_national_off"].max().reindex(normal.index, fill_value=False)
same_wd = normal.groupby(normal.index.dayofweek).transform(lambda s: s.rolling(5, center=True, min_periods=3).median())
ratio = (normal / same_wd)[hol]
print("National days off:", int(hol.sum()), "| median sales vs nearby same weekdays:", round(ratio.median(), 2),
      "| range", round(ratio.min(), 2), "-", round(ratio.max(), 2))
fig, ax = plt.subplots(figsize=(10, 3.2))
z = daily.loc["2016-03-15":"2016-05-15"]
ax.plot(z, marker="o", ms=3, color="#2C5F2D")
ax.axvline(pd.Timestamp("2016-04-16"), color="#B85042", ls="--", lw=1)
ax.set_title("10. Total sales around the earthquake of 16 April 2016 (dashed)")
fig.tight_layout(); fig.savefig(FIG + "10_earthquake.png", dpi=130)
base = daily.loc["2016-03-19":"2016-04-15"]
for d in pd.date_range("2016-04-16", "2016-04-24"):
    print(d.date(), d.day_name()[:3], "sales vs mean of same weekday in 4 prior weeks:",
          round(daily[d] / base[base.index.dayofweek == d.dayofweek].mean(), 2))
# Meaning: a day off moves sales by a holiday-specific amount (some up, some down); after the earthquake
# total sales almost doubled for about a week (relief buying) and then returned to normal.

# %% Cell 11 — Promotions
promo_day = p.groupby("date")["onpromotion"].sum()
share_promo = p.groupby(p["date"].dt.year)["onpromotion"].apply(lambda s: (s > 0).mean() * 100)
fig, ax = plt.subplots(figsize=(10, 3.2))
ax.plot(promo_day, lw=0.5, color="#D9A441")
ax.set_ylabel("items on promotion (all stores)")
ax.set_title("11. Items on promotion per day")
fig.tight_layout(); fig.savefig(FIG + "11_promotions.png", dpi=130)
print("Share of rows with any promotion, by year (%):", share_promo.round(1).to_dict())
r = recent[recent["family"].isin(fam.head(5).index)]
print("Last 12 months, mean sales on rows with vs without promotion (top 5 families):")
print(r.groupby(["family", r["onpromotion"] > 0])["sales"].mean().unstack().round(0).rename(columns={False: "no promo", True: "promo"}))
# Meaning: promotions are recorded only from 2014 and grow over time. Rows with promotions sell more,
# but stores promote where and when they expect demand, so this is association, not the promotion effect.

# %% Cell 12 — Oil price (context)
oil = p.groupby("date")["dcoilwtico"].first()
fig, ax = plt.subplots(figsize=(10, 3.2))
ax.plot(oil, color="black", lw=0.8); ax.set_ylabel("WTI oil, USD/barrel")
ax2 = ax.twinx(); ax2.plot(daily.rolling(28, min_periods=20).mean(), color="#2C5F2D", lw=1)
ax2.set_ylabel("total sales, 28-day mean", color="#2C5F2D")
ax.set_title("12. Oil price (black) and total sales (green)")
fig.tight_layout(); fig.savefig(FIG + "12_oil.png", dpi=130)
m = pd.DataFrame({"oil": oil, "sales": normal}).resample("ME").mean().dropna()
print("Oil: 2013 mean", round(oil.loc["2013"].mean(), 1), "| 2016 mean", round(oil.loc["2016"].mean(), 1),
      "| monthly corr(oil, sales):", round(m["oil"].corr(m["sales"]), 2),
      "| corr of monthly changes:", round(m["oil"].diff().corr(m["sales"].diff()), 2))
# Meaning: oil halved in late 2014 while sales kept growing. Levels correlate negatively only because one
# trends down and the other up; month-to-month changes are barely related. Oil is context, not a driver
# we can use (future prices are unknown at forecast time).

# %% Cell 13 — Transactions vs sales per store-day
sd = p.groupby(["date", "store_nbr"]).agg(sales=("sales", "sum"), tx=("transactions", "first")).dropna()
sd = sd[sd["sales"] > 0]
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.scatter(sd["tx"], sd["sales"], s=1, alpha=0.1, color="#2C5F2D")
ax.set_xlabel("transactions (store-day)"); ax.set_ylabel("total sales (store-day)")
ax.set_title("13. Transactions vs sales, one dot per store-day")
fig.tight_layout(); fig.savefig(FIG + "13_transactions.png", dpi=130)
print("Store-days:", len(sd), "| corr(transactions, sales):", round(sd["tx"].corr(sd["sales"]), 2),
      "| median sales per transaction:", round((sd["sales"] / sd["tx"]).median(), 1))
# Meaning: busier store-days sell more, as expected. Transactions are counted once per store-day (not per
# family). They are only known for the past, so they explain sales but cannot be used to forecast them.

# %% Cell 14 — The series we model: Store 3, GROCERY I
s3 = p[(p["store_nbr"] == 3) & (p["family"] == "GROCERY I")].set_index("date")["sales"]
s3 = s3.reindex(pd.date_range(s3.index.min(), s3.index.max())).replace(0, np.nan)
fig, ax = plt.subplots(2, 2, figsize=(11, 6))
ax[0, 0].plot(s3, lw=0.4, color="grey"); ax[0, 0].plot(s3.rolling(28, min_periods=20).mean(), color="black")
ax[0, 0].set_title("14a. Store 3 GROCERY I, daily sales")
ax[0, 1].plot(np.log(s3), lw=0.4, color="#2C5F2D"); ax[0, 1].set_title("14b. log daily sales")
ax[1, 0].bar(DAYS, s3.groupby(s3.index.dayofweek).mean().values, color="#2C5F2D")
ax[1, 0].set_title("14c. mean by weekday")
ax[1, 1].bar(range(1, 13), s3.groupby(s3.index.month).mean().values, color="#2C5F2D")
ax[1, 1].set_xticks(range(1, 13)); ax[1, 1].set_title("14d. mean by month")
fig.tight_layout(); fig.savefig(FIG + "14_store3_grocery.png", dpi=130)
print("Days:", len(s3), "| missing or zero (25 Dec, 1 Jan):", s3.isna().sum(),
      "| mean by year:", s3.groupby(s3.index.year).mean().round(0).to_dict())
print("Weekday means:", dict(zip(DAYS, s3.groupby(s3.index.dayofweek).mean().round(0).tolist())))
rm, rs = s3.rolling(28, min_periods=20).mean(), s3.rolling(28, min_periods=20).std()
lm, ls = np.log(s3).rolling(28, min_periods=20).mean(), np.log(s3).rolling(28, min_periods=20).std()
print("corr(rolling mean, rolling SD): levels", round(rm.corr(rs), 2), "| logs", round(lm.corr(ls), 2))
# Meaning: a clean series — no zeros apart from 1 January, no outliers. Clear upward trend that slows,
# strong weekend peak, December high. Variability grows with the level in levels but not in logs.
