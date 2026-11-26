# Freshflow demand forecasting case study

This compact case study uses the public Kaggle **Store Sales — Time Series Forecasting** data. The brief is to explore demand, forecast the next four weeks, and explain forecast quality and business meaning within a candidate time budget of under three hours. The analysis therefore favors transparent seasonal benchmarks and realistic validation over model complexity.

## Approach

The forecasting unit is store × product family (1,782 daily series). Because Kaggle's test set covers only 16 days, model assessment uses three historical 28-day rolling-origin windows. The first two are development windows; 2017-07-19 through 2017-08-15 is held out as the final test.

Three origin-safe candidates are compared:

- the previous 28-day block;
- the last observed week repeated four times;
- the mean of the previous four matching weekdays.

Every forecast uses only sales available at its origin. Future transactions are unavailable and are not used. Target-date promotions would be defensible only if schedules were genuinely known in advance; these baselines do not use them.

## Reproduce

Place the Kaggle CSVs described in `data/README.md` in `data/`, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

The run writes five figures to `outputs/figures/` and audit, EDA, and evaluation tables to `outputs/tables/`. Core implementation is in `src/`; `notebooks/freshflow_case_study.ipynb` is a concise communication layer that reads the generated outputs rather than duplicating the pipeline.

## Metrics

- **WAPE** = sum of absolute errors / sum of actual sales. It measures aggregate error relative to aggregate recorded sales, not average per-item accuracy, and is dominated by high-volume families.
- **Signed aggregate percentage bias** = sum(forecast − actual) / sum(actual). Positive values mean overforecasting; negative values mean underforecasting.
- **RMSLE** is the root mean squared error after `log1p`; it gives relatively more attention to proportional errors and connects to the Kaggle metric.

Overforecasting can translate into excess inventory, working capital, and waste; underforecasting can translate into stockouts and lost sales. Costs are not estimated here.

## Main result

The four-week matching-weekday mean is strongest in both development windows (15.71% and 14.16% WAPE) and on the untouched final test (16.51% WAPE, +1.56% bias, 0.510 RMSLE). Final-test WAPE increases from 13.51% in week 1 to 22.34% in week 4. Performance is much weaker for low-volume and intermittent series, so the aggregate result should not be read as uniform item-level reliability.

## Limitations

- Observed sales may be censored by stockouts, so they need not equal unconstrained demand.
- Historical openings and other structural changes make older data less comparable.
- Raw promoted/non-promoted sales comparisons are associative and confounded, not causal uplift estimates.
- The models do not know future holidays, transactions, availability, or promotion schedules.
- WAPE can hide poor results for low-volume and zero-heavy series; grouped diagnostics are essential.
- Three windows are credible for a time-boxed exercise, not exhaustive stability evidence.

## Spyder 5.1.5

The installed Spyder application requires `spyder-kernels==2.1.1`. The repository launcher keeps its settings isolated under ignored `.local/spyder-config`, selects `.venv/bin/python`, and opens this directory:

```bash
./open_spyder.command
```

This old kernel requires `jupyter-client<7`, which conflicts with current JupyterLab. The environment is intentionally configured for Spyder; use a separate environment if modern JupyterLab is also needed.
