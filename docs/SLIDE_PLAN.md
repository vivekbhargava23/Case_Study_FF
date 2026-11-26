# Slide plan — what can go into the deck

One file listing every slide we can build from the finished work, in presentation order. Each slide has
**one message** (its title), **one visual** (a file that already exists), the **numbers** to show, and **what
to say** (speaker notes: what the number means and what we cannot conclude). Sources:

- Part A — `docs/DATA_FOUNDATIONS.md` (Codex) · figures `figures/data_foundations/` · script `16_codex_data_foundations.py`
- Part B — `docs/EDA.md` (Claude) · figures `figures/eda/` · script `03_eda.py`
- Part C — `14_store3_grocery.py` (Claude) · figures `figures/model/` · output `figures/model/store3_GROCERY_I_output.txt`,
  with Codex's review of it (project_log/LOG.md, 2026-11-26) built into the wording

**Size.** Full deck: 3 opening + 9 (A) + 10 (B) + 12 (C) + 3 closing = **37 slides**, plus 6 appendix.
At about 1.5 minutes a slide that is ~55 minutes. For a 30-minute interview slot use the **short version**
at the end (16 slides). Slides marked ★ are in the short version.

---

## Opening (3)

**0.1 ★ Title** — "Store sales: from raw data to a 28-day forecast"

**0.2 ★ The task and what we forecast**
- Visual: small table of three targets.
- Numbers: Freshflow brief = explore, forecast 4 weeks (28 days), judge quality. Kaggle test = 28,512 rows (16 days × 54 stores × 33 families).
- Say: we forecast a real store × family series (Store 3, GROCERY I); the 28-day business exercise is kept separate from Kaggle's 16-day test.

**0.3 ★ Roadmap** — data foundations → exploration → econometric model → forecast and limits.

---

## Part A — What the data records (Codex, `docs/DATA_FOUNDATIONS.md`) (9)

**A1 ★ One row = one store, one family, one date**
- Visual: the tree diagram from the doc (Store 1, 2 Jan 2013), redrawn as a slide graphic.
- Numbers: BREAD/BAKERY 470.652; 32 more family rows; 2,111 transactions for the whole store.
- Say: sales is a recorded quantity, not revenue; transactions are per store-day, not per family.

**A2 Decimals are normal: some goods are sold by weight**
- Visual: `fig_codex_fractional_sales.png`.
- Numbers: 15.4% of all rows are non-integer, concentrated in MEATS, POULTRY, DELI, PRODUCE.
- Say: do not round them away; summing families mixes units.

**A3 Joining files keeps the grain, but repeats store-day values**
- Visual: the join diagram from the doc.
- Say: transactions repeat on 33 rows after the join, count once; oil and transactions are history, not forecast inputs.

**A4 ★ No row, store-wide zero, family zero — three different things**
- Visual: `fig_audit_cell1_dates.png` (Christmas row count) + `fig_zero_late_store.png` (Store 52).
- Numbers: 25 Dec 2013–16 have no rows; 1 Jan has rows but 1–2 stores sell; Store 52: 0 families on 19 Apr 2017, 31 on 20 Apr.
- Say: first positive sale ≠ verified opening date.

**A5 ★ How you count zeros changes the answer**
- Visual: `fig_audit_cell3_denominator.png`.
- Numbers: series with no zeros — 25 counted on all days, 678 counted on store-trading days.

**A6 Zero patterns can cover a whole family**
- Visual: `fig_eda_family_coverage.png`.
- Say: HOME CARE has no positive store-days in 2013, then appears widely — not "weak demand".

**A7 Six zero histories, made concrete** (can be split into two slides)
- Visuals: `fig_zero_store_pause.png` (Store 18 quiet 15 Aug–2 Dec 2016), `fig_zero_home_care.png`,
  `fig_zero_never_books.png` + `fig_codex_never_positive.png` (53 never-positive histories, mostly BOOKS),
  `fig_zero_sparse_books.png`, `fig_zero_stopped_school.png`.
- Say: chosen examples, not frequencies; the file shows the pattern, not its cause.

**A8 Holidays must match place and day**
- Visual: `fig_codex_holiday_scope.png`.
- Numbers: national holiday applies to 54 stores, a Riobamba local holiday to 1; transferred holiday 10 Aug 2017 observed 11 Aug.
- Say: a holiday label is context, not proof of closure.

**A9 Promotion counts need a coverage check**
- Visual: `fig_eda_promotion_coverage.png`.
- Say: no positive promotion counts in 2013 — a zero then is not proof of no promotion; future schedule not assumed known.

---

## Part B — Exploration (Claude, `docs/EDA.md`) (10)

