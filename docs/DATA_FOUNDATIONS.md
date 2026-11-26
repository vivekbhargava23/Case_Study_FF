# Before forecasting: what the data actually records

The goal is to forecast sales for a **particular product family at a particular store on a particular day**. First, we need to understand what one observation means and which apparent changes in sales come from the way the data is recorded.

## One row is one store, one family, one date

On **2 January 2013**, Store 1 recorded **470.652** sales for BREAD/BAKERY. The decimal is possible because `sales` is a quantity of units recorded by the retailer, and some goods can be sold by weight. It is **not revenue**. The row also says **0 items on promotion** for that family; it does not say the family had no sales.

The same date has another 32 family rows for Store 1. A separate file reports **2,111 transactions** for the *whole store* that day. A transaction is a checkout receipt count, not a count of bread purchases or necessarily of distinct customers.

```text
2 Jan 2013 · Store 1
├─ BREAD/BAKERY → 470.652 recorded sales
├─ MEATS        → its own sales quantity
├─ ...          → 31 other family rows
└─ Store total  → 2,111 transactions, counted once
```

Families may use different physical units. Adding their `sales` values is useful to see broad timing or whether a store recorded any activity, but that sum is not a clean measure of money or a single kind of physical volume. A family-specific forecast avoids that unit-mixing problem.

Fractional quantities are common in MEATS and POULTRY and also occur in BREAD/BAKERY. The decimal in the opening example is therefore a normal feature of this field, not a data error to round away. The chart counts rows with a non-integer quantity; it does not claim that all families use the same physical unit.

![Share of sales rows with non-integer quantities in selected families](../figures/data_foundations/fig_codex_fractional_sales.png)

## What joining the files adds

The sales table is the spine of the analysis. We attach store details, store-day transactions, date-level oil prices, and holidays or events that apply to the store's location. **The grain stays the same:** one row per date, store, and family.

```text
Sales row: date + store + family
   + store details       matched by store
   + transactions        matched by date + store
   + oil                 matched by date
   + holiday or event    matched by date + location
   = one enriched sales row
```

The Store 1 transaction count therefore appears beside all 33 family rows after the join. It must still be counted only once for that store-day. The extra columns give context for exploration; seeing oil prices or an event next to sales does not establish a causal effect.

The forecast will also need future inputs. Calendar dates and weekdays are known ahead of time. Future transactions are absent from the supplied test period, and future realized oil prices would not have been known at the forecast date. Those variables can help us understand history without automatically becoming forecast regressors.

## No row, a store-wide zero, and a family zero are different

Each **observed** training date has a row for every one of the **54 stores × 33 families**. But four Christmas dates, 25 December 2013–2016, have **no rows at all**. That is a calendar gap in the file; we cannot read a zero from a row that does not exist.

![Daily row count around Christmas](../figures/data_foundations/fig_audit_cell1_dates.png)

On **1 January**, rows do exist, but only one or two stores record positive sales. Store 52 offers another concrete example: all its family rows are zero on **19 April 2017**, then **31 families** record sales on **20 April**. We can call the latter its *first positive recorded sale*. We cannot infer its physical opening date from this file.

![Store 52 families with positive sales around its first recorded sale](../figures/data_foundations/fig_zero_late_store.png)

```text
No row for a date       → missing calendar observation
Row, whole store zero   → no positive sales recorded at that store
Row, family zero only   → that family recorded none while the store sold others
```

The distinction matters even for a simple count. A store-family history can look “full of zeros” when its store as a whole recorded no sales on some days. If we count only days on which the store recorded positive sales, many more family histories have no zeros. The underlying sales have not changed; the definition of an eligible day has.

![How the choice of eligible days changes the zero count](../figures/data_foundations/fig_audit_cell3_denominator.png)

A zero could reflect no purchase, an unavailable product, a store-wide interruption, or a recording issue. The sales file alone does not tell us which explanation is right. We describe the observed pattern before deciding how a model should treat it.

### Some zero patterns cover a whole family

Claude’s wider EDA shows that zeros are concentrated in particular families and earlier years. The simple comparison below asks: **on days when a store recorded some sales, did it sell anything in this family?** BREAD/BAKERY is positive throughout; HOME CARE has no positive store-days in 2013, but appears widely later. This makes the early HOME CARE zeros different from an occasional day without a bread purchase. The file does not say whether the change was in assortment, availability, or recording.

![Positive family sales on store-days with any sales](../figures/data_foundations/fig_eda_family_coverage.png)

## Five more histories make the zeros concrete

These are deliberately chosen examples, not estimates of how common each pattern is. Each figure counts **days with any positive recorded sale**, so its bars do not mix kilograms, pieces, and other sales units.

### A whole store can go quiet and then resume

Store 18 recorded no positive sales in **any family from 15 August to 2 December 2016**. Its rows are present throughout that spell; positive sales return afterward. The gray bars show dates with rows, while the colored bars show dates when the store recorded something. This is a store-wide zero spell, not proof of a physical closure. Family sales during that spell should not be read as 110 separate days of weak demand for each family.

![Store 18 dates with rows and dates with sales](../figures/data_foundations/fig_zero_store_pause.png)

### A family can appear late, then disappear for entire months

Store 1 records positive sales in other families during 2013, but its first positive HOME CARE sale is **2 January 2014**. In 2014, HOME CARE has whole months with no positive sale at Store 1 even while the store records other sales. The same zero months occur across the family nationwide, so this is broader than one store’s customers not buying it. We can see the recording pattern; we cannot tell what caused it.

