# Freshflow case study: concise version

Run `main.py`. It uses only files inside this folder.

## Story

1. Load `data/train.csv` and `data/stores.csv`.
2. Start modelling in July 2015, after the large recording gaps disappear.
3. Keep observed zeros as demand, but exclude rows before a store or series starts and days when an entire store or family is unrecorded.
4. Baseline: for each store-family, forecast each weekday with the average of the same weekday in the previous four weeks.
5. Calendar model: remove the historical day-of-month effect from those four observations, average them, then apply the target day's effect.
6. Simulate three consecutive 28-day forecasts. Dev 1 and Dev 2 demonstrate robustness; the final window is the untouched test.
7. Evaluate with WAPE, bias, error by forecast week and A/B/C sales-volume segments.

## The three separate uses of 28 days

- `FORECAST_HORIZON_DAYS = 28`: required four-week forecast.
- `RECENT_LEVEL_DAYS = 28`: four recent observations of every weekday.
- Each backtest target is 28 days because it must reproduce the real task.

There is no earthquake model, oil model, clustering, regional seasonal multiplier or long-zero-run rule in this concise version. Those analyses may be interesting, but they are not required to defend the central forecasting result.
