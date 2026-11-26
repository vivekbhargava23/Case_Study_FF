# =====================================================================================================
# 14_store3_grocery.py — a basic econometric forecast for ONE store x product family, explained step by step
# =====================================================================================================
# Read this file top to bottom: each cell says (1) what the method is, (2) why we use it, (3) how to read its
# output. The printed output then states the result in words. "Store 3 GROCERY I result" notes quote the run
# of 26 Nov 2026 (VM env: pandas 2.3.3, statsmodels 0.15.0); the full printed output is saved in
# figures/model/<series>_output.txt.
#
# THE MODEL
#   y_t  = log(sales_t)                                    sales of one family in one store on day t
#   y_t  = mu_t + x_t                                      deterministic part + stochastic part
#   mu_t = c + b*t + sum_k g_k*Weekday_k,t + sum_m d_m*Month_m,t
#          + th1*Payday_t + th2*AfterPayday_t + th3*Holiday_t + th4*PreXmas_t + th5*Quake_t
#   x_t  = phi_1*x_{t-1} + ... + phi_p*x_{t-p} + e_t      e_t: white noise, mean 0, variance sigma^2
#
#   mu_t is the "calendar": what a normal day of this kind should sell. x_t is the surprise: how far today is
#   above or below its calendar value. The AR part says surprises carry over to the next days.
#   This is called a "regression with AR errors" (a SARIMAX model with exogenous regressors).
#
# THE STANDARD ORDER OF WORK (Box-Jenkins with deterministic terms)
#   0 data and dummies -> 1 choose the scale (logs) -> 2 look at calendar patterns
#   3 order of integration d (ADF, KPSS)             -> 4 deterministic part mu_t (OLS)
#   5 lag order p of the surprises x_t (ACF/PACF, AIC/BIC) -> 6 final model: mu_t and AR(p) estimated jointly
#   7 residual checks -> 8 28-day test forecast -> 9 90-day forecast (long-horizon behaviour)
#   Why p is chosen AFTER step 4: p describes the dynamics of x_t = y_t - mu_t. We cannot look at x_t before
#   mu_t is estimated. Step 6 then re-estimates everything together WITH the chosen p — that is the model that
#   forecasts. (Equivalent alternative, as in Luetkepohl: regress y_t on the dummies plus y_{t-1..t-p} by OLS
#   for p = 0..p_max and pick p by AIC/BIC in one go. Same dynamics, but the dummy coefficients then measure
#   only the day-one effect, which is harder to read.)
#
# Change the next line to run another series (e.g. 3, "MEATS"). Figures go to figures/model/.
STORE, FAMILY = 3, "GROCERY I"

# %% Cell 0 — Data, calendar dummies, train/test split
# - 25 December has no row; 1 January is a store-wide zero (the store recorded nothing). On both days demand
#   was not observed, so they are set to missing, not to zero (log(0) is undefined anyway).
# - Dummies are 0/1 switches. One category of each set is left out (Monday, January) because the constant
#   already represents it; otherwise the columns would be perfectly collinear ("dummy trap").
# - Payday: public-sector salaries are paid on the 15th and the last day of the month.
#   AfterPayday: the 1-3 days after each payday (exploration showed spending follows the salary).
# - Train: 2013-01-02 .. 2017-07-18. Test: the last 28 days, 2017-07-19 .. 2017-08-15 (never used for choices).
import os
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, kpss, acf, pacf
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
warnings.filterwarnings("ignore")
FIG = f"figures/model/store{STORE}_{FAMILY.replace(' ', '_').replace('/', '_')}_"
os.makedirs("figures/model", exist_ok=True)
QUAKE = pd.Timestamp("2016-04-16")

def mark_quake(ax):
    """Red vertical line at the 16 April 2016 earthquake (used on every time-axis plot that covers it)."""
    ax.axvline(QUAKE, color="red", lw=1, ls="--", label="earthquake 16 Apr 2016")

train_raw = pd.read_csv("data/train.csv.gz", parse_dates=["date"])
s = train_raw[(train_raw["store_nbr"] == STORE) & (train_raw["family"] == FAMILY)].set_index("date")["sales"]
store = pd.read_csv("data/stores.csv").set_index("store_nbr").loc[STORE]
hol = pd.read_csv("data/holidays_events.csv", parse_dates=["date"])