![Store 1 activity and HOME CARE sales days by month](../figures/data_foundations/fig_zero_home_care.png)

### A family can remain zero at one active store

Store 9 records sales in other families, but **BOOKS never has a positive row there** in the training period. The 2017 comparison shows Store 1 does record BOOKS sales. This is an all-zero *store–family* history, not a family that is absent everywhere. The sales file does not tell us whether Store 9 stocked books.

![BOOKS sales days at Stores 1 and 9](../figures/data_foundations/fig_zero_never_books.png)

This example is part of a broader pattern: the store–family histories that **never** record a positive sale are concentrated in just four families, especially BOOKS. We would check these histories before treating a long line of zeros as ordinary daily demand.

![Number of never-positive store histories by family](../figures/data_foundations/fig_codex_never_positive.png)

### First sale does not mean daily sales afterward

Store 1 first records BOOKS sales on **13 October 2016**. The following months contain positive days and zero days; by August 2017 the chart is zero again for the observed half-month. A first positive date marks the start of an observed history, but it does not turn BOOKS into a regular daily series.

![Monthly BOOKS sales days at Store 1](../figures/data_foundations/fig_zero_sparse_books.png)

### Recorded sales can stop for one store–family while the store continues

Store 6 last records positive SCHOOL AND OFFICE SUPPLIES sales on **12 January 2017**. It continues to record sales in other families through the end of the training file, and other stores continue to record sales in school supplies. This points to a store–family-specific change; it does not identify an assortment decision or a true end of demand.

![Store 6 activity and school supplies sales days by month](../figures/data_foundations/fig_zero_stopped_school.png)

## The set of contributing stores changes

A chain-wide line can rise because existing stores sell more **or** because additional stores start recording sales. In this file, eight stores have their first positive recorded sale after the start of 2013. The plot shows the number of stores with any positive sales on each observed date, including the sharp New Year dips.

![Stores recording positive sales by date](../figures/data_foundations/fig_codex_stores_selling.png)

This is why a chain total needs care. Before calling its upward movement “demand growth,” we would hold the contributing stores fixed or examine an individual store-family history. The eventual forecast target remains the store-family row.

## Holidays and events must match the right place and day

A national holiday can apply across stores; a regional one applies to its state; a local one to its city. We attach these records using the store's location. A holiday label is context, not proof that the store closed.

Moved holidays need their actual observed date. For example, the national holiday marked as transferred from **10 August 2017** has its `Transfer` record on **11 August**. Counting both as days off would duplicate the occasion. Different records can also overlap: on **21 April 2016**, a local Riobamba holiday and a national earthquake-related event appear on the same date. The local record applies only to Riobamba stores. The chart makes the join rule concrete: the national record has all stores in its geographic scope; the Riobamba local record has only that city’s store. These are **applicable stores**, not stores shown to have closed or changed sales.

![Stores in the scope of a national and a local calendar record](../figures/data_foundations/fig_codex_holiday_scope.png)

The **16 April 2016 earthquake** is another event worth marking before summarizing ordinary days. Transactions across the same reporting stores rise afterward in the plot. Weekdays also differ, so the picture identifies an unusual period to investigate; it does not isolate the earthquake’s effect.

![Recorded transactions around the April 2016 earthquake](../figures/data_foundations/fig_eda_event_transactions.png)

## Promotion counts also need a coverage check

The `onpromotion` field counts promoted items for a store-family-day. Claude’s EDA shows that **no rows report a positive promotion count in 2013**, while positive counts become increasingly common later. A zero in that early period cannot safely be read as proof that no promotion took place; we do not know whether promotions were being recorded in the same way. Nor do we assume the future promotion schedule is known when making a forecast.

![Share of sales rows with a positive promotion count by year](../figures/data_foundations/fig_eda_promotion_coverage.png)

## A first repeating pattern in one store–family history

Store 1 BREAD/BAKERY—the family in our opening row—has a clear difference between weekdays in the observed history. This is a simple average for each of the seven days, with no adjustment for trend, promotions, or special dates. It tells us to inspect calendar patterns in a chosen series before building a forecast; it does not explain why the days differ.

![Average Store 1 BREAD/BAKERY sales by weekday](../figures/data_foundations/fig_eda_store1_bread_weekday.png)

## What this leaves us ready to explore

We now know the observation we will forecast, what each auxiliary file contributes, and why a missing date and different zero histories cannot be treated alike. Some stores first record sales late or pause; some families appear late, remain intermittent, never sell at one store, or stop recording there. We have also seen that promotion recording and the number of contributing stores change over time. Calendar records require geographic and date matching. These checks tell us which histories need special care before a straightforward daily forecast.

## Where the figures come from

All figures in this guide are generated from the supplied CSV files by **`16_codex_data_foundations.py`**, the single Codex figure script. Run it from the repository root with `python 16_codex_data_foundations.py`. Each `# %%` cell saves its figure in `figures/data_foundations/`.

| Guide topic | Script cells |
|---|---|
| Missing date, zero denominator, transactions, weekday example | 1–4 |
| Family and promotion coverage | 5–6 |
| The six concrete zero histories | 8–13 |
| Store participation, decimals, never-positive histories, holiday scope | 14–17 |

Cell 7 prepares the store-day counts used by the later examples. The figures describe recorded data; any explanation of *why* a pattern happened needs further evidence.
