# Demand forecasting case study – store sales

**Task:** exploratory analysis, 28-day demand forecast, and forecast quality assessment.

**Data:** Kaggle "Store Sales – Time Series Forecasting" (an Ecuadorian grocery chain).
- Daily sales, 54 stores × 33 product families, 2013-01-01 to 2017-08-15.
- `stores.csv`, `holidays_events.csv`.

**Scope:** time-boxed. The model is a seasonal naive baseline with multiplicative calendar adjustments; each component is tested separately.

## Files

| File | Content | Steps |
|---|---|---|
| `build_data.py` | Data audit; daily panel with covariates (`output/panel.pkl`) | 1 |
| `explore.py` | Exploratory analysis | 2, 3, 4, 7, 8, 9 |
| `forecast.py` | Validation, benchmarks, model selection, error analysis, forecast (`output/forecast_next_28_days.csv`) | 5, 6, 11, 12, 13, 14 |

Run in this order: `build_data.py` → `explore.py` → `forecast.py`. Input: the Kaggle CSV files in `../data`. Cells (`#%%`) are named after the steps below.

---

## Step 0 – Framing

| Item | Definition |
|---|---|
| Unit | Daily unit sales per store × family (1,782 series) |
| Horizon | 28 days after the last observed date |
| Use | Replenishment |
| Evaluation criteria | WAPE (error size), bias (error direction), both by forecast week and segment |

## Step 1 – Data audit (`build_data.py`, 1.1–1.6)

| Check | Result |
|---|---|
| Period | 1,688 days |
| Rows per date | 1,782 on every date |
| Duplicate keys / negative sales | 0 / 0 |
| Missing dates | 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25 |
| Complete grid | 3,008,016 rows; 7,128 Christmas rows with sales = NaN |
| Holiday locations without a matching store | 0 |

- Holidays are mapped to stores: national → all stores; regional → stores in the province; local → stores in the city.
- Rows with `transferred = True` are dropped; the matching `Transfer` row carries the day off.

## Step 2 – National daily sales (`explore.py`, Step 2)

| Feature | Detail |
|---|---|
| Weekly cycle | Visible throughout |
| Level shifts | 2014-01 to 2015-06 |
| Earthquake | Spike after 2016-04-16 |
| Closures | Jan 1 each year |

## Step 3 – Zero types (`explore.py`, Step 3)

| Type | Rule | Share of rows |
|---|---|---|
| positive | sales > 0 | 68.54% |
| family_not_recorded | no store sold the family that day | 11.05% |
| observed_zero | none of the other rules apply | 8.27% |
| store_not_open | before the store's first sale | 7.13% |
| never_sells | series total = 0 | 2.97% |
| pre_launch | before the series' first sale | 1.16% |
| store_closed | the store sold nothing that day | 0.64% |
| missing_day | Christmas | 0.24% |

**Result**
- `family_not_recorded` is concentrated before 2015-07 and matches the level shifts in Step 2.
- Zeros that are demand (`observed_zero`): 26.3% of all zeros.
- Usable rows from 2015-07-01: 92.2%.

**Decision**
- Estimation sample: 2015-07-01 onwards, demand rows only (positive and `observed_zero`).
- Evaluation uses all actuals.

## Step 4 – Weekday index (`explore.py`, Step 4)

Index = sales / centred 28-day average, mean by weekday. Sample from 2015-07-01; national holidays, Jan 1 and 2016-04-17 to 04-22 excluded.

| | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|---|
| National | 0.94 | 0.88 | 0.93 | 0.78 | 0.92 | 1.20 | 1.30 |
| Type A | 0.89 | 0.79 | 0.92 | 0.72 | 0.94 | 1.26 | 1.41 |
| Type B | 0.95 | 0.97 | 0.81 | 0.81 | 0.84 | 1.18 | 1.37 |
| Type C | 1.04 | 1.00 | 0.88 | 0.83 | 0.86 | 1.19 | 1.17 |
| Type D | 0.94 | 0.85 | 1.04 | 0.79 | 0.97 | 1.16 | 1.20 |
| Type E | 0.95 | 1.06 | 0.82 | 0.82 | 0.81 | 1.11 | 1.35 |

