# 4. Forecast model and evaluation

Code: `06_forecast_and_evaluation.py`.

## 4.1 Question

Does what was learned about demand (pay cycle, holidays, seasons) beat a plain seasonal baseline on realistic 28-day forecasts? And where does the forecast fail?

## 4.2 The model

For one store × family on one day:

```
forecast = normal level for that weekday        (the store-family's own last 4 weeks)
         × pay-cycle index of the day            (national; section 2.3)
         × holiday index of the day              (national / local / pre-Christmas / Mother's Day; section 2.4)
         × seasonal step of family and region    (last year's change into the same window; section 2.7)
```

**Normal level:** the average of the last 4 same weekdays before the forecast start, *after* removing the pay-cycle and holiday effects from those days.

The logic in one sentence: take the known calendar effects out of the history, average, then put back the effects of the day being forecast. Example: if the four Mondays in the history happened to include a month-start Monday, its +20% is removed before averaging, so it does not inflate every Monday in the forecast.

**Estimation details**
- **No look-ahead.** Every index is estimated only from data before the forecast start. The daily series is cut at the start date before any centred average is taken.
- **Pay-cycle index:** national, from 2015-07-01 to the day before the start, computed as in section 2.3.
- **Holiday indices:** each day compared with the same weekday a week before and after.
  - National: 1.19
  - Local (measured store by store on the stores' own city or state holidays): 1.02
  - Pre-Christmas: 1.29
  - Mother's Day: 0.71

  Values were identical to two decimals at all three start dates.
- **Seasonal step:** per family and region, last year's average daily sales in the same 28 days divided by the 28 days before. It goes back 364 days, which is exactly 52 weeks, so weekdays line up. Where last year has no data the step is 1.
- **History:** only real-demand rows (`use_in_fit = 1`) enter the normal level, so missing-data zeros never drag a level down. A store-family without usable history is forecast as 0.
- **Evaluation:** every actual counts, zeros included.

**Built up one factor at a time,** so each factor has to earn its place:

| Model | Factors |
|---|---|
| baseline | normal level only: the average of the last 4 same weekdays |
| + pay cycle | × pay-cycle index |
| + holidays | × pay-cycle × holiday index |
| + season | × pay-cycle × holiday × seasonal step |

## 4.3 Backtest design

| Window | Forecast start | Forecast days | Role |
|---|---|---|---|
| dev1 | 2017-05-24 | May 24 – Jun 20 | development |
| dev2 | 2017-06-21 | Jun 21 – Jul 18 | development |
| test | 2017-07-19 | Jul 19 – Aug 15 | final test, looked at only after the model is chosen |

The model is chosen on the mean WAPE of the two development windows. The test window is then the honest estimate of accuracy.

## 4.4 Metrics

- **WAPE** = Σ |forecast − actual| / Σ actual. The aggregate size of the error, weighted by volume.
- **Bias** = Σ (forecast − actual) / Σ actual. Positive means over-forecasting, negative means under-forecasting.

WAPE is dominated by the high-volume families, so results are also shown by family, by forecast week and by volume class.

## 4.5 Results

**WAPE (%)**

| Model | dev1 | dev2 | test |
|---|---|---|---|
| baseline | 15.72 | 14.16 | 16.51 |
| + pay cycle | 13.90 | 12.54 | 14.97 |
| + holidays | 13.25 | 12.16 | 15.12 |
| **+ season (chosen)** | 13.71 | 11.68 | **14.42** |

**Bias (%)**

| Model | dev1 | dev2 | test |
|---|---|---|---|
| baseline | −0.43 | +3.39 | +1.56 |
| + pay cycle | −0.59 | +3.79 | +1.29 |
| + holidays | +0.85 | +3.08 | +1.91 |
| **+ season** | −1.86 | +0.07 | **−0.26** |

**Reading the results**
- **The baseline reproduces an earlier, independent version of this case study** exactly (15.7 / 14.2 / 16.5 WAPE). That cross-checks the pipeline.
- **The pay cycle is the largest single gain** in every window: 1.5–1.8 WAPE points.
- **Holidays** help on dev1 and dev2 and are slightly worse on test.
  - dev1 has a national day off inside the forecast window (May 26), and its history contains Labour Day (May 1) and Mother's Day (May 14).
  - dev2 has no national holiday inside its window, so its gain comes mainly from cleaning May 26 out of the history.
  - On test, applying the national index (1.19) to the Aug 11 day off made the forecast slightly worse.
- **The seasonal step** helps dev2 and test and hurts dev1. On the development windows it ties with "+ holidays" (mean WAPE 12.698 vs 12.705). The choice between the two is close, and this is stated openly.
- **On the untouched test window**, the chosen model reduces WAPE from 16.5% to 14.4% (−2.1 points, −13% relative) and brings the bias close to zero.

## 4.6 Test window: error by forecast week (WAPE %)

| Forecast week | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| baseline | 13.51 | 15.20 | 15.50 | 22.34 |
| final model | 12.02 | 13.77 | 14.13 | 18.07 |

- **Error grows with the horizon** for both: by week 4 the history is four weeks old.
- **The model gains most in week 4** (Aug 9–15), through the pay cycle.
  - The baseline's history (Jun 21 – Jul 18) contains the early-July month-start days, which inflate its level, while week 4 falls in the low mid-month phase.
  - With the pay cycle alone, week 4 is at 18.7%. Adding the holiday index raises it to 19.3%, because the Aug 11 day off came out weaker than the average day off.

## 4.7 Test window: error by family

| Family | Share of sales | WAPE baseline | WAPE model | Bias model |
|---|---|---|---|---|
| GROCERY I | 29.5% | 14.1 | **11.4** | −1.5 |
| BEVERAGES | 22.8% | 17.2 | **16.0** | +1.0 |
| PRODUCE | 14.8% | 11.2 | **8.9** | +1.0 |
| CLEANING | 8.3% | 27.2 | **24.9** | +0.4 |
| DAIRY | 5.4% | 14.2 | **10.2** | +2.3 |
| BREAD/BAKERY | 3.4% | 14.0 | **11.5** | +1.1 |
| POULTRY | 2.5% | 14.2 | 12.7 | −0.7 |
| MEATS | 2.4% | 14.2 | 13.3 | −0.1 |
| PERSONAL CARE | 2.0% | 20.1 | 18.3 | −9.7 |
| HOME CARE | 2.0% | 20.9 | 19.2 | +4.4 |
| DELI | 2.0% | 15.6 | 13.4 | +4.3 |
| LIQUOR, WINE, BEER | 0.6% | 30.5 | 31.2 | +0.6 |
| SCHOOL AND OFFICE SUPPLIES | 0.2% | 98.5 | 96.7 | **−89.8** |
| LAWN AND GARDEN | 0.1% | 30.8 | **41.1** | +27.7 |
| HOME APPLIANCES | 0.0% | 249.5 | 285.4 | +183.9 |
| BABY CARE | 0.0% | 179.4 | 190.3 | +63.0 |
| BOOKS | 0.0% | 477.3 | 471.2 | +291.3 |

- **The high-volume fresh and staple families all improve**, by 1–4 WAPE points, with small biases.
- **LAWN AND GARDEN gets worse** with the seasonal step, because last year's step did not repeat.
- **Tiny intermittent families** (HOME APPLIANCES, BABY CARE, BOOKS) have very large percentage errors on almost no volume.

## 4.8 Test window: error by volume class (ABC)

Classic retail ABC classes, from sales in the 28 days before the test start. The series that together make up the top 80% of volume are A, the next 15% B, and the last 5% C.

| Class | Series | Share of sales | WAPE baseline | WAPE model |
|---|---|---|---|---|
| A | 232 | 79.7% | 15.5 | **13.3** |
| B | 293 | 14.9% | 16.9 | **15.1** |
| C | 1,147 | 5.4% | 29.9 | 29.6 |

- **232 series carry 80% of the volume**, and the model improves them by more than 2 points.
- **The 1,147 C series** have about 30% WAPE either way. They are many and small, and often intermittent, so in absolute stock terms they matter little.

## 4.9 Where the forecast fails: school supplies in 2017

- Test-window sales of SCHOOL AND OFFICE SUPPLIES in the Sierra were **56,693**, against **4,782** in the same window of 2016: roughly 12×.
- The increase is concentrated in a few large Quito stores (44–50). Store 45 alone went from 387 to 11,122 units.
- Last year's step (about ×3) could not anticipate this, so the family is under-forecast by about 90%.
- This is a structural change (a larger or earlier school-season assortment), not noise. A forecast built only on sales history cannot see it coming; it needs a planner's input, such as the school-season assortment plan.

## 4.10 Why not ARIMA (or another classical time-series model)

1. **Horizon.** The ARMA part models day-to-day carry-over, which fades within a few days. At 28 days ahead, ARIMA forecasts are driven almost entirely by seasonal and calendar terms, which this model already contains explicitly.
2. **Seasonality.** SARIMA handles one seasonal period (7 days). Annual seasonality needs extra regressors, and there are only two clean years to estimate it from.
3. **Series characteristics.** 1,782 separate fits, many with zeros and intermittent sales, which the normal-error assumption does not suit. Automatic order selection on 1,782 series is slow and fragile.
4. **Explainability.** The brief values reasoning over sophistication. "+24% on day 1 after payday" can be explained to a planner; an ARIMA(p,d,q)(P,D,Q)₇ specification cannot.

A global machine-learning model (for example gradient boosting over all series, using the same calendar features) would likely be more accurate, but harder to explain. It is listed under next steps.

## 4.11 What the error means for the business

No cost figures are invented here; this section describes the direction of the effect.
- **Over-forecasting** leads to excess stock: for fresh families, waste and spoilage; for all families, tied-up working capital.
- **Under-forecasting** leads to empty shelves, lost sales and lower service levels.
- **The final model's bias is close to zero overall** (−0.3% on test), so it does not systematically push in either direction. For the five largest food and staple families (GROCERY I, BEVERAGES, PRODUCE, DAIRY, BREAD/BAKERY) the bias stays within ±2.5%.
- **Reliability falls with the horizon** (WAPE about 12% in week 1, 18% in week 4). Orders for the next week can lean on the forecast more than plans four weeks out.
- **Trust differs by segment:**
  - **A-class series:** the forecast is usable as is.
  - **C-class and intermittent families:** treat the forecast as a rough guide only; safety stock or simple rules do better.
  - **Seasonal families with changing assortments** (school supplies): the forecast needs a planner's input.

## 4.12 Limitations

- **Censored demand.** Recorded sales are not unconstrained demand: stockouts suppress sales.
- **Zero labels use the full data period** (section 1.10). The effect can only make the backtest look worse, not better.
- **Two clean years only.** The seasonal step rests on one previous year; annual indices are rough.
- **Holiday pooling.** All national days off share one index (1.19), although individual holidays range from about 0.93 to 1.55.
- **Promotions are not used**, because the 28-day promotion plan is not known in advance.
- **Three windows,** all in May–August 2017. They are credible for a time-boxed exercise, but they do not show how the model performs around December or Easter.

## 4.13 The forecast: 28 days after the data ends

**Period:** 2017-08-16 to 2017-09-12. The model is the one chosen above, with history from the last 4 weeks before 2017-08-16 and indices from data up to 2017-08-15. Output: `outputs/forecast_next_28_days.csv`, with one row per date × store × family (49,896 rows).

**Why 28 days and not Kaggle's 16.** Kaggle's `test.csv` covers only 16 days and has no sales column; it is the competition's hidden answer key. The model does not need anything from it: weekday, day of month and holidays are known for any future date, and promotions are deliberately not used. So the forecast runs the full 28 days the brief asks for. Without actuals for that period, its expected accuracy is what the backtests measured: about 14% WAPE overall, 12% in week 1 rising to 18% in week 4.

**Future rows.** The panel ends on 2017-08-15, so rows for the 28 future days are built for every store × family × day, with weekday, day of month and holiday dummies. Holidays are matched by locale as in section 1.4. The only holiday in the period is Fundación de Ambato, 2017-08-24, which is local to stores 23 and 50.

**Forecast vs the last 28 days, by family (selection):**

| Family | Last 28 days | Next 28 days | Ratio |
|---|---|---|---|
| GROCERY I | 6,905,845 | 6,965,725 | 1.01 |
| BEVERAGES | 5,351,857 | 5,710,861 | 1.07 |
| PRODUCE | 3,472,466 | 3,570,703 | 1.03 |
| CLEANING | 1,937,756 | 2,016,753 | 1.04 |
| DAIRY | 1,271,565 | 1,346,494 | 1.06 |
| BREAD/BAKERY | 807,316 | 819,036 | 1.01 |
| LIQUOR, WINE, BEER | 151,593 | 125,465 | 0.83 |
| **SCHOOL AND OFFICE SUPPLIES** | 57,594 | 388,752 | **6.75** |

- **The large families move only 0–7%**, driven mostly by the month-start pay days (Sep 1–5) and small seasonal steps. The national total peaks on Sep 1–3.
- **114 of the 1,782 series are forecast at 0**, because they had no usable sales in the last 4 weeks.
- **SCHOOL AND OFFICE SUPPLIES is the figure to question.** The Sierra step from 2016 is ×6.85, because in 2016 the school season had not started in the 4 weeks before the window. In 2017 the season started earlier and is already high in the 4 weeks before the forecast (section 4.9). Multiplying an already-high level by last year's step therefore very likely **over**-forecasts this family. This is the mirror image of the under-forecast in the test window, with the same root cause: the season's timing and size changed between years. A planner's input is needed.

## 4.14 Next steps (not done)

1. Apply the seasonal step only to families where it repeats across years, and make it robust to shifts in season timing (school supplies).
2. Separate handling for the intermittent families (for example, forecast the probability of a sale and the size given a sale).
3. Compute zero labels using only data before each forecast date.
4. Add promotions if the promotion plan is available 28 days ahead.
5. A global machine-learning model as a challenger, judged on the same windows and metrics.
