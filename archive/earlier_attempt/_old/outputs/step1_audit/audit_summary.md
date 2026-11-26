# Step 1 data and time-series audit

## Scope and source structure

All seven supplied CSV files were read. The training table has 3,000,888 rows, 1,684 supplied dates, 54 stores, 33 families, and 1,782 store-family series. Its observed range is 2013-01-01 through 2017-08-15.

The Cartesian store-family grid contains 1,782 keys. Every **supplied** training date has all 1,782 rows: 0 supplied dates have a different key count, and duplicate date-store-family keys total 0. However, the numeric calendar span contains 1,688 days, so 4 whole calendar dates are absent: 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25. These absent dates are not represented as zero-sales rows.

All series have the same number of supplied observations (1,684 to 1,684; uniform=True) and the same numeric first/last supplied dates. This row completeness is distinct from commercial activity: zeros are observed values, not missing values, and late first-positive dates indicate different selling lifecycles inside the common numeric coverage.

## Commercial activity and suspicious series

The overlapping diagnostic counts are: 53 all-zero; 173 over 90% zero; 53 constant; 67 newly active; 31 recently dormant; 602 intermittent within their active span; 693 continuously active within their active span; 47 large recent/prior level shifts; and 131 extreme-spike flags. These groups intentionally overlap.

- All-zero examples: store 1 / BABY CARE (zero share 100.0%, total 0.0, max 0.0); store 32 / BOOKS (zero share 100.0%, total 0.0, max 0.0); store 33 / BOOKS (zero share 100.0%, total 0.0, max 0.0); store 33 / LADIESWEAR (zero share 100.0%, total 0.0, max 0.0); store 34 / BOOKS (zero share 100.0%, total 0.0, max 0.0); store 35 / BOOKS (zero share 100.0%, total 0.0, max 0.0); store 35 / LADIESWEAR (zero share 100.0%, total 0.0, max 0.0); store 36 / BOOKS (zero share 100.0%, total 0.0, max 0.0).
- Almost-all-zero examples: store 15 / LAWN AND GARDEN (zero share 99.8%, total 15.0, max 7.0); store 19 / LAWN AND GARDEN (zero share 99.8%, total 27.0, max 18.0); store 12 / LAWN AND GARDEN (zero share 99.7%, total 16.0, max 6.0); store 32 / LAWN AND GARDEN (zero share 99.7%, total 9.0, max 3.0); store 22 / LAWN AND GARDEN (zero share 99.6%, total 12.0, max 6.0); store 6 / BABY CARE (zero share 99.6%, total 12.0, max 4.0); store 35 / LAWN AND GARDEN (zero share 99.5%, total 88.0, max 27.0); store 14 / BABY CARE (zero share 99.5%, total 11.0, max 4.0).
- Recently dormant examples: store 40 / SCHOOL AND OFFICE SUPPLIES (zero share 92.3%, total 3,378.0, max 159.0); store 33 / SCHOOL AND OFFICE SUPPLIES (zero share 93.5%, total 1,800.0, max 97.0); store 10 / BABY CARE (zero share 90.2%, total 461.0, max 21.0); store 6 / SCHOOL AND OFFICE SUPPLIES (zero share 88.3%, total 446.0, max 18.0); store 54 / BABY CARE (zero share 90.7%, total 303.0, max 7.0); store 42 / BOOKS (zero share 92.9%, total 303.0, max 10.0); store 23 / SCHOOL AND OFFICE SUPPLIES (zero share 89.0%, total 292.0, max 14.0); store 33 / BABY CARE (zero share 90.7%, total 249.0, max 7.0).
- Large level-shift examples: store 45 / SCHOOL AND OFFICE SUPPLIES (zero share 40.4%, total 27,396.0, max 749.0); store 47 / SCHOOL AND OFFICE SUPPLIES (zero share 41.3%, total 20,888.0, max 1,332.0); store 48 / SCHOOL AND OFFICE SUPPLIES (zero share 41.9%, total 27,275.0, max 1,217.0); store 50 / SCHOOL AND OFFICE SUPPLIES (zero share 43.9%, total 18,947.0, max 754.0); store 49 / SCHOOL AND OFFICE SUPPLIES (zero share 43.7%, total 15,022.0, max 428.0); store 9 / SCHOOL AND OFFICE SUPPLIES (zero share 46.5%, total 10,190.0, max 326.0); store 46 / SCHOOL AND OFFICE SUPPLIES (zero share 41.3%, total 21,786.0, max 738.0); store 14 / BEAUTY (zero share 42.5%, total 2,137.0, max 9.0).
- Extreme-spike examples: store 39 / MEATS (zero share 0.3%, total 404,115.9, max 89,576.4); store 18 / CELEBRATION (zero share 48.0%, total 7,858.0, max 1,783.0); store 53 / LINGERIE (zero share 35.8%, total 8,182.0, max 1,059.0); store 24 / GROCERY II (zero share 7.3%, total 43,237.0, max 2,931.0); store 12 / MEATS (zero share 3.9%, total 246,755.7, max 11,609.6); store 26 / LIQUOR,WINE,BEER (zero share 11.1%, total 56,492.0, max 3,939.0); store 43 / POULTRY (zero share 0.6%, total 285,273.3, max 12,143.2); store 1 / CELEBRATION (zero share 40.7%, total 16,786.0, max 1,306.0).

The robust spike ratio is maximum sales divided by the 95th percentile of **positive** sales, so a zero median does not collapse its denominator. `extreme_spike` requires at least 10 positive days and a ratio of at least 8. `large_level_shift` requires at least 15 positive days in each 90-day window and a recent/prior mean ratio at or beyond 3 or 1/3. A zero prior mean with a positive recent mean is represented as infinity; two zero means produce an undefined ratio. `newly_active` means the first positive sale is in the final 365 calendar days. `recently_dormant` means a historically positive series has no positive sale in the final 90 days. `intermittent` and `continuously_active` use zero shares only between the first and last positive sale (thresholds >=20% and <=1%, respectively), avoiding automatic punishment of pre-opening periods.

