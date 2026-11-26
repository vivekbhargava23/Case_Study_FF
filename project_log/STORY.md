# STORY — how the analysis evolved

The narrative of this case study: what we looked at, what we learned, where our thinking changed and
why. `LOG.md` is the detailed record (every step, every number, every review); this file is the
readable thread through it. Each chapter points to the commits behind it. Any agent who lands a step
that changes our understanding adds a short paragraph here (see `COLLABORATION.md`).

## Chapter 0 — Starting point (setup, e96c10c–5ec0573)
We restarted from scratch with only the seven Kaggle files. The aim was never leaderboard accuracy but a
forecast built step by step, where every modelling choice can be traced back to something in the data.
Deliberately, no method was fixed up front: the plan lists questions, not models.

## Chapter 1 — The panel is complete, so zeros carry the information (963660e, ab46ff7)
The training data is a perfectly balanced panel: 1,782 store × family series, one row each for every
observed day from 2013-01-01 to 2017-08-15. Only four dates are absent (25 December each year). Because
nothing else is missing, everything unusual hides in **zeros**: stores that had not started selling,
store-wide zero days such as 1 January, products a store never sells. Eight stores first sell well after
the start (store 52 only in April 2017), six stores have long store-wide zero spells, and 53 series never
sell at all (mostly BOOKS, BABY CARE, LADIESWEAR).

**First correction (Codex review of ab46ff7):** we had called these "openings" and "closures". The data only
shows sales, so they are *proxies*: a first positive sale, a store-wide zero day. We renamed them. This set
the tone: describe what the data shows, not what we assume caused it.

## Chapter 2 — One merged panel, and what is really known at forecast time (c8fbc8f–a08201c)
We joined everything into one daily panel (stores, oil, holidays mapped by locale, transactions,
store-status proxies), with train and test stacked. Holiday handling followed the data's own rules
(moved holidays dropped, bridges as days off, local holidays only for that city's stores).

**Second correction (Codex review 013b651):** the oil file runs past the forecast origin, so test dates carry
oil prices nobody knew on 15 August 2017. Supplied ≠ known in advance. Oil is now history only; transactions
were already train-only. The distinction between "in the file" and "available at forecast time" is now
explicit for every input.

## Chapter 3 — Choosing what to model, and what the aggregates were hiding (0108915, 806d7fb–76224d2, 0306888)
Codex proposed three contrasting series: GROCERY I across all stores, GROCERY I at store 3, and MEATS across
all stores (with SCHOOL AND OFFICE SUPPLIES as a warning case of zeros that look like non-availability). Its
first diagnostics showed that logs remove most of the link between level and variability, that 1 January
badly distorts weekly correlations, and that a fixed weekday pattern accounts for much of the week-to-week
repetition.

Reviewing that selection turned up three things that changed the plan:
1. **Composition.** Summing over all stores mixes demand with store entries: GROCERY I grew 57% across all
   stores but 40% across stores present from the start. A trend or unit-root test on the raw aggregate
   would have measured store openings.
2. **A single data error.** One store-day (store 39 MEATS, 2016-10-07) is about 650× its normal value and
   dominated the MEATS aggregate.
3. **Seasonality or promotion?** MEATS' strong Friday peak is mostly a promotion schedule (on average 1,201 promoted
   MEATS items on Fridays against about 80 on most other days; about half the stores show no Friday lift), and it grew over the years.
   GROCERY I's weekday pattern, in contrast, is almost identical every year. That gives the econometric
   story its two cases: stable deterministic seasonality (GROCERY I) versus a "seasonal" pattern that is
   really a time-varying regressor (MEATS).

## Chapter 4 — Clean foundations for the selected series (01_data_audit cells 3–5)
Counting zeros only on days a store traded, 678 series turn out to have no zeros at all (not 25): most
earlier zeros were store-wide days like 1 January. We built **fixed-composition aggregates** over 40 stores
that sold from January 2013 and never had long zero spells. On that basis GROCERY I grows about 41% over
2013–2017, while MEATS is essentially flat (+4.5%) — a second useful contrast, now for the trend question.

For outliers we compared each value with its own local median. A first threshold (10×) also removed MEATS
Friday promotion peaks and the weeks after the April 2016 earthquake — real demand — so we kept only gross
errors (50×). In the selected aggregates that changes exactly one day.

## Chapter 5 — Looking back at the earlier attempt (read-through, no code reused)
The earlier version of this case study in the same repository reminded us of the actual brief: a **28-day**
forecast judged in business terms (WAPE and bias), not Kaggle's 16-day RMSLE. A four-week horizon makes the
long-horizon behaviour of the models — mean reversion versus persistence — a practical question, not only a
theoretical one. Its exploratory findings also exposed a zero type we had missed: whole product families not
recorded anywhere before mid-2015 (our two families are unaffected), and it pointed at calendar effects
worth testing properly — a post-payday window, a short earthquake surge, Mother's Day, the Christmas run-up.
We took the questions, not the method: the earlier work measured effects as ratios to moving averages; we
will estimate them jointly in a regression, where their size and uncertainty can be assessed.

