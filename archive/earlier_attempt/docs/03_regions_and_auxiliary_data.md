# 3. Where demand lives, and what the auxiliary data can and cannot do

Code: `04_regions_and_store_types.py` (sections 3.1–3.6), `05_auxiliary_data.py` (sections 3.7–3.9).

## 3.1 Concentration (last 12 months of data)

**By family**

| Family | Share of sales | Cumulative |
|---|---|---|
| GROCERY I | 29.6% | 29.6% |
| BEVERAGES | 22.2% | 51.9% |
| PRODUCE | 15.0% | 66.9% |
| CLEANING | 7.9% | 74.8% |
| DAIRY | 5.9% | 80.6% |
| BREAD/BAKERY | 3.5% | 84.1% |
| POULTRY | 2.5% | 86.6% |
| MEATS | 2.4% | 89.0% |
| PERSONAL CARE | 2.1% | 91.1% |
| DELI | 2.0% | 93.1% |

**By region**
- Sierra: 68.5% of sales (30 stores; Quito alone has 18).
- Costa: 30.7% (23 stores).
- Oriente: 0.8% (1 store).

**Stores by region and type**

| | A | B | C | D | E |
|---|---|---|---|---|---|
| Costa | 2 | 3 | 7 | 7 | 4 |
| Sierra | 7 | 5 | 7 | 11 | 0 |
| Oriente | 0 | 0 | 1 | 0 | 0 |

**Average daily sales per store, by type**

| Type | Stores | Mean | Min | Max |
|---|---|---|---|---|
| A | 9 | 30,602 | 7,387 | 46,612 |
| B | 8 | 14,539 | 7,968 | 20,246 |
| C | 15 | 8,276 | 4,715 | 15,094 |
| D | 18 | 15,054 | 5,198 | 38,463 |
| E | 4 | 13,088 | 12,138 | 14,670 |

**Consequences**
- Three families make up two thirds of sales, and the Sierra about 70%. A volume-weighted metric such as WAPE mostly reflects these.
- Type A stores are the largest and type C the smallest. Type D spans a wide range, so `type` is only partly a size class.

## 3.2 Weekday index by region and store type

Each group's daily total is divided by its own centred 28-day average, from 2015-07 onwards. National holidays, Jan 1 and the earthquake surge are excluded.

| | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|---|
| Costa | 0.96 | 0.95 | 0.93 | 0.80 | 0.91 | 1.13 | 1.25 |
| Sierra | 0.93 | 0.86 | 0.93 | 0.77 | 0.92 | 1.22 | 1.31 |
| Type A | 0.89 | 0.79 | 0.92 | 0.72 | 0.94 | 1.26 | **1.41** |
| Type B | 0.95 | 0.97 | 0.81 | 0.81 | 0.84 | 1.18 | 1.37 |
| Type C | **1.04** | 1.00 | 0.88 | 0.83 | 0.86 | 1.19 | **1.17** |
| Type D | 0.94 | 0.85 | 1.04 | 0.79 | 0.97 | 1.16 | 1.20 |
| Type E | 0.95 | 1.06 | 0.82 | 0.82 | 0.81 | 1.11 | 1.35 |

- **Regions look alike**; the Sierra has a slightly stronger weekend.
- **Store types differ clearly.** Type A is very weekend-heavy; type C is almost flat, with Monday above average.
- **Consequence:** the weekday pattern is taken from each store-family's own history, not from one national index.

## 3.3 Pay cycle by region and store type

The day-of-month index, computed per group after removing that group's own weekday pattern, has the same shape everywhere:
- high on days 1–5;
- low before mid-month and before month-end;
- rising again on the last days of the month.

| Day of month | Costa | Sierra | Type A | Type B | Type C | Type D | Type E |
|---|---|---|---|---|---|---|---|
| 1 | 1.25 | 1.23 | 1.24 | 1.33 | 1.24 | 1.17 | 1.33 |
| 15 | 1.00 | 0.97 | 0.97 | 0.96 | 0.98 | 0.99 | 1.03 |
| 26 | 0.93 | 0.91 | 0.92 | 0.88 | 0.91 | 0.94 | 0.90 |
| 31 | 1.11 | 1.07 | 1.08 | 1.12 | 1.10 | 1.04 | 1.16 |

The size of the swing differs a little between groups (day 1 ranges from 1.17 to 1.33), but the shape does not. **Consequence:** one national pay-cycle index is enough.

## 3.4 The earthquake, store by store

Per store: sales on Apr 17–22, 2016, divided by the same weekdays in the 4 weeks before the quake (1.00 = normal).

| | Surge index |
|---|---|
| Average, Costa stores | 1.63 |
| Average, Sierra stores | 1.54 |
| Oriente (1 store) | 1.37 |
| Manabí stores (epicentre province): Manta (53), El Carmen (54) | 1.65, 1.53 |
| Lowest: store 25, Salinas | 0.83 |
| Highest: store 20, Quito | 3.32 |

