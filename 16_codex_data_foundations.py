# CODEX — data foundations figures
# Run from the repository root with: python 16_codex_data_foundations.py
# Each numbered cell answers one data question and saves one figure in figures/data_foundations/.
# The charts are descriptive; a zero or association does not identify its cause.

# %% Cell 1 — Figure for audit Cell 1: rows on each December date
# Why: make the difference between an observed date and an absent date visible.
import pandas as pd
import matplotlib.pyplot as plt

train = pd.read_csv("data/train.csv.gz", parse_dates=["date"])
days = pd.date_range("2013-12-20", "2013-12-29", freq="D")
rows = train["date"].value_counts().reindex(days, fill_value=0)
assert rows.loc["2013-12-25"] == 0
assert rows.drop(pd.Timestamp("2013-12-25")).eq(1782).all()

fig, ax = plt.subplots(figsize=(9, 3.2))
ax.bar(days.strftime("%d %b"), rows, color="#477b83")
ax.set_ylim(0, 1950)
ax.set_ylabel("Rows in train.csv")
ax.set_title("Observed days have 1,782 rows; 25 Dec has none")
ax.annotate("No rows", xy=(5, 0), xytext=(5, 500), ha="center",
            arrowprops={"arrowstyle": "->", "color": "#333333"})
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_audit_cell1_dates.png", dpi=160)

# %% Cell 2 — Figure for audit Cell 3: what changes when the denominator changes?
# Why: store-wide zero days make a family look intermittent even when the store did not sell.
store_total = train.groupby(["date", "store_nbr"])["sales"].transform("sum")
first_positive = train.loc[store_total > 0].groupby("store_nbr")["date"].min()
after_first = train[train["date"] >= train["store_nbr"].map(first_positive)]
store_trading = train[store_total > 0]
no_zeros_after_first = after_first.groupby(["store_nbr", "family"])["sales"].min().gt(0).sum()
no_zeros_trading = store_trading.groupby(["store_nbr", "family"])["sales"].min().gt(0).sum()
assert (no_zeros_after_first, no_zeros_trading) == (25, 678)

fig, ax = plt.subplots(figsize=(7, 3.5))
bars = ax.bar(["After store's first positive sale", "Only when the store sold something"],
              [no_zeros_after_first, no_zeros_trading], color=["#718894", "#477b83"])
ax.bar_label(bars, padding=4)
ax.set_ylim(0, 750)
ax.set_ylabel("Store–family series with no recorded zeros")
ax.set_title("The denominator changes how many series appear to sell every day")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_audit_cell3_denominator.png", dpi=160)
print("No-zero series:", no_zeros_after_first, "after first sale;", no_zeros_trading, "on store-selling days")

# %% Cell 3 — Figure for the exploratory event example
# Why: show an unusual historical week without attributing the change to the event alone.
transactions = pd.read_csv("data/transactions.csv", parse_dates=["date"])
around_event = transactions[transactions["date"].between("2016-04-09", "2016-04-24")]
daily = around_event.groupby("date").agg(receipts=("transactions", "sum"),
                                            reporting_stores=("store_nbr", "nunique"))
assert daily["reporting_stores"].eq(53).all()

fig, ax = plt.subplots(figsize=(9, 3.2))
ax.plot(daily.index, daily["receipts"], marker="o", ms=3, color="#477b83")
ax.axvline(pd.Timestamp("2016-04-16"), color="#bd4b3b", ls="--", lw=1,
           label="16 Apr earthquake")
ax.set_ylabel("Transactions across 53 reporting stores")
ax.set_title("Recorded transactions around the April 2016 earthquake")
ax.legend(loc="upper left", frameon=False)
ax.tick_params(axis="x", rotation=35)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_eda_event_transactions.png", dpi=160)

# %% Cell 4 — Figure for the first store-family pattern
# Why: show a real weekly pattern at the same row level as the eventual forecast target.
bread = train[(train["store_nbr"] == 1) & (train["family"] == "BREAD/BAKERY")]
weekday_mean = bread.groupby(bread["date"].dt.dayofweek)["sales"].mean()
assert len(weekday_mean) == 7

