# Store sales forecasting — case study (Freshflow)

Forecasting daily sales from the Kaggle "Store Sales — Time Series Forecasting" data (an Ecuadorian grocery chain): exploration first, then a basic econometric model for one store × family series and a 28-day forecast.

## Quick start (Windows, macOS, Linux)
1. Download the repository (Code → Download ZIP) and unzip. The unzipped folder (it contains this README) is the
   **root**; everything runs from there.
2. Python 3.10+ with: `pip install pandas numpy matplotlib statsmodels pyarrow`
3. In Spyder, set the working directory to the root (console: `%cd C:\path\to\Case_Study_FF-main`, or
   Preferences → Run → "The directory of the file being executed").
4. Run the scripts below in order, cell by cell (`# %%`). The data is included in `data/` (the large
   `train.csv` is stored compressed as `train.csv.gz`; pandas reads it directly). `outputs/` is created by
   `01`/`02` if missing.

## Run order
Run from the root, cell by cell (`# %%`). Data: the 7 Kaggle CSVs in `data/` (train as `train.csv.gz`).

| Step | Script | What it does | Writes |
|---|---|---|---|
| 1 | `01_data_audit.py` | Panel structure, first sales, store-wide zero days, zero shares, outlier rule | `outputs/fixed_aggregates.csv` |
| 2 | `02_build_panel.py` | Merges train/test with stores, oil, holidays, transactions | `outputs/panel.parquet` (needed by 3, 4, 12) |
| 3 | `03_eda.py` | 14 exploration sections, one plot each | `figures/eda/` |
| 4 | `14_store3_grocery.py` | Model: logs → ADF/KPSS → calendar regression → AIC/BIC → SARIMAX → 28- and 90-day forecasts. Change line `STORE, FAMILY = ...` for another series | `figures/model/` |
| – | `16_codex_data_foundations.py` | Codex's single source for the 16 figures in `docs/DATA_FOUNDATIONS.md` (reads raw CSVs only) | `figures/data_foundations/` |
| – | `12_figures_eda.py` | Figures and tables for the EDA deck (run after `02`). Uses `outputs/fixed_stores.csv` and `outputs/series_daily.csv`, which are included (made by `archive/08_eda_unit_root.py` Cell 1) | `presentation/` |

## Explanations (read these)
- `docs/DATA_FOUNDATIONS.md` — what the data is, row by row; zeros, missing dates, holidays, promotions (Codex).
- `docs/EDA.md` — the 14 exploration findings with their plots and what each number means.
- `docs/SLIDE_PLAN.md` — every possible slide (37 + appendix, short version of 16): message, visual, numbers, what to say.
- `14_store3_grocery.py` — the econometrics, explained cell by cell in its comments; printed results in
  `figures/model/store3_GROCERY_I_output.txt`.

## Presentation
- `presentation/02_case_study.pptx` — full case-study deck (47 slides: data foundations, exploration, model, forecast, appendix; speaker notes on every content slide). Rebuild from this folder: `PPTX_SKILL=<pptx skill dir> node presentation/build_02_case_study.js` (reads `figures/` and `presentation/figure_ratios.json`).
- `presentation/01_data_eda.pptx` — EDA deck. Rebuild: run `12_figures_eda.py`, then
  `node presentation/build_01_data_eda.js` from inside `presentation/` (needs `pptxgenjs`; the builder
  references the pptx skill's `apply_theme.js` via `PPTX_SKILL`). Uses `fig_eda_*.png` and `eda_*.csv` in that folder.

## Project record (for collaborating agents)
In `project_log/`: `BRIEF.md` (start here), `COLLABORATION.md` (rules), `PLAN.md` (plan and decisions), `LOG.md`
(every step and review, newest first), `STORY.md` (how the analysis evolved). Paths in these records refer to
the working folder before this layout (the same files, one level deeper).

## Archive
`archive/` holds superseded exploration (40-store aggregates, earlier calendar and ARIMA passes) and, in
`archive/earlier_attempt/`, the first version of this case study (scripts, docs and outputs; large data files
removed); see `archive/README.md`. Nothing there feeds the current results, except the two `outputs/` files that
`12_figures_eda.py` reads.

## Folders
`data/` Kaggle data (included) · `outputs/` derived data (regenerated; two small files kept for `12_figures_eda.py`) · `figures/` all plots (tracked) ·
`docs/` explanations · `presentation/` decks and their build source · `archive/` old work · `project_log/` agent record.