## Chapter 6 — Testing ideas from the earlier work (f551dd2)
Codex rebuilt three small checks on the current data instead of importing old code. The first five days
of the month are stronger than days 9–14 for fixed-composition GROCERY I (1.183 versus 0.937 after
weekday and local-level adjustment), while the 15th is near normal (0.972). Mother's Day is below
nearby Sundays in all five observed years, but five events are a thin basis for a general coefficient.
The 2016 earthquake surge can be described as both more receipts and larger sales per receipt; receipts
are not unique customers. These findings give us specific regressors and event checks to test jointly,
while the centred smoothing used to reveal them stays out of forecast evaluation.

## Chapter 7 — Correcting the examples before modelling (8ead4c7, 465ba3a)
Reviewing the stable-history aggregate showed that seven dates still had only 39 of its 40 selected
stores trading. Codex now marks those dates missing in the selected analysis view and reruns its
exploration on the fixed-store aggregates. The MEATS Friday lift remains, but one suspect observation
inflated it and hid part of its association with promotion counts. A days-1–5 month-start term explains
more sales variation in sample than the payday-date flag, yet leaves more weekly dependence in the
residuals. That is why the next decision belongs to a rolling forecast comparison, not an R² contest.

## Chapter 8 — The month-start idea survives rolling windows (33ffbf7)
Seven consecutive four-week historical forecasts put the calendar timing idea to a harder test.
The days-1–5 term beats the payday-date version in pooled WAPE for all three selected series and in
nearly every individual window. It also over-forecasts GROCERY I more than the simple weekday baseline.
This is evidence to retain month-start timing as a candidate, while keeping bias, the selected cohort,
and the limited 2017 validation period visible. It does not settle trend dynamics or establish a final
forecast model.

## Chapter 9 — From ratios to a model (the methodological turn)
By this point both agents had produced many descriptive checks — ratios of Friday to Tuesday sales,
month-start indices, correlations. Asked "why that ratio?", none of them had a good answer: a ratio of two
means picked by eye has no model behind it and no uncertainty. We changed course. From here every number in
the story is an estimate from a stated model: weekday, calendar and special-day effects as coefficients in one
regression on log sales, with serial-correlation-robust confidence intervals; whether the weekly pattern is
stable becomes an F-test; whether the series is trend- or difference-stationary is decided with unit-root and
stationarity tests read together; and the choice between seasonal dummies and seasonal differencing is tested,
not assumed. The earlier descriptive work survives as the source of the questions. The same turn settled the
holiday gaps: absent and partially reported days become missing values that the state-space model handles,
rather than numbers we would have to invent.

Codex's review of that plan (d5fa4d4) corrected its order: coefficient tests on a log-level regression mean
nothing if the series has a unit root, so the integration question now comes first — and since unit-root tests
need consecutive days, they run on a diagnostic sample with the gaps filled two different ways, trusted only
where both agree. It also trimmed the plan to five steps, each added only when the previous one calls for it.

## Chapter 10 — What the model says, and how it forecasts (40ef442–11_backtest)
Logs are the right scale: in levels the series' variability rises with its level, in logs it does not. Both
series turn out **trend-stationary**: the unit-root test rejects and the stationarity test does not, whichever
way the holiday gaps are filled. That one result shapes everything after it. It makes a regression in log
levels legitimate, and it predicts how forecasts behave: they should return to a deterministic path of trend
plus calendar, with uncertainty that settles rather than grows.

The calendar regression then answers the questions the descriptive work had asked, with uncertainty attached.
GROCERY I has a stable, strong weekly shape (Thursday about 19% below Monday, Sunday 35% above), a pay-cycle
lift of about 22% on days 1–5, a 9–10% yearly trend, and clear holiday, Christmas and earthquake effects. MEATS
is different: its Friday effect (+42%) grew year by year. The promotion count goes with part of that — the
Friday effect falls to +28% once promoted items are in the regression — but not all of it, which corrected our
own earlier claim that the Friday peak was "largely" promotions.

The leftover dynamics are short: an ARMA error term matters for about a week. A seasonal ARIMA that treats
trend and weekly pattern as unit roots needs a seasonal MA coefficient of almost −1 to undo its own weekly
difference — the textbook sign that the seasonality was deterministic all along.

On six rolling 28-day forecasts in 2017, the calendar regression beats the simple benchmarks clearly for
GROCERY I (WAPE 6.9% vs 10.1% for the best benchmark) and its bias is small. For MEATS all approaches land
around 8% and none clearly wins — the drifting, promotion-linked weekly pattern is exactly what a fixed set of
weekday dummies cannot capture. The forecast charts make the theory visible: the trend-stationary model's
interval band stays the same width over four weeks, the unit-root model's band nearly triples.

## Where we stand
- Steps 1–5 done for GROCERY I and MEATS fixed aggregates; awaiting Codex review and owner re-run in `versuni`.
- Open for the write-up: limitations (six spring/summer 2017 windows, two aggregate series, over-wide GROCERY I
  intervals) and a short note on scaling to all 1,782 series.
