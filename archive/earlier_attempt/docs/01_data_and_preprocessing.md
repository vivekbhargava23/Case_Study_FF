# 1. Data and preprocessing

Code: `01_build_panel.py` (builds the panel), `02_zeros_and_sample.py` (evidence for the zero handling and the sample start).

## 1.1 Raw files

| File | Rows | Columns | Period |
|---|---|---|---|
| train.csv | 3,000,888 | id, date, store_nbr, family, sales, onpromotion | 2013-01-01 – 2017-08-15 |
| test.csv | 28,512 | id, date, store_nbr, family, onpromotion | 2017-08-16 – 2017-08-31 (16 days) |
| stores.csv | 54 | store_nbr, city, state, type, cluster | – |
| holidays_events.csv | 350 | date, type, locale, locale_name, description, transferred | 2012-03-02 – 2017-12-26 |
| oil.csv | 1,218 | date, dcoilwtico | 2013-01-01 – 2017-08-31 |
| transactions.csv | 83,488 | date, store_nbr, transactions | 2013-01-01 – 2017-08-15 |

Kaggle's test file covers 16 days; the brief asks for 28. Model quality is therefore measured on 28-day windows cut out of the training data. The test file is only relevant for a Kaggle submission.

## 1.2 Checks on train

| Check | Result |
|---|---|
| Duplicate (date, store, family) keys | 0 |
| Stores / families / dates | 54 / 33 / 1,684 |
| Rows per date | 1,782 on every date (= 54 × 33): the panel is balanced |
| Missing calendar days | 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25 (stores closed on Christmas) |
| Negative sales | 0 |
| Test series also present in train | 1,782 of 1,782 |
| Stores missing from stores.csv | none |

## 1.3 The complete daily grid (Christmas)

The grid is every combination of store × family × calendar day: 54 × 33 × 1,688 = **3,008,016 rows**, which is train plus the 7,128 missing Christmas rows.

**Why:** later steps use "the same weekday last week". In pandas, `shift(7)` moves 7 rows, not 7 days. With Christmas missing, a 7-row step would silently cover 8 days in the week after Christmas. On a complete grid, rows and days coincide.

**Christmas rows get sales = NaN, not 0.** A 0 would claim "the store was open and sold nothing". NaN says "no observation". These rows are flagged `missing_day = 1` and never enter estimation.

The grid is a left join: every grid row is kept, and sales and onpromotion are attached where train has a row.

## 1.4 Joins

### Stores
A many-to-one join on `store_nbr` adds city, state, type and cluster to every row.

A `region` column is added from the state (province), using Ecuador's mainland regions. This is geographic knowledge, not data. It matters because the regions have different school calendars (see `02_demand_patterns.md`).

| Region | Provinces in the data | Stores |
|---|---|---|
| Costa (coast) | Esmeraldas, Manabí, Santa Elena, Guayas, Los Ríos, El Oro, Santo Domingo de los Tsáchilas | 23 |
| Sierra (highlands) | Imbabura, Pichincha, Cotopaxi, Tungurahua, Bolívar, Chimborazo, Azuay, Loja | 30 |
| Oriente (Amazon) | Pastaza | 1 |

### Transactions (receipts per store and day)
- Store-days with sales > 0 but no transactions record: **118** (negligible).
- Store-days with transactions but zero sales: **0**.
- Joined for analysis only. Transactions are not a forecasting input: they are unknown on future days and move together with sales.

### Oil (daily WTI price, trading days only)
- Missing on 525 of 1,688 calendar days (weekends and holidays).
- Filled forward with the last known price. The very first day (2013-01-01) is filled backward.
- Kept in the panel, but not used for forecasting (see `03_regions_and_auxiliary_data.md`).

### Holidays: matched by locale
The raw file has one row per holiday and date, with `type` (Holiday, Transfer, Bridge, Additional, Work Day, Event), `locale` (National, Regional, Local), `locale_name` and `transferred`.