**B1 ★ The chain total is not a demand series**
- Visual: `01_total_sales.png`.
- Numbers: mean daily total 386,822 (2013) → 792,962 (2016); step jumps early 2014 and mid-2015.
- Say: the doubling mixes demand with families starting to be recorded and 8 stores joining → model one store × family series.

**B2 A few families and stores carry the volume**
- Visual: `02_family_share.png` (+ `03_store_size.png` in notes or appendix).
- Numbers: GROCERY I 29.6%, BEVERAGES 22.2%, PRODUCE 15.0%; top 3 = 66.9%. Type A stores 30,686/day vs type C 8,299; largest/smallest store 9.9×.
- Say: volume-weighted error (WAPE) is decided by staples.

**B3 ★ Sales are skewed — logs make them symmetric**
- Visual: `04_distribution.png`.
- Numbers: median 78.5 vs mean 520.7; skewness 6.2 → −0.03 in logs.

**B4 Zeros cluster in non-food families and early years**
- Visual: `05_zero_heatmap.png`.
- Numbers: zero share 50.5% (2013) → 15.1% (2017).

**B5 The number of selling stores changes**
- Visual: `06_stores_selling.png` (or Codex's `fig_codex_stores_selling.png` — use one, not both).
- Numbers: 46 → 54 stores; 1–2 stores sell on 1 January.

**B6 ★ The week is the strongest pattern**
- Visual: `07_weekday.png`.
- Numbers: Sun 1.30, Sat 1.17, Thu 0.76 of a normal day (ratio to centred 28-day mean).

**B7 ★ Sales peak at the start of the month, not on payday**
- Visual: `08_day_of_month.png`.
- Numbers: day 1 = 1.23, fading to 1.05 by day 5; 15th = 0.97.
- Say: public-sector salaries are paid on the 15th and month end; spending peaks at the month start. Timing fits a salary story, but this is an association.

**B8 December peak; holidays vary**
- Visual: `09_month.png`.
- Numbers: December 1.33 of an average day; national days off median 1.09, range 0.76–1.68.

**B9 ★ The earthquake nearly doubled sales for six days**
- Visual: `10_earthquake.png`.
- Numbers: 1.26 (17 Apr) → 1.91 (18 Apr) → 1.20 (22 Apr) → back to normal by 24 Apr.
- Say: one dummy for 17–22 Apr 2016 keeps this one-off out of other estimates.

**B10 Context variables explain the past but cannot drive the forecast**
- Visuals: `12_oil.png`, `13_transactions.png`, `11_promotions.png` (one slide, three small panels).
- Numbers: oil vs sales corr −0.79 in levels but 0.03 in changes (spurious correlation between trending series); transactions vs sales 0.84.
- Say: future oil and transactions are unknown at forecast time; promotions only with a known schedule.

---

## Part C — Econometric model (Claude, `14_store3_grocery.py`) (12)

Wording follows Codex's review: the model is an honest **teaching candidate**, d = 0 is a **working assumption**,
coefficients are **conditional associations**, and the test window is a **retrospective check**.

**C1 ★ The series: Store 3, GROCERY I**
- Visual: `figures/eda/14_store3_grocery.png`.
- Numbers: 1,688 days; gaps only 25 Dec and 1 Jan; mean 6,364 (2013) → 8,825 (2017); Thu 6,047 vs Sun 10,207.
- Say: clean real store × family series; growth slows (+13% → about +4% a year).

**C2 ★ Why logs: the swings grow with the level**
- Visual: `store3_GROCERY_I_1_level_vs_log.png`.
- Numbers: SD of sales 1,658 (2013) → 2,421 (2016); SD of log sales 0.246 → 0.250; corr(rolling mean, SD) 0.74 levels vs 0.18 logs.
- Say: constant error variance; effects in %.

**C3 ★ The model in one equation**
- Visual: equation slide: y_t = log sales = μ_t (calendar) + x_t (surprise); μ_t = c + b·t + weekday + month + payday + after-payday + holiday + 21–24 Dec + quake; x_t = φ1 x_{t−1} + … + φp x_{t−p} + e_t.
- Numbers: 24 calendar coefficients + 3 AR + σ²; train 2013-01-02 … 2017-07-18.
- Say: regression with AR errors; why this form keeps the dummy coefficients readable.

**C4 ★ Order of integration: ADF and KPSS disagree**
- Visual: small table.
- Numbers: ADF −5.51 (5% critical −3.41) → rejects unit root; KPSS 0.158 (5% critical 0.146, p 0.04) → rejects trend-stationarity. Robust to the gap fill (Codex check).
- Say: we work with d = 0 as an assumption; KPSS warns the straight-line trend is imperfect.

**C5 ★ The calendar regression: what each dummy is worth**
- Visual: coefficient table (or bar chart with CIs) from Cell 4.
- Numbers (OLS, HAC 95% CI): Sun +39.7% [36.4, 43.0]; Thu −17.4%; December +23.5%; payday +0.9% (p 0.48); 1–3 days after payday +12.5% [10.4, 14.7]; holiday +10.3%; 21–24 Dec +37.1%; earthquake +97.7%; trend +10.1%/yr; R² 0.79.
- Say: conditional associations; after-payday pools days 1–3 and 16–18, so do not claim a salary mechanism; earthquake rests on 6 dates.

**C6 Fit and residuals of the calendar regression**
- Visual: `store3_GROCERY_I_4_fit_residuals.png` (red line = earthquake).
- Say: the calendar explains most of the movement; the residual x_t still carries short-run dependence (Durbin–Watson 1.2).

**C7 ★ ACF/PACF and AIC/BIC choose the AR order**
- Visual: `store3_GROCERY_I_5_residual_acf_pacf.png` + mini table.
- Numbers: PACF 0.41 (lag 1), 0.00, 0.11, then nothing; ACF decays → AR pattern. BIC → p = 3, AIC → p = 4; no weekly term (PACF(7) = 0.02).
- Say: BIC penalises lags harder; we take parsimony.

**C8 The joint model**
- Visual: excerpt of the SARIMAX summary (Cell 6).
- Numbers: AR 0.42, −0.03, 0.12 — about 42% of a surprise carries to the next day; gone within a week.

**C9 ★ Residual checks: what is left**
- Visual: `store3_GROCERY_I_7_residual_diagnostics.png`.
- Numbers: Ljung–Box p 0.37 (lag 7), 0.003 (14), 0.004 (28); kurtosis 5.6, Jarque–Bera p ≈ 0 (fat tails); H = 1.06, p 0.46 (constant variance).
- Say: logs worked for the variance; fat tails make normal intervals too narrow; some week-to-week dependence remains.

**C10 ★ 28-day check: the model does not beat seasonal naive**
- Visual: `store3_GROCERY_I_8_test_forecast.png`.
- Numbers: model WAPE 14.0%, bias +11.9%; seasonal naive 11.2%, +1.9%; 80% interval covers 19 of 28 days (68%).
- Say: it over-forecasts, mostly on Saturdays and Sundays (≈ +24% / +23%); the trend extrapolation is a plausible part of it, not proven to be the only cause (Codex review). The window had already been seen, so it is a retrospective check, not a clean test.

**C11 ★ Long horizon: where the forecast goes**
- Visual: `store3_GROCERY_I_9_forecast_90d.png`.
- Numbers: 80% band ratio 1.34 (day 1) → 1.38 (day 7) → 1.38 (days 28 and 90).
- Say: under d = 0 the surprise dies out (φ^h) and the forecast returns to the calendar path; with d = 1 the band would keep widening. This follows from the assumed specification; the trend in that path is extrapolated forever — the main risk.

**C12 What we would change next**
- Visual: three bullets.
- Say: (1) handle the trend — shorter window, slope change, or d = 1 as an alternative; (2) choose between them on a validation window strictly before 2017-07-19; (3) calibrate intervals for fat tails. Separate payday-pooled dummy into month-start and mid-month.

---

## Closing (3)

**Z1 ★ What we learned** — data recording drives the chain total; zeros need classification; the week, month start, December and events dominate; the honest econometric baseline still loses to a naive forecast because of the trend.

**Z2 Business meaning of the error** — WAPE 14% = average absolute error of 14% of volume; positive bias = over-stocking risk (waste, working capital); negative bias = stock-outs. Intervals too narrow understate safety stock.

**Z3 Questions**

---

## Appendix (6)

- AP1 Seven files and their row keys (table from the EDA deck).
- AP2 Zero typology in row counts: positive 68.7%, family zero in every trading store 11.1%, family zero while store trades 9.5%, before first sale 7.4%, never sells 2.7%, store-wide zero 0.7%.
- AP3 Preprocessing steps (list from the EDA document).
- AP4 Full OLS table (Cell 4) and SARIMAX summary (Cell 6).
- AP5 AIC/BIC table for p = 0…21.
- AP6 Store size by type (`03_store_size.png`).

---

## Short version (16 slides, ~25 minutes)
0.1, 0.2, 0.3 · A1, A4, A5 · B1, B3, B6, B7, B9 · C1, C2, C3, C4, C5, C7, C9, C10, C11 · Z1 — the ★ slides.
That is 21 ★ slides; to reach 16, merge A4+A5, B6+B7, C1+C2, C3+C4 and drop 0.3.
