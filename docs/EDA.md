# Exploratory data analysis — what the data shows and what the numbers mean

Code: `03_eda.py` (one cell per section below). Figures: `../figures/eda/NN_*.png`. Printed output of the
last run: `../figures/eda/03_eda_output.txt`. Data: Kaggle "Store Sales — Time Series Forecasting"
(an Ecuadorian grocery chain), training period 2013-01-01 to 2017-08-15.

**Units throughout.** `sales` is the *recorded sales quantity* of one product family in one store on one day.
It is not money. About 15% of values have decimals (meat, poultry, deli, produce) — goods sold by weight.
"Total sales" sums quantities across families (kg + pieces), so it is good for timing and shape, not as a
revenue or volume figure.

---

## 0. What one row is
3,000,888 rows = 1,684 days × 54 stores × 33 product families. Every day that exists has all 1,782
store–family rows. Four dates are absent: 25 December 2013–2016.

## 1. Total sales over time — `01_total_sales.png`

![1. Total sales over time](../figures/eda/01_total_sales.png)

**Numbers.** Mean daily total: 386,822 (2013) → 577,040 (2014) → 663,546 (2015) → 792,962 (2016)
→ 859,314 (2017, Jan–Aug). 1 January totals: 2,512 to 16,433 — almost nothing.
**What it means.** The chain's recorded sales roughly double from 2013 to 2016, with a peak every December
and a near-zero 1 January. **But the doubling is not all demand:** the 28-day mean jumps in steps in early
2014 and mid-2015. Those steps coincide with whole product families starting to be recorded (Section 5) and
new stores joining (Section 6).
**Caveat.** A chain total mixes demand growth with changes in what and where is recorded. That is why the
modelling uses one store × family series.

## 2. Which product families matter — `02_family_share.png`

![2. Which product families matter](../figures/eda/02_family_share.png)

**Numbers (last 12 months).** GROCERY I 29.6%, BEVERAGES 22.2%, PRODUCE 15.0%, CLEANING 7.9%, DAIRY 5.9%.
Top 3 = 66.9%, top 10 = 93.1%. 14 families are below 0.1% each.
**What it means.** Volume is concentrated in a few staples. Any volume-weighted accuracy measure (e.g. WAPE)
is decided by these families; small families barely move it.
**Caveat.** Shares add quantities of different units.

## 3. Which stores matter — `03_store_size.png`

![3. Which stores matter](../figures/eda/03_store_size.png)

**Numbers.** Mean daily sales by store type: A 30,686 (9 stores), D 15,096 (18), B 14,579 (8), E 13,124 (4),
C 8,299 (15). The largest store sells 9.9× the smallest.
**What it means.** Stores differ by an order of magnitude; type A stores are the big ones. A model that pools
stores must work in relative (log) terms, or the big stores dominate it.

## 4. Distribution of daily sales — `04_distribution.png`

![4. Distribution of daily sales](../figures/eda/04_distribution.png)