cal = pd.date_range("2013-01-02", "2017-11-13", freq="D")      # history + 90 days after the data end
df = pd.DataFrame(index=cal)
df["sales"] = s.reindex(cal)
df.loc[df["sales"] == 0, "sales"] = np.nan                     # 1 January store-wide zeros -> missing
df["y"] = np.log(df["sales"])

d = df.index
df["t"] = (d - d[0]).days / 365.25                              # trend, in years since the start
for k, name in enumerate(["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], start=1):
    df[name] = (d.dayofweek == k).astype(int)                   # base: Monday
for m in range(2, 13):
    df[f"m{m}"] = (d.month == m).astype(int)                    # base: January
payday = pd.Series((d.day == 15) | d.is_month_end, index=d)
df["payday"] = payday.astype(int)
df["after_payday"] = ((payday.shift(1) | payday.shift(2) | payday.shift(3)).fillna(False) & ~payday).astype(int)
h = hol[~hol["transferred"] & hol["type"].isin(["Holiday", "Transfer", "Bridge"])]
h = h[(h["locale"] == "National") | ((h["locale"] == "Regional") & (h["locale_name"] == store["state"]))
      | ((h["locale"] == "Local") & (h["locale_name"] == store["city"]))]
df["holiday"] = d.isin(h["date"]).astype(int)                   # day off in this store's country, state or city
df["pre_xmas"] = ((d.month == 12) & d.day.isin([21, 22, 23, 24])).astype(int)
df["quake"] = ((d >= "2016-04-17") & (d <= "2016-04-22")).astype(int)   # relief buying after the earthquake
X_COLS = ["t", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] + [f"m{m}" for m in range(2, 13)] + \
         ["payday", "after_payday", "holiday", "pre_xmas", "quake"]

train = df.loc[:"2017-07-18"]
test = df.loc["2017-07-19":"2017-08-15"]
future = df.loc["2017-08-16":]
X = lambda f: sm.add_constant(f[X_COLS], has_constant="add")
print(f"Store {STORE} {FAMILY} ({store['city']}, type {store['type']}) | train {len(train)} days, "
      f"missing {train['y'].isna().sum()} | test {len(test)} days")
print("Dates per event dummy in train:", train[["payday", "after_payday", "holiday", "pre_xmas", "quake"]].sum().to_dict())
print("  (a dummy's effect is identified by these dates only: 6 earthquake days give a rough estimate)")

# %% Cell 1 — Choose the scale: why we model log sales
# METHOD. ARMA/regression models assume the error e_t has the same variance every day (homoskedasticity).
# Retail sales usually violate this in levels: when a store sells more, its day-to-day swings are larger
# in units, but about the same in percent. The log turns "same in percent" into "same in size", because
# log(a) - log(b) is approximately the % difference. Logs also make effects multiplicative
# ("Sunday +40%" whatever the level) and keep back-transformed forecasts positive.
# HOW TO READ. Bottom-left: rolling SD in units — if it rises with the level, levels are heteroskedastic.
# Bottom-right: rolling SD of log sales — should be flat.
# Store 3 GROCERY I result: SD of sales 1,658 (2013) -> 2,421 (2016); SD of log sales 0.246 -> 0.250.
roll = lambda v, f: getattr(v.rolling(28, min_periods=20), f)()
fig, ax = plt.subplots(2, 2, figsize=(12, 6), sharex=True)
ax[0, 0].plot(train["sales"], lw=0.4, color="grey"); ax[0, 0].plot(roll(train["sales"], "mean"), color="black")
ax[0, 0].set_title("sales (level) and 28-day mean")
ax[0, 1].plot(train["y"], lw=0.4, color="grey"); ax[0, 1].plot(roll(train["y"], "mean"), color="black")
ax[0, 1].set_title("log sales and 28-day mean")
ax[1, 0].plot(roll(train["sales"], "std"), color="#B85042"); ax[1, 0].set_title("28-day SD of sales (units)")
ax[1, 1].plot(roll(train["y"], "std"), color="#2C5F2D"); ax[1, 1].set_title("28-day SD of log sales")
for a in ax.flat: mark_quake(a)
ax[0, 0].legend(fontsize=7)
fig.suptitle(f"Store {STORE} {FAMILY}"); fig.tight_layout(); fig.savefig(FIG + "1_level_vs_log.png", dpi=130)
yr = train.groupby(train.index.year)
print(pd.DataFrame({"mean sales": yr["sales"].mean().round(0), "SD sales": yr["sales"].std().round(0),
                    "SD log sales": yr["y"].std().round(3)}).to_string())
c_lvl = roll(train["sales"], "mean").corr(roll(train["sales"], "std"))
c_log = roll(train["y"], "mean").corr(roll(train["y"], "std"))
print(f"corr(rolling mean, rolling SD): levels {c_lvl:.2f} | logs {c_log:.2f}")
print("-> In levels the spread grows with the level; in logs it does not. We model log sales."
      if c_lvl > 0.5 and abs(c_log) < 0.3 else "-> Check the plot: the case for logs is not clear-cut here.")

# %% Cell 2 — Calendar patterns that the dummies must capture
# METHOD. Before regressing, look at the raw patterns: mean log sales by weekday, month and day of month,
# as % deviation from each year's mean (so growth over the years does not mix in).
# HOW TO READ. Large, regular bars = a pattern a dummy should capture. Red bars on paydays: if paydays were
# special they would stand out; instead the bars after them do.
dev = 100 * (train["y"] - train.groupby(train.index.year)["y"].transform("mean"))
fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
ax[0].bar(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], dev.groupby(dev.index.dayofweek).mean(), color="#2C5F2D")
ax[0].set_title("weekday (% vs year mean)")
ax[1].bar(range(1, 13), dev.groupby(dev.index.month).mean(), color="#2C5F2D"); ax[1].set_title("month")
dom = dev.groupby(dev.index.day).mean()
ax[2].bar(dom.index, dom.values, color=["#B85042" if x in (15, 30, 31) else "#2C5F2D" for x in dom.index])
ax[2].set_title("day of month (red: paydays)")
for a in ax: a.axhline(0, color="grey", lw=0.5)
fig.tight_layout(); fig.savefig(FIG + "2_calendar.png", dpi=130)
print("Day-of-month means (% vs year mean): days 1-5", dom.loc[1:5].round(1).tolist(),
      "| days 15-18", dom.loc[15:18].round(1).tolist())

# %% Cell 3 — Order of integration: ADF and KPSS
# METHOD. A series is "integrated of order d", I(d), if it must be differenced d times to become stationary.
# This decides whether we model y_t (d = 0) or its change (d = 1).
# - ADF (augmented Dickey-Fuller) regresses dy_t on y_{t-1}, constant, trend and lagged dy_t (to absorb short-run
#   dynamics; their number chosen by AIC). H0: unit root (I(1), shocks are permanent). A t-statistic more negative
#   than the critical value rejects H0 -> the series reverts to its trend -> I(0).
# - KPSS reverses the hypotheses. H0: stationary around a deterministic trend. Large statistic -> reject H0.
# - Read together: ADF rejects & KPSS does not -> trend-stationary (d = 0). ADF does not & KPSS rejects -> unit root
#   (d = 1). Both reject -> neither model fits perfectly (often a trend that changes over time); both do not
#   reject -> data not informative. ADF has low power near a unit root; that is why KPSS is used as a cross-check.
# - Both tests need consecutive days: missing days are interpolated for this cell only. Weekday means are removed
#   first, so the strong weekly cycle does not dominate the lag choice. Up to 56 lags (8 weeks) are allowed:
#   with a cap of 28 AIC chose the cap itself, a sign the cap was too tight (it then picks 37).
# Store 3 GROCERY I result: ADF -5.51 with 37 lags (5% critical value -3.41, p < 0.001) -> reject unit root.
#   KPSS 0.158, p 0.04 -> rejects trend-stationarity at 5% (not at 1%). Both reject: the series reverts to a trend,
#   but a single straight line for 2013-2017 is not a perfect description (growth slows: +13%, +11%, +8%, +4% a year).
#   We follow ADF (d = 0) and keep the KPSS warning in mind for the forecast (Cell 8).
z = train["y"].interpolate()
z = z - z.groupby(z.index.dayofweek).transform("mean")
adf_lvl = adfuller(z, regression="ct", autolag="AIC", maxlag=56)
adf_dif = adfuller(z.diff().dropna(), regression="c", autolag="AIC", maxlag=56)
kp = kpss(z, regression="ct", nlags="auto")
print(f"ADF  on log level: stat {adf_lvl[0]:.2f}, p {adf_lvl[1]:.4f}, lags {adf_lvl[2]}, 5% critical value {adf_lvl[4]['5%']:.2f}")
print(f"ADF  on first difference: stat {adf_dif[0]:.2f}, p {adf_dif[1]:.4f}")
print(f"KPSS on log level: stat {kp[0]:.3f}, p {kp[1]:.3f}, 5% critical value {kp[3]['5%']:.3f} (p table-based, 0.10 = 'at least 0.10')")
adf_rej, kpss_rej = adf_lvl[1] < 0.05, kp[1] < 0.05
print({(True, False): "-> ADF rejects a unit root, KPSS does not reject stationarity: trend-stationary, d = 0.",
       (True, True): "-> Both reject: no unit root, but the straight-line trend is imperfect (e.g. growth slowing). Use d = 0 with care.",
       (False, True): "-> ADF cannot reject a unit root and KPSS rejects stationarity: unit root, d = 1.",
       (False, False): "-> Neither rejects: the tests cannot tell; decide by residual checks and forecasts."}[(adf_rej, kpss_rej)])
D_ORDER = 0 if adf_rej else 1
print("Order of integration used: d =", D_ORDER)

# %% Cell 4 — Deterministic part mu_t: the calendar regression by OLS
# METHOD. Regress y_t on constant, trend and dummies (no lags yet: this step only estimates mu_t).
# Coefficients are in log points; exp(coef) - 1 is the % difference in sales when the dummy is 1, holding the
# others fixed. The residual of this regression is our estimate of x_t, the surprise.
# Standard errors: x_t is autocorrelated, which makes ordinary OLS standard errors too small. HAC (Newey-West)
# standard errors correct for that (here: up to 14 days of correlation). The coefficients themselves are fine.
# HOW TO READ THE TABLE. coef = effect in log points; P>|z| < 0.05 = significantly different from zero;
# [0.025 0.975] = 95% confidence interval. R^2 = share of the variation in log sales the calendar explains.
# Durbin-Watson well below 2 = positive autocorrelation in the residuals -> the AR part in Cell 6 is needed.
ols = sm.OLS(train["y"], X(train), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 14})
print(ols.summary())
show = ["t", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "m12", "payday", "after_payday", "holiday", "pre_xmas", "quake"]
ci = ols.conf_int().loc[show]
print("\nEffects in % = exp(coef) - 1 (trend: % per year; weekdays vs Monday; m12 = December vs January):")
print(pd.DataFrame({"coef": ols.params[show].round(3), "effect %": (100 * np.expm1(ols.params[show])).round(1),
                    "95% CI low": (100 * np.expm1(ci[0])).round(1), "95% CI high": (100 * np.expm1(ci[1])).round(1),
                    "p-value": ols.pvalues[show].round(3)}).to_string())
