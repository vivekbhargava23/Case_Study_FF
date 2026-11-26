# archive/

Earlier exploration, kept for the record (see project_log/LOG.md and STORY.md). Not part of the current pipeline.

- 02_series_selection.py, 03_context_panel.py … 07_calendar_validation.py — Codex's exploratory checks on
  the 40-store aggregates (ratios, calendar projections, month-start validation).
- 08_eda_unit_root.py … 11_backtest.py — Claude's econometric pass on the 40-store aggregates
  (ADF/KPSS, calendar regression, SARIMAX, rolling backtest). Replaced by 14_store3_grocery.py on one real
  store × family series.

Note: 12_figures_eda.py cells 5–6 still read outputs/series_daily.csv and outputs/fixed_stores.csv, which
08_eda_unit_root.py wrote. Run archive/08_eda_unit_root.py cell 1 from the repository root if those
files are missing.

## earlier_attempt/
The first version of this case study, made before the current analysis: root scripts 01–06 and common.py,
`case_study/`, `case_study_core_codex/`, its `docs/`, `_old/` and its README. Large data files (train.csv,
panel.pkl, train.csv.gz) and raw Kaggle CSVs are not included. Kept for reference only.