fig, ax = plt.subplots(figsize=(8, 3.2))
ax.bar(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
       weekday_mean.values, color="#477b83")
ax.set_ylabel("Average recorded unit sales per observed day")
ax.set_title("Store 1 BREAD/BAKERY: average sales vary across weekdays")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_eda_store1_bread_weekday.png", dpi=160)
print("Store 1 BREAD/BAKERY weekday means:", weekday_mean.round(1).tolist())

# %% Cell 5 — Figure for family-wide zeros: do zeros look the same across families?
# Why: compare two familiar families on days when each store recorded some sales.
store_selling = train[store_total > 0].copy()
store_selling["year"] = store_selling["date"].dt.year
families = ["BREAD/BAKERY", "HOME CARE"]
family_examples = store_selling[store_selling["family"].isin(families)].copy()
family_examples["positive"] = family_examples["sales"] > 0
family_coverage = family_examples.groupby(["year", "family"])["positive"].mean().unstack() * 100
assert family_coverage.loc[2013, "BREAD/BAKERY"] == 100
assert family_coverage.loc[2013, "HOME CARE"] == 0
assert family_coverage.loc[2016, "HOME CARE"] > 99.9

fig, ax = plt.subplots(figsize=(8, 3.8))
for family, color in [("BREAD/BAKERY", "#477b83"), ("HOME CARE", "#cf7946")]:
    ax.plot(family_coverage.index, family_coverage[family], marker="o", lw=2.5,
            color=color, label=family)
ax.set_xticks(family_coverage.index, ["2013", "2014", "2015", "2016", "2017*"])
ax.set_ylim(-5, 108)
ax.set_ylabel("Store-days with positive family sales (%)")
ax.set_title("A family zero can reflect a changing recording pattern")
ax.text(0, -0.21, "Only store-days with any positive sales; *2017 ends 15 Aug",
        transform=ax.transAxes, fontsize=9, color="#555555")
