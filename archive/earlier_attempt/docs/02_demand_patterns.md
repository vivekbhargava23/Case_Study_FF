# 2. Demand patterns: weekly rhythm, pay cycle, special days, seasons

Code: `03_calendar_effects.py`.

Every effect is expressed as an **index**: 1.00 = a normal day, 1.18 = 18% above normal, 0.71 = 29% below normal. Indices are measured on national daily total sales.

## 2.1 What a "normal day" is

`ratio = sales today / average daily sales of the 28 days centred on today`

- **28 days** hold exactly four of each weekday, so the average favours no weekday. Because it moves along with time, it also follows growth.
- **Sample:** from 2015-07-01, so the recording gaps are excluded.
- **Excluded days:** national holidays, the earthquake surge (2016-04-17 to 04-22) and **Jan 1**. On Jan 1 almost every store is closed, so it is treated like Christmas, as no observation.
  - Jan 1 needs explicit handling: in 2017 the Jan 1 holiday was formally transferred to Jan 2, so a holiday filter alone misses it. Left in, its near-zero sales would distort the day-1 index.
- **704 days** remain for the weekday and day-of-month indices.

## 2.2 Weekday index

| Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|
| 0.94 | 0.89 | 0.94 | **0.78** | 0.92 | **1.20** | **1.30** |

Weekend shopping dominates and Thursday is the weakest day. The pattern differs by store type and cluster (`03_regions_and_auxiliary_data.md`, section 3.2), so the forecast takes it from each store-family's own history.

## 2.3 Day-of-month index: the pay cycle

Each day's ratio is first divided by its weekday index, so a month that happens to start on a Sunday does not look like a "day 1 effect".

| Day | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9–14 | 15 | 16 | 17–21 | 22–29 | 30 | 31 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Index | **1.24** | 1.17 | 1.14 | 1.11 | 1.06 | 1.04 | 1.01 | 0.99 | 0.93–0.96 | 0.98 | 1.03 | 0.97–1.02 | **0.91**–0.97 | 0.99 | 1.08 |

The last day of the month averages 1.04.

**Interpretation.** Public-sector wages are paid on the 15th and the last day of the month. The data does not show two one-day spikes.
- Sales start rising on the last days of the month.
- They peak on day 1 (+24%) and fade over days 1–5.
- They sit 5–9% below normal in the days before the next payday (lowest on day 26).
- The 15th itself is flat; only day 16 shows a small rise (+3%).

Spending follows when cash is available, and the month-end pay dominates.

**Consequence:** `post_payday` (days 1–5) captures the effect, while `payday` (15th + last day) is weak. The shape is the same in every region and store type, so a single national pay-cycle index is used.

## 2.4 Holidays and events

For single days the benchmark is local:

`index = sales today / average of (sales 7 days earlier, sales 7 days later)`