Fractional sales occur in 398 series. This may be valid for weighed goods or transformed units rather than a data error. Sparse specialty categories, store openings, assortment changes, holiday closures, promotions, and one-off bulk purchases may likewise produce zeros, lifecycle shifts, or spikes without corruption. The flags identify review candidates; they do not justify deletion or winsorization.

Scale, dispersion, intermittency, recent level, and weekly dependence are strongly heterogeneous. Across series, median total sales are 33,364.0 (10th-90th percentiles 536.4-1,625,508.0); median daily means are 19.81 (0.32-965.27); and median daily standard deviations are 19.87 (0.81-493.43). The median all-period zero share is 30.6%, versus 10th-90th percentiles 0.3%-89.5%. A coefficient of variation is deliberately not reported because zero and tiny means make it unstable. Calendar lag-7 autocorrelation is defined for 1,729 series and has median 0.54 (10th-90th percentiles 0.16-0.84); the 53 undefined cases are retained as missing rather than assigned a value. Among 1,631 series with at least 15 positive days in each recent/prior window, 95 have a recent/prior ratio >=1.5 and 87 have a ratio <=2/3. This window comparison is a level-change proxy, not proof of a persistent trend.

## Date and store patterns

Store lifecycle metadata show 8 stores whose first positive aggregate sales occur more than seven days after the dataset starts: store 20 (2015-02-13); store 21 (2015-07-24); store 22 (2015-10-09); store 29 (2015-03-20); store 36 (2013-05-09); store 42 (2015-08-21); store 52 (2017-04-20); store 53 (2014-05-29). There are 0 stores with no positive aggregate-sales day in the final 90 days. The transaction table lacks a row for 7,448 training store-dates; these include plausible pre-opening or closure periods and are not automatically interpreted as missing.

Date activity uses total sales relative to a centered 13-observation median for the same weekday. A robust z-score is computed from log ratios using median/MAD, and |z| > 6 is flagged. This is a screening rule, not a causal label.

- Unusually low aggregate dates: 2013-01-01 (sales 2,511.6, active series 17, z -52.1); 2017-01-01 (sales 12,082.5, active series 28, z -49.6); 2014-01-01 (sales 8,602.1, active series 50, z -42.4); 2016-01-01 (sales 16,433.4, active series 29, z -40.4); 2015-01-01 (sales 12,773.6, active series 23, z -38.0).
- Unusually high aggregate dates: 2014-12-23 (sales 1,064,978.0, active series 1327, z 7.1); 2014-07-02 (sales 747,430.1, active series 1278, z 6.7); 2016-04-18 (sales 1,345,920.6, active series 1473, z 6.5); 2014-01-02 (sales 801,011.2, active series 1274, z 6.2); 2017-01-02 (sales 1,402,306.4, active series 1540, z 6.1).
- 10 total dates are flagged; 8 share a date with at least one holiday/event record. Coincidence does not establish that the event caused the anomaly.

## Auxiliary-table facts

`table_overview.csv` records dimensions, ranges, missing cells, duplicate rows, and duplicate business keys. `auxiliary_table_findings.csv` records structured checks for store metadata, holidays/events, oil, transactions, test, and sample submission. Notable cautions include 43 explicit missing oil values, 69 holiday/event rows falling on dates with multiple records, and transaction rows that are not calendar-complete by store. Multiple holiday rows can be legitimate locale-specific records; market-calendar gaps in oil can be expected; transaction absence can align with pre-opening or closure periods.

## Potential preprocessing decisions for later review

No preprocessing is applied here. Later decisions may need to address: whether absent whole-calendar dates should remain absent or be explicitly represented; how to model store/family pre-activation periods; whether all-zero or recently dormant series need separate strategies; whether sparse demand needs occurrence/size treatment; how to handle missing oil values; how to encode transferred and locale-specific holidays without row multiplication; whether extreme spikes are retained, capped, or modeled with event information; and whether scale-sensitive models require per-series transformations or normalization. Each decision should be tested rather than inferred from a flag.

## Proposed diagnostic plots for the brainstorming step (not created)

1. Calendar heatmap of active-series share and aggregate sales, annotated with whole-calendar gaps and holidays/events.
2. Store x date heatmap of positive-sales and transaction presence to expose openings, closures, and shared shutdowns.
3. Small multiples for representative all-zero, sparse, newly active, dormant, shifted, spiky, and continuous series, showing raw sales and promotions.
4. Scale-versus-intermittency scatter (log total/mean scale against active-span zero share), sized or colored by volatility and family.
5. Distribution of calendar lag-7 autocorrelation by family and activity group, with undefined cases counted explicitly.

## Open questions for human brainstorming

- Are the absent whole-calendar dates known chain-wide closures, and should future model calendars encode rather than fill them?
- Which all-zero and nearly all-zero combinations are structurally impossible assortments versus possible future demand?
- What business definition should separate store opening, assortment activation, dormancy, and permanent closure?
- Should evaluation include every series equally, or should dormant/impossible combinations receive a distinct forecasting policy?
- Which spike examples correspond to promotions, holidays, stock corrections, unit changes, or legitimate bulk demand?
- Is fractional sales expected for specific families, and are units consistent across the full period?
- How should national, regional, and local holidays be resolved for each store without duplicating dates?
- Is external confirmation available for store openings, relocations, earthquake disruption, and transaction-table gaps?