ax.legend(loc="center right", frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_eda_family_coverage.png", dpi=160, bbox_inches="tight")
print("Positive-family share on store-selling days (%):\n", family_coverage.round(1).to_string())

# %% Cell 6 — Figure for promotion data coverage
# Why: a zero promotion count needs to be read against how the field is used over time.
train["year"] = train["date"].dt.year
promotion_coverage = train.groupby("year")["onpromotion"].apply(lambda s: (s > 0).mean()) * 100
assert promotion_coverage.loc[2013] == 0

fig, ax = plt.subplots(figsize=(7.5, 3.6))
bars = ax.bar(["2013", "2014", "2015", "2016", "2017*"], promotion_coverage.values,
              color="#477b83")
ax.bar_label(bars, labels=[f"{v:.0f}%" for v in promotion_coverage.values], padding=3)
ax.set_ylim(0, 55)
ax.set_ylabel("Sales rows with any promotion recorded (%)")
ax.set_title("Promotion counts become common later in the file")
ax.text(0, -0.23, "*2017 ends 15 Aug", transform=ax.transAxes, fontsize=9,
        color="#555555")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_eda_promotion_coverage.png", dpi=160, bbox_inches="tight")
print("Rows with any promotion (%):", promotion_coverage.round(1).to_dict())

# %% Cell 7 — Load the raw sales file once for six concrete zero histories
# Each plot below shows recorded sales activity; it does not identify why a zero occurred.
sales = train[["date", "store_nbr", "family", "sales"]].copy()
store_day = sales.groupby(["date", "store_nbr"], as_index=False)["sales"].sum()
store_day["positive"] = store_day["sales"] > 0

# %% Cell 8 — Store 52: the first day with any positive recorded sale
# All 33 family rows exist before this date, so a row is not proof of store activity.
s52 = sales[sales["store_nbr"] == 52].groupby("date")["sales"].apply(lambda s: (s > 0).sum())
view52 = s52.loc["2017-04-12":"2017-05-03"]
first52 = s52[s52 > 0].index.min()
assert first52 == pd.Timestamp("2017-04-20")
assert view52.loc["2017-04-19"] == 0
assert s52.loc[:first52 - pd.Timedelta(days=1)].eq(0).all()
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(view52.index, view52.values, color="#477b83")
ax.axvline(first52, color="#c95c45", ls="--", lw=1.5, label="First positive sale")
ax.set_ylabel("Families with positive sales")
ax.set_title("Store 52: rows existed before sales appeared")
ax.legend(frameon=False)
ax.tick_params(axis="x", rotation=35)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_late_store.png", dpi=160)
print("Store 52 first positive sale:", first52.date(), "positive families that day:", int(s52.loc[first52]))

# %% Cell 9 — Store 18: a long store-wide zero spell, then positive sales again
s18 = store_day[store_day["store_nbr"] == 18].set_index("date")["positive"].sort_index()
zero_spell = s18.loc["2016-08-15":"2016-12-02"]
assert len(zero_spell) == 110 and not zero_spell.any()
assert s18.loc["2016-08-14"] and s18.loc["2016-12-03"]
monthly18 = s18.loc["2016-06-01":"2017-02-28"].groupby(s18.loc["2016-06-01":"2017-02-28"].index.to_period("M")).agg(["sum", "size"])
fig, ax = plt.subplots(figsize=(8, 3.4))
labels18 = monthly18.index.strftime("%b %y")
ax.bar(labels18, monthly18["size"], color="#d9e1e3", label="Dates with rows")
ax.bar(labels18, monthly18["sum"], color="#477b83", label="Dates with any sales")
ax.set_ylabel("Days in month")
ax.set_title("Store 18: a store-wide zero spell, then sales resume")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, ncol=2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_store_pause.png", dpi=160, bbox_inches="tight")
print("Store 18 all-zero spell: 2016-08-15 to 2016-12-02,", len(zero_spell), "observed dates")

# %% Cell 10 — Store 1 HOME CARE: late first sale and whole zero months
home = sales[(sales["store_nbr"] == 1) & (sales["family"] == "HOME CARE")].set_index("date")["sales"]
first_home = home[home > 0].index.min()
assert first_home == pd.Timestamp("2014-01-02")
assert not home.loc["2013"].gt(0).any()
months = pd.period_range("2014-01", "2014-12", freq="M")
home_days = home.loc["2014"].gt(0).groupby(home.loc["2014"].index.to_period("M")).sum().reindex(months)
s1 = store_day[store_day["store_nbr"] == 1].set_index("date")["positive"]
store_days = s1.loc["2014"].groupby(s1.loc["2014"].index.to_period("M")).sum().reindex(months)
assert home_days.loc["2014-02"] == 0 and store_days.loc["2014-02"] > 0
national_home = sales[(sales["family"] == "HOME CARE") & sales["date"].dt.year.eq(2014)]
national_month = national_home.groupby(national_home["date"].dt.to_period("M"))["sales"].apply(lambda s: (s > 0).sum())
assert national_month.loc[months[home_days.eq(0)]].eq(0).all()
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.bar(months.strftime("%b"), store_days, color="#d9e1e3", label="Store 1 recorded any sales")
ax.bar(months.strftime("%b"), home_days, color="#cf7946", label="HOME CARE recorded sales")
ax.set_ylabel("Days in 2014")
ax.set_title("Store 1 HOME CARE: positive in some months, zero in others")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, ncol=2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_home_care.png", dpi=160, bbox_inches="tight")
print("Store 1 HOME CARE first positive:", first_home.date(), "zero months in 2014:", [str(m) for m in months[home_days.eq(0)]])

# %% Cell 11 — Store 9 BOOKS: an all-zero store-family history
# Compare with Store 1 in 2017 so the zero is not mistaken for a family-wide absence.
book17 = sales[(sales["family"] == "BOOKS") & (sales["store_nbr"].isin([1, 9])) & sales["date"].dt.year.eq(2017)]
book_positive = book17.groupby("store_nbr")["sales"].apply(lambda s: (s > 0).sum())
store_positive = store_day[store_day["date"].dt.year.eq(2017) & store_day["store_nbr"].isin([1, 9])].groupby("store_nbr")["positive"].sum()
assert book_positive.loc[9] == 0 and book_positive.loc[1] > 0
assert sales[(sales["store_nbr"] == 9) & (sales["family"] == "BOOKS")]["sales"].eq(0).all()
assert store_positive.loc[9] > 0
fig, ax = plt.subplots(figsize=(7, 3.4))
xpos = [0, 1]
ax.bar([v - 0.18 for v in xpos], store_positive.loc[[1, 9]], width=0.36, color="#d9e1e3", label="Store recorded any sales")
ax.bar([v + 0.18 for v in xpos], book_positive.loc[[1, 9]], width=0.36, color="#477b83", label="BOOKS recorded sales")
ax.set_xticks(xpos, ["Store 1", "Store 9"])
ax.set_ylabel("Days, Jan–15 Aug 2017")
ax.set_title("Store 9 sells other families, but records no BOOKS sales")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, ncol=2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_never_books.png", dpi=160, bbox_inches="tight")
print("2017 BOOKS positive days, stores 1 and 9:", book_positive.to_dict())

# %% Cell 12 — Store 1 BOOKS: first sale late, then occasional rather than daily sales
book1 = sales[(sales["store_nbr"] == 1) & (sales["family"] == "BOOKS")].set_index("date")["sales"]
first_book = book1[book1 > 0].index.min()
assert first_book == pd.Timestamp("2016-10-13")
book_window = book1.loc["2016-10":"2017-08"]
book_month = book_window.gt(0).groupby(book_window.index.to_period("M")).sum()
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(book_month.index.strftime("%b %y"), book_month, color="#477b83")
ax.set_ylabel("Days with BOOKS sales")
ax.set_title("Store 1 BOOKS: positive sales are occasional after a late start")
ax.tick_params(axis="x", rotation=35)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_sparse_books.png", dpi=160)
print("Store 1 BOOKS first positive:", first_book.date(), "positive days through 2017-08-15:", int(book_window.gt(0).sum()))

# %% Cell 13 — Store 6 SCHOOL AND OFFICE SUPPLIES: sales stop while the store remains active
school = sales[(sales["store_nbr"] == 6) & (sales["family"] == "SCHOOL AND OFFICE SUPPLIES")].set_index("date")["sales"]
last_school = school[school > 0].index.max()
assert last_school == pd.Timestamp("2017-01-12")
months6 = pd.period_range("2016-07", "2017-08", freq="M")
family6 = school.loc["2016-07":"2017-08"].gt(0).groupby(school.loc["2016-07":"2017-08"].index.to_period("M")).sum().reindex(months6)
s6 = store_day[store_day["store_nbr"] == 6].set_index("date")["positive"]
active6 = s6.loc["2016-07":"2017-08"].groupby(s6.loc["2016-07":"2017-08"].index.to_period("M")).sum().reindex(months6)
assert family6.loc["2017-02":].eq(0).all() and active6.loc["2017-02":].gt(0).all()
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.bar(months6.strftime("%b %y"), active6, color="#d9e1e3", label="Store 6 recorded any sales")
ax.bar(months6.strftime("%b %y"), family6, color="#cf7946", label="School supplies recorded sales")
ax.set_ylabel("Days in month")
ax.set_title("Store 6: this family stops recording sales while the store continues")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=2)
ax.tick_params(axis="x", rotation=40)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_zero_stopped_school.png", dpi=160, bbox_inches="tight")
other_after = sales[(sales["family"] == "SCHOOL AND OFFICE SUPPLIES") & (sales["store_nbr"] != 6) & (sales["date"] > last_school) & (sales["sales"] > 0)]
assert len(other_after) > 0
print("Store 6 school supplies last positive:", last_school.date(), "; positive rows at other stores afterward:", len(other_after))

