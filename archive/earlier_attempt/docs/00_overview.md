# Freshflow case study: demand forecasting on store sales

> **Note:** these documents describe an earlier variant of the analysis. The final version is in `case_study/` (README.md). Differences: median-based, clipped day-of-month index; seasonal step not selected (dev mean WAPE 12.632 vs 12.626); selected model test WAPE 14.93% (here: 14.42%).

## The brief

1. **Exploratory data analysis**, with a short presentation of the findings.
2. **Forecast** demand (units sold) for the next 4 weeks. Model complexity is not the focus; reasoning is.
3. **Model quality**: assess the forecast, explain what the error means for the business, and show where the model reaches its limits.

Data: Kaggle "Store Sales – Time Series Forecasting" (an Ecuadorian grocery chain). 54 stores × 33 product families, daily, 2013-01-01 to 2017-08-15, plus store metadata, holidays, oil price and transactions.

## The case in five sentences

1. **The raw data contains artefacts.** About four in five zeros are not demand but missing data, and whole product families were not recorded until mid-2015. The data is cleaned and the analysis uses 2015-07-01 onwards.
2. **Demand = normal level × weekly rhythm × pay cycle × special days × season.** Each effect is measured as an index (1.00 = a normal day).
3. **The weekly rhythm differs by store** (type A stores are weekend-heavy, type C stores flat), so it is taken from each store-family's own history.
4. **The pay cycle and the main holidays are national** (same shape in every region and store type), so they are estimated once and applied everywhere. Seasonality differs by family and, for school supplies, by region.
5. **Tested on realistic 28-day forecasts**, adding the calendar knowledge to a plain seasonal baseline lowers the error on the untouched test window from 16.5% to 14.4% WAPE. Bias drops to about zero. The remaining failures are structural changes (the 2017 school season) and tiny intermittent families.

## Documents

| File | Content |
|---|---|
| `01_data_and_preprocessing.md` | Raw files, checks, the complete daily grid, joins, holiday matching, zero classification, sample choice |
| `02_demand_patterns.md` | Weekday, pay cycle, holidays, earthquake, annual seasonality, school calendars, seasonal step |
| `03_regions_and_auxiliary_data.md` | Where demand is concentrated; regions, store types, clusters; oil, transactions, promotions |
| `04_forecast_and_evaluation.md` | Model, backtest design, results, failure points, business meaning, limitations, open items |

## Code

Straight-line scripts in `#%%` cells, meant to be run cell by cell (Spyder).

| Script | Purpose |
|---|---|
| `common.py` | Paths, sample start, shock dates, region mapping, one plotting helper for shock markers |
| `01_build_panel.py` | Raw files → one clean panel (`outputs/panel.pkl`) |
| `02_zeros_and_sample.py` | Which zeros are demand; why the sample starts 2015-07 |
| `03_calendar_effects.py` | Weekday, pay cycle, holidays, earthquake, annual seasonality |
| `04_regions_and_store_types.py` | Concentration; regional, store-type and cluster patterns |
| `05_auxiliary_data.py` | Oil, transactions, promotions |
| `06_forecast_and_evaluation.py` | 28-day backtests, model comparison, error analysis, the final 28-day forecast |

`01_build_panel.py` has to run once first; the other scripts start from the saved panel.

## Headline numbers

| | Value |
|---|---|
| Panel | 3,008,016 rows (54 stores × 33 families × 1,688 days) |
| Zeros that are demand | 18.6% of all zeros (5.9% of rows) |
| Usable rows from 2015-07-01 | 1,231,078 (88.9% of rows in that period) |
| Top 3 families' share of sales (last 12 months) | 66.9% (GROCERY I, BEVERAGES, PRODUCE) |
| Pay-cycle peak | day 1 of the month, index 1.24 |
| Test WAPE, baseline → final model | 16.5% → 14.4% |
| Test bias, final model | −0.3% |

## Status

Done: data preparation, exploratory analysis, model, backtests, error analysis, and the 28-day forecast after the data ends (2017-08-16 to 2017-09-12, `outputs/forecast_next_28_days.csv`).
Open: the presentation and an update of the README.
