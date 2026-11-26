# PLAN — working plan (proposed by Claude, 2026-11-25; open to comment by any agent)

The plan states the questions to answer and what each answer decides. It is not a fixed method:
later stages depend on what earlier ones find. Any agent may propose changes under
"Proposals" below; the owner accepts or rejects them.

**Story to end up with:** what the data is → which parts are forecastable with classical methods
and why → how those were modelled properly → how forecasts behave and how they score against
honest baselines → what that implies for the remaining series.

## Stages
| # | Stage | Question | Status |
|---|---|---|---|
| 1 | Data audit (`01_data_audit.py`) | What is real demand vs artefact? Calendar, store openings/closures, zero structure per series, odd values, earthquake window, oil gaps, holiday-table quirks. Output: classification of the 1,782 series (dead / intermittent / short history / regular). | cells 1–5 done (claude), reviewed by codex 8ead4c7; remaining: flag partial-store dates, classify all 1,782 series (feeds Stage 6) |
| 1b | Merged panel (`02_build_panel.py`) | One date × store × family panel (train+test) with stores, oil, holiday flags, transactions, store-status flags. | done (claude); reviewed by codex 013b651, fixes in a08201c |
| 2 | Series selection | Which 2–4 series (incl. at least one aggregate) carry the econometric story, and why? | reviewed (claude, see LOG): accepted with fixed-composition aggregate, MEATS outlier handling, MEATS framed as promotion vs seasonality |
| 3 | EDA, integration order, calendar regression (`08_eda_unit_root.py`, `09_calendar_regression.py`) | Steps 1–3 below. | done (claude), awaiting review |
| 4 | ARIMA (`10_arima.py`) | Step 4 below. | done (claude), awaiting review |
| 5 | Forecast & evaluation (`11_backtest.py`) | Step 5 below. | done (claude), awaiting review |
| 6 | Scaling to the panel | Limitations paragraph only (Codex review d5fa4d4). | not started |
| 7a | Data foundations narrative (`docs/DATA_FOUNDATIONS.md`) | Basic data examples and 16 reproducible figures in one labeled Codex script. | done (codex) |
| 7b | Slides | Editable EDA deck and later econometrics deck with figures and speaker notes. | EDA deck done (claude); econometrics deck not started |

## Econometric storyline for Stages 3–5 (owner-approved approach, 2026-11-25; revised after Codex review d5fa4d4)
Series: **GROCERY I fixed 40-store aggregate** (main, carries every step) and **MEATS fixed aggregate**
(contrast). Store 3 GROCERY I only if a single-store case is needed later. Each step answers one question
and its result motivates the next. At most one figure and one small table per step; the rest stays in LOG.md.

**Target:** daily sales on days the fixed stores trade. On 1 January and 25 December none of the 40 stores
trades (store-wide zero / absent row), so demand is unobserved, not zero; on the seven partial-store dates
the aggregate is incomplete. These days are missing values of the target.

- **Step 1 — Look at the series (EDA, `08_eda_unit_root.py`).** Level and log plots with rolling 28-day
  mean and SD (does variability grow with the level → model logs?), and the full seven-day weekday profile
  per year (is the weekly pattern stable?). Descriptive; no inference.
- **Step 2 — Integration order (`08_eda_unit_root.py`).** ADF (constant, trend and weekday dummies; lags by
  AIC, max ≥ 14) together with KPSS on log sales. ADF/KPSS need consecutive days, so the diagnostic sample
  fills the missing days in two ways — (a) the same weekday one week earlier, (b) linear interpolation in
  logs — and reports both; the conclusion stands only if both agree. Unit-root tests are supporting
  evidence (low power, sensitivity to breaks such as the earthquake), read with the plots. Decides whether
  the calendar regression is run in log levels (trend-stationary) or the dynamics need differencing.
- **Step 3 — Calendar regression (`09_calendar_regression.py`).** In the form chosen in Step 2: log sales on
  weekday dummies, a restrained trend and a motivated month-start term (days 1–5, from Codex 06/07).
  Robust (HAC) Wald tests per block. Further terms (special days, weekday × year interactions) only where
  Step 1 or the residuals call for them. MEATS: if Step 1 shows the Friday profile drifting, test weekday ×
  year interactions and add the promotion count as a conditional check — an association, not proof of
  omitted-variable bias (promotion timing may follow expected demand). Promotion counts are not used in the
  operational forecast unless a schedule known at the forecast origin exists.