# %% Cell 14 — How many stores record sales on each observed day?
# Why: a chain-wide sum can change when the contributing set of stores changes.
stores_selling = store_day.groupby("date")["positive"].sum()
assert stores_selling.loc["2017-01-01"] <= 2
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(stores_selling.index, stores_selling.values, color="#477b83", lw=0.9)
ax.set_ylim(0, 57)
ax.set_ylabel("Stores with any positive sales")
ax.set_title("The number of stores contributing sales changes over time")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_codex_stores_selling.png", dpi=160)
print("Stores recording sales on 2017-01-01:", int(stores_selling.loc["2017-01-01"]))

# %% Cell 15 — Which families have fractional sales quantities?
# Why: explain why sales can have decimals and why family quantities are not revenue.
train["fractional"] = (train["sales"] % 1).abs() > 1e-9
fractional_share = train.groupby("family")["fractional"].mean().mul(100)
chosen_families = ["MEATS", "POULTRY", "PRODUCE", "BREAD/BAKERY", "GROCERY I"]
assert fractional_share.loc["MEATS"] > 90 and fractional_share.loc["BREAD/BAKERY"] > 40
fig, ax = plt.subplots(figsize=(8, 3.6))
bars = ax.barh(chosen_families[::-1], fractional_share.loc[chosen_families[::-1]], color="#477b83")
ax.bar_label(bars, labels=[f"{v:.0f}%" for v in fractional_share.loc[chosen_families[::-1]]], padding=3)
ax.set_xlim(0, 105)
ax.set_xlabel("Rows with a non-integer sales quantity (%)")
ax.set_title("Fractional sales occur in several product families")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_codex_fractional_sales.png", dpi=160)
print("Fractional sales rows overall (%):", round(train["fractional"].mean() * 100, 1))