**Decision:** the weekday pattern comes from each store-family's own last 4 weeks.

## Step 5 – Validation design and metrics (`forecast.py`, Step 5)

Rolling origin: each window is forecast with data before its start date only.

| Window | Forecast period | Use |
|---|---|---|
| dev1 | 2017-05-24 – 2017-06-20 | method comparison, component selection |
| dev2 | 2017-06-21 – 2017-07-18 | method comparison, component selection |
| test | 2017-07-19 – 2017-08-15 | evaluated once, after selection |
| final | 2017-08-16 – 2017-09-12 | forecast (no actuals) |

**Metrics**

| Metric | Definition | Reason |
|---|---|---|
| WAPE | Σ\|forecast − actual\| / Σ actual | Defined with zero actuals; volume-weighted |
| Bias | Σ(forecast − actual) / Σ actual | Error direction: > 0 over-forecast, < 0 under-forecast |

**Not used**
- MAPE: undefined for zero actuals.
- RMSE: scale-dependent.
- RMSLE: not in units of stock.

Results are reported by window, forecast week, family and volume class.

## Step 6 – Benchmarks (`forecast.py`, Step 6)

| Method (WAPE %) | dev1 | dev2 | test |
|---|---|---|---|
| Mean of last 28 days | 23.32 | 24.89 | 22.01 |
| Same weekday, last week | 16.75 | 17.32 | 17.24 |
| **Mean of last 4 same weekdays** | **15.71** | **14.16** | **16.51** |

**Decision:** the mean of the last 4 same weekdays is the baseline.

## Step 7 – Day-of-month index (`explore.py`, Step 7)

National weekday-adjusted ratio, mean by day of month.

| Day | 1 | 2 | 3 | 4 | 5 | 9–14 | 15 | 16 | 26 | 31 |
|---|---|---|---|---|---|---|---|---|---|---|
| Index | 1.24 | 1.17 | 1.14 | 1.11 | 1.06 | 0.93–0.96 | 0.98 | 1.03 | 0.91 | 1.08 |

**Result**
- Wage dates (data description): the 15th and the last day of the month.
- Peak on day 1; below 1.00 on days 8–15, 18–19 and 21–30.
- Same shape in all regions and store types (`../04_regions_and_store_types.py`).

**Decision:** national day-of-month index as covariate. In the model: medians, clipped to [0.80, 1.25].

## Step 8 – Special days (`explore.py`, Step 8)

Index = sales on the day / mean of the same weekday 7 days before and after, all years.

| Day | Index |
|---|---|
| National days off (mean) | 1.16 |
| Labour Day | 1.55 |
| Good Friday | 0.99 |
| Dec 21–24 | 1.27 |
| Mother's Day | 0.71 (0.70–0.73 in all 5 years) |

**Distinct dates from 2015-07:**

| Dummy | Dates |
|---|---|
| National days off | 22 |
| Local holidays | 53 |
| Dec 21–24 | 8 |
| Mother's Day | 2 |

**Decision:** pooled indices for national days off and for local holidays; separate indices for Dec 21–24 and Mother's Day.

## Step 9 – Seasonality (`explore.py`, Step 9)