The surge was **national, not local**. Stores in the highlands rose about as much as coastal stores, and the Manabí stores are not outliers. This points to nationwide relief buying rather than local restocking, which supports one national `quake_surge` dummy.

## 3.5 Growth by region and store type

Like-for-like growth: the last 12 months against the 12 months before, using only the 51 stores open throughout both periods, so new openings do not count as growth.

| Group | Growth |
|---|---|
| Costa | +7.0% |
| Sierra | +6.2% |
| Type A | +8.9% |
| Type B | +4.4% |
| Type C | +6.1% |
| Type D | +4.3% |
| Type E | +10.7% |

Both regions grow at the same pace. The spread by type is wider, but it rests on only 4–18 stores per type. This is one more reason for each store to keep its own level.

## 3.6 Clusters: two weekday shapes

Weekday index per cluster (the retailer's own store grouping), with the number of stores in brackets:

| Cluster | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|---|
| 1 (3) | 0.93 | 0.83 | **1.06** | 0.79 | 1.01 | 1.17 | 1.13 |
| 2 (2) | 0.96 | 0.88 | **1.09** | 0.85 | 0.96 | 1.17 | 1.07 |
| 8 (3) | 0.95 | 0.85 | **1.05** | 0.78 | 0.99 | 1.15 | 1.20 |
| 13 (4) | 0.94 | 0.86 | **1.04** | 0.79 | 0.97 | 1.15 | 1.20 |
| 17 (1) | 0.92 | 0.85 | **1.11** | 0.75 | 1.06 | 1.09 | 1.19 |
| 3 (7) | 1.04 | 1.03 | 0.87 | 0.83 | 0.86 | 1.13 | 1.21 |
| 6 (6) | 0.96 | 0.95 | 0.82 | 0.81 | 0.85 | 1.18 | 1.37 |
| 10 (6) | 0.94 | 1.04 | 0.82 | 0.82 | 0.83 | 1.12 | 1.34 |
| 12 (1) | 1.03 | 1.00 | 0.84 | 0.78 | 0.76 | 1.14 | 1.39 |
| 16 (1) | 0.94 | 1.09 | 0.80 | 0.80 | 0.74 | 1.19 | 1.39 |

The clusters split into a "strong Wednesday" group and a "weak Wednesday, stronger Monday/Tuesday" group. The data does not say why. The conclusion is the same as in 3.2: weekday patterns are store-specific.

## 3.7 Oil

- The oil price crashed in 2014–15, exactly the period of the recording gaps. On the full data, a regression would attribute missing records to oil.
- Both series trend, and 4.5 years contain essentially one oil episode, so any correlation is effectively one data point.
- From 2015-07 the monthly average moves sideways: mean 45.4, range 30.3–53.6 USD. Over a 28-day horizon it is practically constant.
- **Decision:** oil stays in the panel but is not used for forecasting.

## 3.8 Transactions: customers versus basket size

`sales = transactions (receipts) × basket (sales per receipt)`

Splitting a shock into these two parts shows what kind of shock it was. The earthquake, with each value as an index against the same weekday in the 4 pre-quake weeks:

| Date | Sales | Transactions | Basket |
|---|---|---|---|
| Apr 16 | 0.91 | 0.93 | 0.99 |
| Apr 17 | 1.26 | 1.01 | 1.25 |
| Apr 18 | **1.91** | 1.29 | **1.48** |
| Apr 19 | 1.76 | 1.25 | 1.41 |
| Apr 20 | 1.52 | 1.19 | 1.28 |
| Apr 21 | 1.66 | 1.09 | 1.53 |
| Apr 22 | 1.20 | 1.04 | 1.16 |
| May 8 (Mother's Day) | 0.81 | 1.06 | 0.77 |

- **Earthquake:** both parts rose, but mostly the basket. People bought in bulk rather than coming more often.
- **Mother's Day:** the opposite. A normal number of receipts, but baskets 23% smaller.
- Transactions are **not a forecasting input**: they are unknown on future days and determined together with sales.

## 3.9 Promotions

- `onpromotion` is the number of items in the family on promotion that day.
- **Promotions are recorded from 2014-04-01.** Zeros before that date mean "unknown", not "no promotion".

Share of days with any item on promotion, last 12 months:

| Families | Share |
|---|---|
| BEVERAGES, GROCERY I, CLEANING, PERSONAL CARE | 0.97 |
| HOME CARE, DAIRY | 0.96 |
| DELI | 0.93 |
| PRODUCE, BREAD/BAKERY | 0.89 |
| FROZEN FOODS | 0.78 |
| LIQUOR, WINE, BEER | 0.70 |
| MEATS / POULTRY | 0.32 / 0.28 |
| MAGAZINES, BABY CARE, HARDWARE, HOME APPLIANCES, BOOKS | 0.00 |

- For the staples, "on promotion yes/no" carries no information; only the **number** of items on promotion varies.
- Five families never promote, so no promotion effect can be measured for them.
- Promotions are planned by the retailer, so they are not a clean cause of demand.
- **For a 28-day forecast, promotions are only usable if the promotion plan is known 28 days ahead.** The current model does not use them.