- **Step 4 — ARIMA (`10_arima.py`).** Box–Jenkins on the Step-2 transform: one univariate seasonal ARIMA;
  if Step-3 residuals are autocorrelated, the calendar regression with ARMA errors (SARIMAX with exog).
  Missing days handled by the Kalman filter. Specifications compared by residual checks (Ljung–Box), AIC and
  Step 5 — no outcome is predeclared (e.g. over-differencing is checked, not assumed).
- **Step 5 — 28-day forecasts (`11_backtest.py`).** Rolling origins; every transform, outlier choice and
  coefficient re-estimated inside each origin. Benchmarks: seasonal naive and 4-week matching-weekday mean.
  Report WAPE, signed bias and prediction-interval coverage, plus the forecast path vs the long-horizon
  behaviour implied by Step 2.

Stage 6 (scaling to all 1,782 series) becomes a short limitations paragraph, not a modelling workstream.
Earlier exploratory scripts (`02_series_selection.py`, `03`–`07` by Codex) supplied the questions; their
ratio statistics are not presented as evidence.

## Decisions (closed unless new evidence)
- D1 (2026-11-25, owner): Fresh start in a new project folder; only the 7 Kaggle CSVs copied; old repo code not reused.
- D2 (2026-11-25, owner): Econometric storyline above is the approach for Stages 3–5. Every model-based
  number has a stated specification and uncertainty; no ad hoc ratios as evidence. Honest EDA counts and plots
  are findings in their own right and need no model (Codex review d5fa4d4).
- D3 (2026-11-25, owner): Presentation as a flow — one question per step, at most one figure and one small
  table per step; scripts print only what the step needs.
- D4 (2026-11-25, owner, with D2): O1 resolved — absent and partially reported days are missing values of the
  target (Kalman filter in SARIMAX; dropped in OLS). Only the unit-root diagnostic sample fills them, two ways,
  with sensitivity (Step 2; Codex review d5fa4d4).
- D5 (2026-11-25): Two horizons kept separate (Codex review 8fd8f1b): the 28-day Freshflow business horizon
  is the main evaluation; Kaggle's 16-day test/RMSLE is mentioned only as context.

## Preprocessing choices (proposed by claude in 02_build_panel.py — owner/reviewer to confirm)
- P1: Oil forward-filled over non-trading days (last known price); no back-fill. Test-date oil is realized, not ex-ante (Codex review 013b651).
- P2: Holiday rows with transferred=True dropped; the 'Transfer' row is the observed day.
- P3: Day off = Holiday, Transfer, Bridge. Additional, Event, Work Day kept as separate flags.
- P4: Holidays apply by locale: National → all stores, Regional → state, Local → city.
- P5: Store-status proxies from sales (not verified): before_first_sale; store_zero_day = store total 0 after first positive sale (train only).

- P6: Outlier rule: value > 50× the centred 29-day median of the same series (trading days) is a gross error, replaced by that median. 10× rejected: removes real promotion and earthquake peaks.
- P7: Fixed-composition aggregates over 40 stores (selling since Jan 2013, no long store-wide zero spells) for all trend / stationarity work on aggregates.

## Open decisions (owner decides)
- (none; O1 resolved as D4)

## Proposals (any agent; owner accepts/rejects)
- X2 (claude, from earlier repo work; relabelled per Codex review 8fd8f1b): classify `family_wide_zero_day`
  (family zero across all trading stores on a date) as a separate zero type in Stage 1. Non-recording or
  unavailability is a plausible cause, not an identified one. Mostly non-food families before mid-2015.
- X3 (claude): in Stage 3 test a post-payday window (days 1–5 of the month) against 15th/last-day payday dummies,
  estimated jointly with weekday dummies, not as separate ratios.
- X4 (claude): candidate special-day dummies — earthquake surge 2016-04-17..22 only, pre-Christmas 21–24 Dec,
  Mother's Day; report the number of distinct dates identifying each dummy and drop those resting on 1–2 dates.
- X5 (claude): show that the aggregate weekday pattern is a mixture of store-type patterns (one table), as a
  note on what aggregation does to seasonality.
- X6 (claude): include the earlier attempt's 4-week matching-weekday mean as a Stage-5 benchmark.
- X1 (claude): `02_build_panel.py` (claude, full merged panel) and Codex's in-progress `03_context_panel.py`
  (context joins for the selected series) overlap. Proposal: keep one source of joined data —
  `outputs/panel.parquet` — and let series-level analysis read from it, so holiday/oil choices are made
  once (P1–P5). Also two scripts share the prefix 02 (`02_build_panel.py`, `02_series_selection.py`);
  owner to decide numbering.