**School and office supplies** (monthly sales / the region's average month)
- Costa (coast): peaks March–May.
- Sierra (highlands): peaks August–September.

**Seasonal step** = mean daily sales 19 Jul – 15 Aug / mean daily sales of the 28 days before:

| Family | 2015 | 2016 |
|---|---|---|
| GROCERY I | 1.02 | 0.97 |
| BEVERAGES | 0.96 | 1.00 |
| PRODUCE | 0.97 | 0.95 |
| DAIRY | 0.96 | 0.94 |
| SCHOOL AND OFFICE SUPPLIES | 3.88 | 2.86 |
| HOME APPLIANCES | 7.13 | 1.07 |

**Decision:** a seasonal step per family × region (same window, one year earlier) is tested in Step 11.

## Step 10 – Candidate covariates

| Candidate | Known for future dates | Used | Basis |
|---|---|---|---|
| Weekday pattern (own history) | Yes | Yes | Step 4 |
| Day-of-month index | Yes | Yes | Step 7 |
| Holidays: national, local, Dec 21–24, Mother's Day | Yes (calendar) | Yes | Step 8 |
| Seasonal step | Yes (history) | Tested, not selected | Steps 9, 11 |
| Earthquake 2016-04-17 to 04-22 | No (past event) | Excluded from index estimation | Step 2 |
| Promotions | 16 of 28 days (Kaggle test file) | No | Plan not available for the full horizon; set by the retailer |
| Oil price | No | No | 2014–15 decline coincides with recording gaps; monthly range 30–54 USD since 2015-07 |
| Transactions | No | No | Observed only after the day |

## Step 11 – Model selection (`forecast.py`, Step 11)

```
forecast(i, t) = L(i, weekday(t)) × P(day_of_month(t)) × H(store, t)
L(i, k) = mean over the last 4 days with weekday k of [ sales / (P × H) ]   (demand rows only)
```

| Term | Definition |
|---|---|
| P | Day-of-month index. National, from 2015-07-01 to the day before the start. Medians, clipped to [0.80, 1.25]. |
| H | Holiday index. Sales / mean of the same weekday ±7 days. National, Dec 21–24 and Mother's Day from national totals; local from store totals. 1 on other days. |
| Missing history | No demand rows in the last 28 days → forecast 0 |

**Selection rule** (fixed before the test window is read): add components in order; keep a component only if it lowers the mean WAPE of dev1 and dev2.

| Model (WAPE %) | dev1 | dev2 | dev mean | test | test bias |
|---|---|---|---|---|---|
| Baseline | 15.71 | 14.16 | 14.935 | 16.51 | +1.56% |
| + day-of-month index | 13.87 | 12.39 | 13.130 | 14.77 | +1.04% |
| **+ holiday index (selected)** | 13.20 | 12.05 | **12.626** | **14.93** | **+1.66%** |
| + seasonal step | 13.64 | 11.62 | 12.632 | 14.31 | −0.51% |

- The seasonal step does not lower the dev mean (12.632 > 12.626) and is not selected.
- Its test value is reported but not used for selection.

**Model class:** multiplicative calendar adjustment of a seasonal naive forecast. ARIMA was not used:
- the ARMA component decays within days, while the horizon is 28 days;
- 1,782 series with zero runs make series-by-series fitting unstable;
- only 2 years of clean data are available for annual seasonality.

## Step 12 – Error analysis, test window (`forecast.py`, Step 12)

**By forecast week (WAPE %)**

| Week | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Baseline | 13.51 | 15.20 | 15.50 | 22.34 |
| Model | 11.63 | 13.53 | 15.50 | 19.41 |

Week 4 = 9–15 Aug (day-of-month index 0.93–0.98). The baseline history (21 Jun – 18 Jul) contains 1–5 Jul (index 1.06–1.24).

**By volume class** (sales in the 28 days before the test start)

| Class | Series | Share of sales | WAPE baseline | WAPE model |
|---|---|---|---|---|
| A (top 80%) | 232 | 79.7% | 15.5 | 13.8 |
| B (next 15%) | 293 | 14.9% | 16.9 | 15.6 |
| C (last 5%) | 1,147 | 5.4% | 29.9 | 29.4 |

**By family**

| Family | Share of sales | WAPE baseline | WAPE model | Bias model |
|---|---|---|---|---|
| GROCERY I | 29.5% | 14.1 | 11.6 | +0.2% |
| BEVERAGES | 22.8% | 17.2 | 16.0 | −0.2% |
| PRODUCE | 14.8% | 11.2 | 10.3 | +5.3% |
| CLEANING | 8.3% | 27.2 | 25.6 | +2.6% |
| DAIRY | 5.4% | 14.2 | 12.6 | +8.2% |
| BREAD/BAKERY | 3.4% | 14.0 | 13.0 | +5.1% |
| POULTRY | 2.5% | 14.2 | 13.4 | +4.3% |
| SCHOOL AND OFFICE SUPPLIES | 0.2% | 98.5 | 98.5 | −96.4% |

- **Positive bias in DAIRY, PRODUCE, BREAD/BAKERY and POULTRY** coincides with seasonal steps below 1 in 2015 and 2016 (Step 9: DAIRY 0.96 / 0.94, PRODUCE 0.97 / 0.95). These steps are not in the selected model.
- **SCHOOL AND OFFICE SUPPLIES, Sierra:** 56,693 units in the test window vs 4,782 in the same window of 2016.
- **Largest WAPE:** BOOKS 336.0, HOME APPLIANCES 242.5, BABY CARE 161.9, all with a sales share below 0.05%.

## Step 13 – 28-day forecast (`forecast.py`, Step 13)

- **Period:** 2017-08-16 to 2017-09-12.
- **Output:** `output/forecast_next_28_days.csv` (date, store, family, forecast; 49,896 rows).
- **Inputs:** weekday, day of month and holidays only. One holiday in the period: Ambato (local), 2017-08-24, stores 23 and 50.
- **Kaggle test file:** 16 days, no sales column; not used.

**80% band, national daily total.** Empirical prediction interval:
- for each of the 84 backtest days, the ratio actual / forecast of the national total;
- grouped by forecast week (21 days each);
- band = forecast × [10th, 90th percentile].

| Week | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Band (actual / forecast) | 0.94–1.02 | 0.94–1.08 | 0.93–1.04 | 0.84–1.03 |

**Forecast vs last 28 days**
- Ratio 1.00 for the six largest families.
- SCHOOL AND OFFICE SUPPLIES: 0.98. In 2016, Sierra monthly index September 4.71 vs August 3.37.

## Step 14 – Business evaluation (`forecast.py`, Step 14)

**Asymmetric error weighting, test window.** Weighted error = w_under × under-forecast units + w_over × over-forecast units, mean per cell. The weights are scenarios, not cost estimates.

| Weights (under : over) | Baseline | Model | Model vs baseline |
|---|---|---|---|
| 3 : 1 | 147.73 | 132.46 | −10.3% |
| 1 : 1 | 77.54 | 70.12 | −9.6% |
| 1 : 3 | 162.42 | 148.04 | −8.9% |

**Summary**
- **Expected error:** WAPE 14.9% overall; 11.6% in week 1 and 19.4% in week 4; 13.8% for class A series (79.7% of sales).
- **Direction:** +1.7% bias overall; up to +8.2% for fresh families (DAIRY), i.e. over-forecast.
- **Scenarios:** the model is better than the baseline under all three weightings; the gain is smallest when over-forecasting is weighted higher.
- **Low reliability:**
  - class C series: WAPE 29.4%;
  - intermittent families: WAPE above 150%;
  - SCHOOL AND OFFICE SUPPLIES: bias −96.4%.

**Limitations**
- Recorded sales are censored by stockouts.
- Two clean years for seasonality.
- National holidays pooled into one index.
- Promotions not used.
- Backtest windows cover May–August only.
- The zero classification uses first-sale dates from the full period.
- The 80% band rests on 21 days per forecast week and covers the national total only.

**Next steps**
1. Apply the seasonal step only to families with a consistent step in previous years (Step 12: fresh-family bias).
2. Add promotions if the plan covers the full horizon.
3. Two-part model for intermittent families: P(sale) × size given a sale.
4. Prediction intervals per series.
5. Gradient-boosting challenger with forecast-date snapshots, on the same windows and metrics.

Extended analysis (earlier variant: mean-based day-of-month index, seasonal step selected, test WAPE 14.42%): `../01_build_panel.py` – `../06_forecast_and_evaluation.py`, `../docs/`.