| Group | Occurrences | Mean index | Range |
|---|---|---|---|
| Holiday: Día del Trabajo (Labour Day) | 5 | **1.55** | 1.37–1.71 |
| Transfer: Primer día del año (New Year moved) | 1 | 1.54 | – |
| Holiday: Independencia de Cuenca | 4 | 1.47 | 1.10–1.71 |
| Bridge: Día de Difuntos | 1 | 1.27 | – |
| Bridge: Navidad | 1 | 1.23 | – |
| Additional: Navidad (Dec 21–26) | 20 | 1.20 | 0.72–1.38 |
| Transfer: Batalla de Pichincha | 2 | 1.17 | 1.16–1.18 |
| Transfer: Independencia de Guayaquil | 2 | 1.14 | 1.14–1.15 |
| Holiday: Día de Difuntos | 4 | 1.10 | 0.77–1.36 |
| Holiday: Carnaval | 10 | 1.09 | 0.79–1.68 |
| Holiday: Viernes Santo (Good Friday) | 5 | 0.99 | 0.82–1.16 |
| Holiday: Batalla de Pichincha | 3 | 0.98 | 0.81–1.21 |
| Holiday: Primer Grito de Independencia | 3 | 0.93 | 0.86–1.04 |
| Event: Black Friday | 3 | 0.92 | 0.91–0.93 |
| Event: Cyber Monday | 3 | 1.02 | 0.90–1.17 |
| Event: World Cup 2014, Ecuador match days | 1 each | 0.63–0.97 | – |
| **Event: Día de la Madre (Mother's Day)** | 5 | **0.71** | **0.70–0.73** |

**Reading the table:**
- **Days off** (Holiday / Transfer / Bridge) mostly push sales up, because people shop on a free day. The size differs a lot between holidays (Labour Day +55%, Good Friday about 0). With roughly two occurrences per holiday since 2015-07, pooling them into one national dummy is a bias–variance choice.
- **Mother's Day** (a Sunday) is down 27–30% on all five occurrences. It is the most consistent effect in the table and gets its own dummy.
- **Black Friday and Cyber Monday** do nothing for groceries in Ecuador. The World Cup days are 2014 only, outside the sample.

### Christmas run-up

| Day | Dec 21 | Dec 22 | Dec 23 | Dec 24 | Dec 26 |
|---|---|---|---|---|---|
| Index (4 years) | 1.28 | **1.32** | 1.28 | 1.20 | 0.92 |

Dec 21–24 is consistently 20–32% above normal and gets its own dummy, `pre_christmas`. Dec 26 is below normal.

## 2.5 The earthquake (Manabí, Saturday 2016-04-16, evening)

Benchmark: the average of the same weekday in the 4 weeks before the quake. This uses only 2016 data, so the 2015 recording gaps cannot contaminate it.

| Date | Apr 16 | Apr 17 | Apr 18 | Apr 19 | Apr 20 | Apr 21 | Apr 22 | Apr 23 | Apr 24 | Apr 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| Index | 0.91 | 1.26 | **1.91** | 1.76 | 1.52 | 1.66 | 1.20 | 1.08 | 1.03 | 0.97 |

- The quake struck on Saturday evening, so Apr 16 itself is normal.
- **Relief buying lasts six days** (Apr 17–22), peaking at +91%. By Apr 25 sales are back to normal.
- The holidays file flags a 31-day window. A dummy over 31 days would average six surge days with 25 normal ones, so the dummy `quake_surge` covers Apr 17–22 only.
- The rise around May 1–7 (1.06–1.39) is the month-start pay effect plus Labour Day, not the quake. May 8, 2016 (0.81) was Mother's Day.
- The surge was national, and mostly bigger baskets rather than more customers (`03_regions_and_auxiliary_data.md`, sections 3.4 and 3.7).

## 2.6 How many dates identify each dummy

A national dummy is identified by the number of **distinct dates** it covers, not by its row count: on one date every store and family gets the same shock.

| Dummy | Dates, all years | Dates from 2015-07-01 |
|---|---|---|
| hol_national | 54 | 22 |
| hol_local | 109 | 53 |
| pre_christmas | 16 | 8 |
| hol_additional | 22 | 11 |
| mothers_day | 5 | **2** |
| event_other | 20 | 4 |
| workday | 5 | **1** |
| payday | 111 | 51 |
| post_payday | 224 | 104 |
| quake_surge | 6 | 6 |

In the sample, `workday` rests on one date and `mothers_day` on two, so a coefficient for either would be one or two days of noise. `event_other` holds only Black Friday and Cyber Monday, which have no effect.

## 2.7 Annual seasonality

### Which families have a yearly pattern?

Monthly index = a month's average daily sales / the average of the 12 months around it (centred 13-month window, which removes growth). Real-demand rows only, 2015-07 to 2017-07.

**Limit:** each calendar month appears only once or twice, so these values are rough.

| Family | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FROZEN FOODS | 0.78 | 0.76 | 0.72 | 0.73 | 0.75 | 0.57 | 0.73 | 0.67 | 0.68 | 0.71 | 0.81 | **4.10** |
| SCHOOL AND OFFICE SUPPLIES | 0.44 | 0.32 | 0.42 | **1.40** | **1.58** | 0.39 | 0.26 | **2.65** | **3.52** | 0.35 | 0.29 | 0.33 |
| HOME APPLIANCES | 1.29 | 1.40 | 0.74 | 0.69 | 1.63 | 0.79 | 0.62 | 0.93 | 0.70 | 0.30 | 0.33 | 1.11 |
| LIQUOR, WINE, BEER | 0.83 | 1.06 | 0.99 | 0.91 | 0.87 | 0.77 | 1.08 | 0.90 | 0.82 | 0.84 | 0.98 | **1.90** |
| GROCERY II | 0.90 | 0.91 | 0.92 | 1.02 | 1.06 | 0.97 | 0.70 | 0.84 | 0.86 | 0.88 | 0.87 | 1.68 |
| LAWN AND GARDEN | 1.05 | 1.27 | 0.99 | 0.95 | 1.06 | 0.88 | 0.77 | 0.68 | 0.62 | 0.55 | 0.52 | 1.20 |

- Most food staples stay within about ±10% across the year, apart from December (GROCERY I 1.25) and April (the 2016 earthquake month, GROCERY I 1.21).
- FROZEN FOODS and LIQUOR peak strongly in December.
- SCHOOL AND OFFICE SUPPLIES has two peaks, explained by region below.

### School supplies: two school calendars

Ecuador has two school years: the coast starts around April, the highlands around September. Monthly sales of SCHOOL AND OFFICE SUPPLIES relative to the region's average month:

| Month | Costa | Sierra |
|---|---|---|
| 2015-08 / 2015-09 | 0.26 / 0.20 | **3.20 / 3.14** |
| 2016-03 / 04 / 05 | 0.16 / **2.26 / 3.01** | 0.57 / 0.65 / 0.57 |
| 2016-08 / 2016-09 | 0.29 / 0.26 | **3.37 / 4.71** |
| 2017-03 / 04 / 05 | **2.18 / 9.82 / 2.80** | 0.56 / 0.75 / 0.51 |
| 2017-07 | 0.43 | **1.59** (the 2017 Sierra season starts early) |
| Other months | 0.14–0.39 | 0.23–0.52 |

The data shows the two calendars exactly: Costa peaks March–May, Sierra August–September, and both are near zero in between. Seasonality for this family has to be handled per region. A forecast for August built only on June–July misses the Sierra peak.

### Seasonal step into the forecast window: does it repeat?

The question a 28-day forecast faces: compared with the 4 weeks before the forecast starts, how much higher or lower are the next 4 weeks just because of the time of year?

`seasonal step = average daily sales in the 28-day window / average daily sales in the 28 days before`

Shown for the final test window (Jul 19 – Aug 15) in 2015 and 2016. The 2017 values belong to the test period and are not used for any decision.

| Family | 2015 | 2016 |
|---|---|---|
| SCHOOL AND OFFICE SUPPLIES | 3.88 | 2.86 |
| HOME APPLIANCES | 7.13 | 1.07 |
| BABY CARE | 1.68 | 1.00 |
| LAWN AND GARDEN | 1.01 | 1.17 |
| LIQUOR, WINE, BEER | 1.09 | 1.09 |
| GROCERY I | 1.02 | 0.97 |
| BEVERAGES | 0.96 | 1.00 |
| PRODUCE | 0.97 | 0.95 |
| DAIRY | 0.96 | 0.94 |
| BREAD/BAKERY | 0.99 | 0.96 |
| MEATS | 1.00 | 0.97 |
| HOME AND KITCHEN I / II | 0.92 / 0.95 | 0.82 / 0.82 |
| GROCERY II | 1.05 | 0.75 |

- **Food and staples** show a small summer dip that repeats (about 0.95–1.0 both years).
- **School supplies** are far above 1 in both years, a large step that repeats.
- **Some non-food families jump around** (HOME APPLIANCES, BABY CARE, GROCERY II). For them, last year's step is noise.

The forecast uses last year's step per family and region. Whether it helps is tested on the development windows (`04_forecast_and_evaluation.md`).