**Numbers.** Positive values: median 78.5, mean 520.7, 99th percentile 6,564.7; skewness 6.2. After taking
logs, skewness −0.03. 31.3% of all rows are zero.
**What it means.** "Mean far above median" = a few very large store–families pull the average up (right
skew). On the log scale the distribution is nearly symmetric: changes are proportional (e.g. "+20% on
Sundays"), so models are built on log sales.

## 5. Where and when the zeros are — `05_zero_heatmap.png`

![5. Where and when the zeros are](../figures/eda/05_zero_heatmap.png)

**Numbers.** Share of zero rows by year: 50.5% (2013), 37.2%, 29.3%, 18.4%, 15.1% (2017). Families with >95%
zeros in 2013 but <20% in 2016: MAGAZINES, PLAYERS AND ELECTRONICS, CELEBRATION, HOME CARE, HOME AND
KITCHEN I and II. Food staples (GROCERY I, DAIRY, BEVERAGES, MEATS …) are almost never zero.
**What it means.** Zeros are concentrated in a few non-food families and in the early years. A family that is
zero in *every* store for a whole year was most likely not yet recorded — those zeros are missing data, not
"no demand". This is also what causes the steps in Section 1.
**Caveat.** The data cannot distinguish "not recorded", "out of stock" and "no demand"; we describe patterns.

## 6. How many stores record sales each day — `06_stores_selling.png`

![6. How many stores record sales each day](../figures/eda/06_stores_selling.png)

**Numbers.** 8 stores record their first sale after January 2013: 36 (May 2013), 53 (May 2014), 20, 29, 21,
42, 22 (2015) and 52 (April 2017). On 1 January only 1–2 of 54 stores record any sales.
**What it means.** The store count grows from 46 to 54, so chain totals grow partly because stores join.
Dips in the line are stores with runs of zero-sales days (renovation or data gaps — the data cannot tell).
25 December has no rows at all (a missing date); 1 January has rows full of zeros (a recorded zero).

## 7. Weekly pattern — `07_weekday.png`

![7. Weekly pattern](../figures/eda/07_weekday.png)

**How it is measured.** Each day's total divided by the mean of the 28 days centred on it. 28 days contain
exactly four of each weekday, so the reference favours no day and moves with the trend. 1.00 = a normal day.
**Numbers (median, last 2 years).** Mon 0.94, Tue 0.86, Wed 0.91, **Thu 0.76**, Fri 0.90, Sat 1.17, **Sun 1.30**.
**What it means.** A Sunday sells about 30% more than an average day around it; Thursday about 24% less.
The boxes are narrow and do not overlap much: the weekly rhythm is strong and regular — the first thing a
model must capture (weekday dummies).

## 8. Day of the month: salary timing — `08_day_of_month.png`

![8. Day of the month: salary timing](../figures/eda/08_day_of_month.png)

**How it is measured.** The Section-7 ratio, divided again by its weekday average (so a month starting on a
Sunday does not look like a "1st of month" effect), then averaged by day of month. Public-sector wages are
paid on the 15th and the last day of the month.
**Numbers.** Days 1–5: 1.23, 1.18, 1.15, 1.10, 1.05. The 15th: 0.97, the 16th: 1.01. Days 20–28: 0.96 on
average; the 31st about 1.08.
**What it means.** Sales are 23% above normal on the 1st and fade over the first five days; they are lowest in
the days before the month ends. The salary day itself (15th) is not special. Spending follows money
arriving, with a lag of a few days → in the model: a "days 1–5" dummy, tested against a "payday" dummy.

## 9. Month of the year — `09_month.png`

![9. Month of the year](../figures/eda/09_month.png)

**Numbers (2014–2016).** Mean day of each month relative to the year's mean day: December **1.33**,
November 1.11, Sep–Oct 1.08, February 0.83 (lowest), others 0.88–1.03.
**What it means.** December days sell about a third more than an average day of the year; the rest of the year
is fairly flat → month dummies (December dominates).
**Caveat.** Only three full years, and the totals contain the recording steps of Section 1.

## 10. Holidays and the 2016 earthquake — `10_earthquake.png`

![10. Holidays and the 2016 earthquake](../figures/eda/10_earthquake.png)

**Numbers.** 46 national days off; median sales vs nearby same weekdays 1.09, range 0.76–1.68.
Earthquake (Saturday 16 April 2016, evening), sales vs the same weekday in the 4 prior weeks:
16 Apr 0.91, **17 Apr 1.26, 18 Apr 1.91, 19 Apr 1.76, 20 Apr 1.52, 21 Apr 1.66, 22 Apr 1.20**, 23 Apr 1.08,
24 Apr 1.03.
**What it means.** A day off moves sales by about +9% typically, but some holidays go down and some up by
two-thirds — holidays are heterogeneous. After the earthquake sales nearly doubled for six days (relief
buying) and were back to normal within a week → one dummy for 17–22 April 2016, so this one-off does not
distort the other estimates.

## 11. Promotions — `11_promotions.png`

![11. Promotions](../figures/eda/11_promotions.png)

**Numbers.** Share of rows with any item on promotion: 0% (2013), 10% (2014), 21%, 35%, 45% (2017). Last 12
months, mean sales on rows with vs without promotion: GROCERY I 4,736 vs 604; BEVERAGES 3,552 vs 463;
PRODUCE 2,423 vs 1,594.
**What it means.** Promotions are not recorded in 2013 and grow steadily. Promoted rows sell much more — but
big stores promote more, and stores promote when they expect demand. This is association, not the effect of a
promotion. Promotions are also only usable for forecasting if the future schedule is known.

## 12. Oil price — `12_oil.png`

![12. Oil price](../figures/eda/12_oil.png)

**Numbers.** Mean WTI price 98.0 USD (2013) vs 43.2 USD (2016). Correlation of monthly averages, oil vs
sales: −0.79; correlation of month-to-month *changes*: 0.03.
**What it means.** Oil halved in late 2014 while recorded sales kept rising. The strong negative correlation
in levels exists only because one series trends down and the other up (a spurious correlation between
trending series). Changes are unrelated. Oil is context for Ecuador's economy, not a forecasting input —
and future prices are unknown when forecasting.

## 13. Transactions vs sales — `13_transactions.png`

![13. Transactions vs sales](../figures/eda/13_transactions.png)

**Numbers.** 83,488 store-days; correlation 0.84; median 7.2 units of recorded sales per transaction.
**What it means.** Busier store-days sell more, as expected. Transactions are counted once per store-day
(not per family), and only exist for the past, so they help explain sales but cannot be used to forecast them.

## 14. The series we model: Store 3, GROCERY I — `14_store3_grocery.png`

![14. The series we model: Store 3, GROCERY I](../figures/eda/14_store3_grocery.png)

**Numbers.** 1,688 days; the only gaps are 25 December (4) and 1 January (5, store-wide zero). Mean daily sales
6,364 (2013), 7,216, 8,005, 8,628, 8,825 (2017). Weekday means: Mon 7,377, Tue 6,676, Wed 7,409,
**Thu 6,047**, Fri 7,042, Sat 9,317, **Sun 10,207**. December clearly highest. Rolling 28-day mean vs SD:
correlation 0.73 in levels, 0.16 in logs.
**What it means.** A clean, real store × family series: no zeros apart from 1 January, no outliers. Upward
trend that slows (+13%, +11%, +8%, +4% per year), a strong weekend peak, a December high, the month-start
lift and the earthquake week. Its variability grows with its level in levels but not in logs → model log
sales. These patterns become the dummies in `14_store3_grocery.py`.