# %% Cell 16 — Which families contain store histories that never record a sale?
# Why: one all-zero example should be placed in the context of all 1,782 series.
series_max = train.groupby(["store_nbr", "family"])["sales"].max()
never_positive = series_max.eq(0).groupby("family").sum().loc[lambda s: s > 0].sort_values()
assert never_positive.sum() == 53
fig, ax = plt.subplots(figsize=(8, 3.5))
bars = ax.barh(never_positive.index, never_positive.values, color="#cf7946")
ax.bar_label(bars, padding=3)
ax.set_xlim(0, 32)
ax.set_xlabel("Stores with no positive sale in this family")
ax.set_title("All-zero store–family histories cluster in four families")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_codex_never_positive.png", dpi=160)
print("Never-positive histories:", never_positive.to_dict())

# %% Cell 17 — How many stores can a national vs local calendar record describe?
# Why: holiday scope must be mapped through the store's city or state before joining.
stores = pd.read_csv("data/stores.csv")
holidays = pd.read_csv("data/holidays_events.csv", parse_dates=["date"])
national = holidays[(holidays["date"] == "2017-08-11") & (holidays["locale"] == "National")]
local = holidays[(holidays["date"] == "2016-04-21") & (holidays["locale"] == "Local") & (holidays["locale_name"] == "Riobamba")]
assert len(national) == 1 and len(local) == 1
scope = [len(stores), int(stores["city"].eq("Riobamba").sum())]
assert scope == [54, 1]
fig, ax = plt.subplots(figsize=(8, 3.4))
bars = ax.bar(["National transfer\n11 Aug 2017", "Local Riobamba holiday\n21 Apr 2016"], scope,
              color=["#477b83", "#cf7946"])
ax.bar_label(bars, padding=3)
ax.set_ylim(0, 60)
ax.set_ylabel("Stores in the record's geographic scope")
ax.set_title("A calendar record does not apply to every store")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("figures/data_foundations/fig_codex_holiday_scope.png", dpi=160)
print("National vs Riobamba local scope:", scope)