1. **Name check.** Every local name matches a store city and every regional name a store state, so no holiday is lost in the join.
2. **Transferred holidays are dropped** (350 → 338 rows). Example: Primer Grito, 2016-08-10, has `transferred = True`, so people worked that day. The day off was 2016-08-12, which has its own row of type `Transfer`.
3. **Each holiday is attached to the stores it applies to.** National → all 54 stores (cross join). Regional → stores whose state equals `locale_name`. Local → stores whose city equals `locale_name`. Result: 338 holiday rows → 9,488 holiday × store rows. Joining on date alone would wrongly give a Guayaquil city holiday to the Quito stores.
4. **One 0/1 column per kind of day.** Separate columns are needed because two kinds can fall on the same day. The grouping follows the measured effects (`02_demand_patterns.md`, section 2.4):

| Column | Rows | Reason |
|---|---|---|
| `hol_national` | National Holiday / Transfer / Bridge | National day off; sales mostly go up |
| `hol_local` | Regional or Local Holiday / Transfer | Only the stores of that city or state |
| `pre_christmas` | Dec 21–24 | Consistent +20% to +32% |
| `hol_additional` | Other "Additional" days (Dec 26, Dec 31, eves of Mother's Day and local founding days) | Small effects |
| `mothers_day` | Event "Día de la Madre" | −29% on all 5 occurrences |
| `event_other` | Other events (World Cup 2014, Black Friday, Cyber Monday), earthquake excluded | Small and mixed |
| `workday` | Make-up working days | Rare |

5. **One row per date and store.** Multiple holidays on the same store-date are collapsed with `max`, so a 1 in either row stays 1.
6. **Left join onto the panel**, with missing values set to 0 ("not a holiday").

## 1.5 Calendar columns and other dummies

| Column | Definition | Evidence |
|---|---|---|
| `dow`, `dom`, `month`, `year` | Weekday (0 = Monday), day of month, month, year | – |
| `payday` | 15th and last day of the month (wage dates from the data description) | Weak in the data |
| `post_payday` | Days 1–5 of the month | Where the pay-cycle effect actually sits |
| `quake_surge` | 2016-04-17 to 2016-04-22 | The days sales were actually up after the earthquake |

## 1.6 Zero classification

**Question:** when a row says sales = 0, is it demand ("nobody bought it") or missing data?

**Building blocks per row:**
- `series_total`: the store-family's total sales over all years. If it is 0, the store never carries the family.
- `store_day_total`: the whole store's sales that day. If it is 0, the store was closed.
- `family_day_total`: the family's sales across all 54 stores that day. If it is 0, the family was not recorded nationally.
- `store_first_sale`: the store's first day with any sale (its opening).
- `series_first_sale`: the store-family's first day with a sale (its launch).
- `stretch_len`: the length of the run of consecutive zero (or non-zero) days the row belongs to.

**Stretches.** Each series is cut into blocks of consecutive days that are all zero or all non-zero, computed within store × family groups:

```
sales:        3  0  0  0  5  0  2
new stretch?  T  T  F  F  T  T  T    (zero/non-zero differs from yesterday; first day always T)
stretch:      1  2  2  2  3  4  5    (running count of the Ts)
stretch_len:  1  3  3  3  1  1  1    (days in that stretch)
```

**Why 28 days marks a "long" zero stretch.** An item that sells on average L units a day produces k zeros in a row with probability of roughly e^(−k·L). For anything that sells regularly, a month of zeros is not bad luck: the item was off the shelf, not recorded, or out of season.

Distribution of zero stretches (after launch, store open; 89,859 stretches):

| Statistic | Days |
|---|---|
| Median | 1 |
| 75th percentile | 2 |
| 90th percentile | 5 |
| 95th percentile | 9 |
| 99th percentile | 91 |
| Maximum | 365 |

Almost all stretches are short (intermittent demand), with a separate long tail. The 28-day cut-off sits in the gap between the two, so values such as 21 or 35 would classify nearly the same rows. 28 days is also the forecast horizon.

**Rules: first match wins.**

| Zero type | Rule | Rows | Share of all rows | Share of zeros |
|---|---|---|---|---|
| positive | sales > 0 | 2,061,758 | 68.54% | – |
| missing_day | Christmas (sales NaN) | 7,128 | 0.24% | 0.8% |
| never_sells | series total = 0 | 89,252 | 2.97% | 9.4% |
| store_not_open | before the store's first sale | 214,429 | 7.13% | 22.7% |
| store_closed | store sold nothing that day | 19,275 | 0.64% | 2.0% |
| family_not_recorded | no store sold the family that day | 332,503 | 11.05% | 35.1% |
| pre_launch | before the series' first sale | 34,762 | 1.16% | 3.7% |
| long_zero_run | zero stretch ≥ 28 days | 72,661 | 2.42% | 7.7% |
| **genuine_zero** | everything else | 176,248 | 5.86% | **18.6%** |

**`use_in_fit` = 1 only for positive sales and genuine zeros.** Everything else is excluded when anything is estimated. When a forecast is evaluated, every actual counts: nothing is dropped from evaluation.

## 1.7 Store openings

Every other store sells from 2013-01-02 (Jan 1 is closed everywhere). Eight stores open during the sample:

| Store | First sale |
|---|---|
| 36 | 2013-05-09 |
| 53 | 2014-05-29 |
| 20 | 2015-02-13 |
| 29 | 2015-03-20 |
| 21 | 2015-07-24 |
| 42 | 2015-08-21 |
| 22 | 2015-10-09 |
| 52 | 2017-04-20 (only about 4 months of history) |

## 1.8 Sample start: 2015-07-01

The monthly share of zero types (`02_zeros_and_sample.py`, cell 3) shows the decision:
- **2013:** about a quarter of all rows are families that no store recorded at all.
- **2014 to mid-2015:** those families switch on and off month by month across all stores at once. That is the recording system, not customers. The steps and dips in total sales in this period are the same artefact.
- **From mid-2015:** the share of `family_not_recorded` is close to zero.

Before mid-2015, any trend or level estimate would partly measure recording gaps. From 2015-07-01:
- usable rows: **1,231,078**, which is 88.9% of all rows in that period;
- series with any usable data: **1,725 of 1,782**.

## 1.9 Intermittent demand by family

Genuine zeros as a share of usable rows, last 12 months:

| Family | Share of genuine zeros |
|---|---|
| BABY CARE | 68.2% |
| HOME APPLIANCES | 61.3% |
| BOOKS | 48.7% |
| HARDWARE | 39.7% |
| SCHOOL AND OFFICE SUPPLIES | 33.0% |
| MAGAZINES | 14.5% |
| BEAUTY | 14.4% |
| PET SUPPLIES | 12.1% |
| All fresh and staple families (PRODUCE, DAIRY, MEATS, POULTRY, BREAD/BAKERY, DELI, EGGS, GROCERY I, BEVERAGES, CLEANING, …) | ≈ 0% |

The families that matter for a fresh-food business have essentially continuous demand. Intermittency is confined to a few non-food families.

## 1.10 Known limitations of the preprocessing

- **Zero labels use the full data period.** A zero stretch that starts shortly before a forecast date is labelled "long" only because it continues afterwards. That removes those days from the history of the backtest. The effect can only raise those forecasts while actuals stay at zero, so it makes measured accuracy worse, not better.
- **Off-season zeros.** For SCHOOL AND OFFICE SUPPLIES and LAWN AND GARDEN, long zero stretches are partly the off-season (`02_demand_patterns.md`, section 2.7), not items missing from the shelf. Labelling them `long_zero_run` treats real seasonal lows as missing data.
- **Stockouts.** Recorded sales are not unconstrained demand: an empty shelf also produces low sales.