print(f"-> Payday itself: {100*np.expm1(ols.params['payday']):+.1f}% (p {ols.pvalues['payday']:.2f}); "
      f"1-3 days after payday: {100*np.expm1(ols.params['after_payday']):+.1f}% (p {ols.pvalues['after_payday']:.3f}).")
fig, ax = plt.subplots(2, 1, figsize=(12, 5.5), sharex=True)
ax[0].plot(train["y"], color="black", lw=0.5, label="log sales y_t")
ax[0].plot(ols.fittedvalues, color="#2C5F2D", lw=0.5, label="calendar fit mu_t")
ax[0].set_title("calendar regression: actual vs fitted")
ax[1].plot(ols.resid, color="#B85042", lw=0.5); ax[1].axhline(0, color="grey", lw=0.5)
ax[1].set_title("residual x_t = y_t - mu_t (the surprises the AR part will model)")
for a in ax: mark_quake(a)
ax[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(FIG + "4_fit_residuals.png", dpi=130)

# %% Cell 5 — Lag order p of the surprises x_t: ACF, PACF, AIC, BIC
# METHOD. ACF(k) = correlation of x_t with x_{t-k}. PACF(k) = the same, after removing the effect of lags 1..k-1
# (i.e. the k-th coefficient of an AR(k) fitted to x_t). Patterns:
#   AR(p): PACF cuts off after lag p, ACF decays gradually.   MA(q): ACF cuts off after q, PACF decays.
#   Spikes at 7, 14, 21: weekly structure left -> a seasonal (lag-7) term.
#   Bars inside the blue band (about +-2/sqrt(n)) are not significantly different from zero.
# ACF/PACF suggest candidates; information criteria choose formally. For p = 0..21 fit an AR(p) to x_t on the
# same sample and compute AIC = ln(sigma^2) + 2k/n and BIC = ln(sigma^2) + ln(n)k/n (k = number of AR terms).
# Lower is better. BIC penalises extra lags more (ln n = 7.3 here vs 2) and is consistent: it finds the true order
# in large samples. AIC tends to pick more lags. We take BIC (parsimony), then check it against the PACF.
# Store 3 GROCERY I result: PACF 0.41 at lag 1, 0.00 at lag 2, 0.11 at lag 3, nothing beyond; ACF decays gradually
#   (0.41, 0.17, 0.17, 0.12, ...) -> an AR pattern.
#   BIC picks p = 3, AIC p = 4. No weekly term needed (PACF(7) = 0.02, inside the band).
u = ols.resid.reindex(train.index)
u_c = u.interpolate().dropna()                                   # ACF/PACF need consecutive values
fig, ax = plt.subplots(1, 2, figsize=(12, 3.5))
plot_acf(u_c, lags=28, ax=ax[0], title="ACF of x_t (calendar-regression residual)")
plot_pacf(u_c, lags=28, ax=ax[1], title="PACF of x_t", method="ywm")
fig.tight_layout(); fig.savefig(FIG + "5_residual_acf_pacf.png", dpi=130)
print("ACF  lags 1-7:", acf(u_c, nlags=7)[1:].round(2).tolist())
print("PACF lags 1-7:", pacf(u_c, nlags=7, method="ywm")[1:].round(2).tolist(), "| band +-", round(2 / np.sqrt(len(u_c)), 3))
P_MAX = 21
lags = pd.concat({k: u.shift(k) for k in range(1, P_MAX + 1)}, axis=1)
common = pd.concat([u, lags], axis=1).dropna().index
n = len(common)
ic = []
for p in range(P_MAX + 1):
    rss = (sm.OLS(u.loc[common], lags.loc[common].iloc[:, :p]).fit().resid ** 2).sum() if p else (u.loc[common] ** 2).sum()
    ic.append([p, np.log(rss / n) + 2 * p / n, np.log(rss / n) + np.log(n) * p / n])
ic = pd.DataFrame(ic, columns=["p", "AIC", "BIC"]).set_index("p")
P_ORDER = int(ic["BIC"].idxmin())
print(ic.round(4).to_string())
print(f"-> AIC picks p = {ic['AIC'].idxmin()}, BIC picks p = {P_ORDER} (n = {n}). We use p = {P_ORDER}.")
pacf7 = pacf(u_c, nlags=7, method="ywm")[7]
WEEKLY = abs(pacf7) > 2 / np.sqrt(len(u_c))
print(f"-> PACF at lag 7 = {pacf7:.3f}: {'outside' if WEEKLY else 'inside'} the band, so "
      f"{'add' if WEEKLY else 'no'} weekly AR term.")

# %% Cell 6 — The final model: mu_t and AR(p) estimated jointly (maximum likelihood, Kalman filter)
# METHOD. SARIMAX estimates the dummy coefficients and phi_1..phi_p together. Missing days (25 Dec, 1 Jan) are
# handled by the Kalman filter — no values are invented. With d = 0 the constant and trend stay in the model.
# HOW TO READ. Dummy coefficients should be close to Cell 4 (they are the same mu_t). ar.L1..ar.Lp are the
# phi's: ar.L1 = 0.4 means 40% of yesterday's surprise carries over to today. sigma2 = variance of e_t.
# The block at the bottom summarises the residual checks of Cell 7.
def exog(f):
    """Regressors for SARIMAX; with d = 1 the constant and trend drop out (differencing removes them)."""
    return X(f) if D_ORDER == 0 else f[[c for c in X_COLS if c != "t"]]
SEASONAL = (1, 0, 0, 7) if WEEKLY else (0, 0, 0, 7)
start = np.r_[ols.params.values, [0.1] * (P_ORDER + int(WEEKLY)), ols.mse_resid] if D_ORDER == 0 else None
model = SARIMAX(train["y"], exog=exog(train), order=(P_ORDER, D_ORDER, 0), seasonal_order=SEASONAL).fit(
    start_params=start, disp=False, maxiter=500, method="lbfgs")
print(model.summary())
phi = [model.params[f"ar.L{k}"] for k in range(1, P_ORDER + 1)]
print(f"-> AR coefficients {np.round(phi, 3).tolist()}: a surprise fades within a few days "
      f"(sum of phi = {sum(phi):.2f}; the closer to 1, the longer it lasts).")

# %% Cell 7 — Residual analysis: is anything left that the model should have captured?
# METHOD. If the model is adequate, its residuals e_t behave like white noise. Four checks (also in the
# 4-panel figure):
#   1 Standardized residuals over time: no pattern, no periods of much larger swings.
#   2 Ljung-Box test, H0: no autocorrelation up to lag L. p > 0.05 -> fine. Rejection at 7/14/28 -> weekly
#     structure left.
#   3 Normality: histogram vs normal curve, Q-Q plot (points on the line = normal), Jarque-Bera test.
#     Fat tails (kurtosis > 3) mean extreme days happen more often than a normal distribution says -> the
#     model's prediction intervals will be too narrow.
#   4 Heteroskedasticity test H: ratio of residual variance in the last third vs the first third; p > 0.05 ->
#     constant variance (this is what taking logs was meant to achieve).
# Store 3 GROCERY I result: Ljung-Box p 0.37 (lag 7) but < 0.01 at 14 and 28: small leftover dependence.
#   Kurtosis about 5.6, Jarque-Bera p ~ 0: fat tails (holidays/events not in the dummies). H = 1.06, p 0.46:
#   constant variance — logs worked.
res = model.resid.iloc[1:].dropna()
lb = acorr_ljungbox(res, lags=[7, 14, 28])
jb_stat, jb_p, skew, kurt = sm.stats.jarque_bera(res)
het = model.test_heteroskedasticity(method="breakvar")[0]
print("Ljung-Box p-values (lags 7, 14, 28):", lb["lb_pvalue"].round(3).tolist(),
      "->", "no autocorrelation left" if (lb["lb_pvalue"] > 0.05).all() else "some autocorrelation left")
print(f"Jarque-Bera {jb_stat:.0f} (p {jb_p:.3g}), skew {skew:.2f}, kurtosis {kurt:.2f} ->",
      "close to normal" if jb_p > 0.05 else "fat tails: expect prediction intervals to be too narrow")
print(f"Heteroskedasticity H {het[0]:.2f} (p {het[1]:.2f}) ->", "constant variance" if het[1] > 0.05 else "variance changes over time")
fig = model.plot_diagnostics(figsize=(12, 7))
mark_quake(fig.axes[0])
fig.tight_layout(); fig.savefig(FIG + "7_residual_diagnostics.png", dpi=130)

# %% Cell 8 — 28-day forecast on the test window
# METHOD. Forecast log sales for the 28 test days using only the calendar of those days (known in advance) and
# the AR part. exp(forecast of log) is the MEDIAN forecast of sales — the right point forecast for absolute-error
# measures. Benchmark: seasonal naive = the last observed week repeated four times; a model should beat it.
# WAPE = sum|forecast - actual| / sum(actual): average error as % of sales. Bias = sum(forecast - actual) /
# sum(actual): + means over-forecasting. Coverage: share of actual days inside the 80% interval (should be ~80%).
fc = model.get_forecast(len(test), exog=exog(test))
out = pd.DataFrame({"actual": test["sales"], "model": np.exp(fc.predicted_mean),
                    "lo80": np.exp(fc.conf_int(alpha=0.2).iloc[:, 0]), "hi80": np.exp(fc.conf_int(alpha=0.2).iloc[:, 1]),
                    "seasonal naive": np.tile(train["sales"].iloc[-7:].values, 4)}, index=test.index)
score = {}
for m in ["model", "seasonal naive"]:
    err = out[m] - out["actual"]
    score[m] = (100 * err.abs().sum() / out["actual"].sum(), 100 * err.sum() / out["actual"].sum())
    print(f"{m:15s} WAPE {score[m][0]:5.1f}%   bias {score[m][1]:+5.1f}%")
cov = 100 * out["actual"].between(out["lo80"], out["hi80"]).mean()
print(f"80% interval coverage: {cov:.1f}%")
print(f"Mean daily sales: last 28 train days {train['sales'].iloc[-28:].mean():.0f} | test {test['sales'].mean():.0f} "
      f"| model forecast {out['model'].mean():.0f}")
print("-> The model", "beats" if score["model"][0] < score["seasonal naive"][0] else "does NOT beat",
      "the seasonal naive benchmark on this window.",
      "Its positive bias comes from the trend term: it extrapolates the 2013-2017 average growth while recent growth "
      "is slower (the KPSS warning in Cell 3)." if score["model"][1] > 5 else "")
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(df["sales"].loc["2017-05-15":"2017-07-18"], color="black", lw=1, label="train")
ax.plot(out["actual"], color="black", lw=1, ls="--", label="actual (test)")
ax.plot(out["model"], color="#2C5F2D", label="model"); ax.fill_between(out.index, out["lo80"], out["hi80"], color="#2C5F2D", alpha=0.15, label="80% interval")
ax.plot(out["seasonal naive"], color="#D9A441", lw=0.8, label="seasonal naive")
ax.legend(fontsize=8); ax.set_title("28-day forecast, 2017-07-19 .. 2017-08-15")
fig.tight_layout(); fig.savefig(FIG + "8_test_forecast.png", dpi=130)
out.to_csv(FIG + "test_forecast.csv")

# %% Cell 9 — Long horizon: what happens 90 days ahead?
# METHOD. For a stationary AR part (d = 0), the effect of today's surprise on day t+h shrinks like phi^h, so the
# forecast converges to the deterministic path mu_t (mean reversion — here to a moving mean: trend + calendar)
# and the prediction interval stops widening at the unconditional variance of x_t.
# With d = 1 there is no such path: the forecast stays at the last level (plus drift) and the interval keeps
# widening, roughly with sqrt(h).
# HOW TO READ. Green line on top of the red dashed calendar path after a few days = mean reversion. Interval
# width (hi/lo ratio) that stops growing = stationary. The trend keeps the path rising for as long as we forecast:
# a deterministic trend is extrapolated forever, which is its main risk.
# Store 3 GROCERY I result: the forecast joins the calendar path within about a week; the 80% band ratio goes
#   1.34 (day 1) -> 1.38 (day 7) and stays 1.38 at days 28 and 90.
hist = df.loc[:"2017-08-15"]
full = SARIMAX(hist["y"], exog=exog(hist), order=(P_ORDER, D_ORDER, 0), seasonal_order=SEASONAL).fit(
    start_params=model.params.values, disp=False, maxiter=500, method="lbfgs")
fc90 = full.get_forecast(len(future), exog=exog(future))
mid, band = np.exp(fc90.predicted_mean), np.exp(fc90.conf_int(alpha=0.2))
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(df["sales"].loc["2017-05-01":"2017-08-15"], color="black", lw=0.8, label="actual")
ax.plot(mid, color="#2C5F2D", label="forecast")
ax.fill_between(future.index, band.iloc[:, 0], band.iloc[:, 1], color="#2C5F2D", alpha=0.15, label="80% interval")
if D_ORDER == 0:
    ax.plot(future.index, np.exp(exog(future) @ full.params[exog(hist).columns]), color="#B85042", lw=0.8, ls="--",
            label="calendar path exp(mu_t)")
ax.legend(fontsize=8); ax.set_title("90-day forecast after the data end (2017-08-16 .. 2017-11-13)")
fig.tight_layout(); fig.savefig(FIG + "9_forecast_90d.png", dpi=130)
width = (band.iloc[:, 1] / band.iloc[:, 0]).values
print("80% interval width (hi/lo) at horizon 1, 7, 28, 90 days:", [round(float(width[i]), 3) for i in (0, 6, 27, 89)])
print("-> Interval stops widening and the forecast sits on the calendar path: mean reversion (d = 0)."
      if D_ORDER == 0 and width[89] - width[27] < 0.01 else "-> Interval keeps widening: no mean reversion.")
