# %% Cell 1 — Identification: what dynamics are left after the calendar regression?
# Why: Step 4 of PLAN.md. Step 3's residuals are autocorrelated (lag 1: 0.37 GROCERY I, 0.24
# MEATS), so the HAC-OLS fit is valid for the coefficients but leaves predictable dynamics.
# Box-Jenkins: look at the residual ACF/PACF, then model them as ARMA errors.
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
warnings.filterwarnings("ignore")

# Calendar design from 09_calendar_regression.py, as a numeric matrix (state-space models need one)
exec(open("09_calendar_regression.py").read().split("# %% Cell 2")[0])
X = pd.get_dummies(d[["wd", "month"]], drop_first=True).astype(float)
X[["t", "m15", "quake", "nat_off", "pre_xmas"]] = d[["t", "m15", "quake", "nat_off", "pre_xmas"]]
X.insert(0, "const", 1.0)
y = y.asfreq("D")

fig, ax = plt.subplots(2, 2, figsize=(11, 6))
ols = {}
for j, c in enumerate(y):
    ols[c] = sm.OLS(np.log(y[c]), X, missing="drop").fit()
    e = ols[c].resid.reindex(y.index).interpolate().dropna()  # plotting only: ACF needs consecutive days
    plot_acf(e, lags=28, ax=ax[0, j], title=f"{c}: ACF of calendar-regression residuals")
    plot_pacf(e, lags=28, ax=ax[1, j], title=f"{c}: PACF", method="ywm")
fig.tight_layout()
fig.savefig("outputs/fig_step4_residual_acf.png", dpi=120)

# %% Cell 2 — Regression with ARMA errors (deterministic trend and seasonality + stationary errors)
# Small candidate set suggested by the ACF/PACF: short ARMA, with or without a lag-7 AR term for
# the weekly dependence left over. Missing days are handled by the Kalman filter. Start values
# from OLS (the optimiser otherwise stalls with 25 regressors). Chosen by AIC (same data, same d).
candidates = [((1, 0, 0), (0, 0, 0, 7)), ((1, 0, 1), (0, 0, 0, 7)), ((2, 0, 1), (0, 0, 0, 7)),
              ((1, 0, 0), (1, 0, 0, 7)), ((1, 0, 1), (1, 0, 0, 7))]
choice, rows = {}, []
for c in y:
    ly = np.log(y[c])
    best = None
    for order, sorder in candidates:
        n_arma = order[0] + order[2] + sorder[0]
        start = np.r_[ols[c].params.values, [0.1] * n_arma, ols[c].mse_resid]
        r = SARIMAX(ly, exog=X, order=order, seasonal_order=sorder).fit(
            start_params=start, disp=False, maxiter=500, method="lbfgs")
        rows.append([c, f"{order}x{sorder[:3]}", round(r.aic, 1)])
        if best is None or r.aic < best[0]:
            best = (r.aic, order, sorder, r)
    choice[c] = best
print(pd.DataFrame(rows, columns=["series", "ARMA errors (p,d,q)x(P,D,Q)7", "AIC"]).to_string(index=False), "\n")

# %% Cell 3 — Univariate benchmark: seasonal ARIMA with a unit root and a weekly unit root
# The "airline" model (0,1,1)x(0,1,1)7 treats trend and weekly pattern as stochastic. Step 2 said
# the series are trend-stationary; if so, the weekly difference is too much and the seasonal MA
# should come out close to -1 (it then nearly cancels the difference). Checked here, not assumed.
summary = []
for c in y:
    ly = np.log(y[c])
    aic, order, sorder, reg = choice[c]
    air = SARIMAX(ly, order=(0, 1, 1), seasonal_order=(0, 1, 1, 7)).fit(disp=False)
    for name, r, skip in [(f"calendar regression + ARMA{order}x{sorder[:3]}", reg, 0),
                          ("airline (0,1,1)x(0,1,1)7", air, 8)]:
        lb = acorr_ljungbox(r.resid.iloc[skip:].dropna(), lags=[7, 14, 28])
        arma = {k: round(v, 3) for k, v in r.params.items() if k.startswith(("ar.", "ma."))}
        summary.append([c, name, arma, round(float(np.sqrt(r.params["sigma2"])), 3),
                        lb["lb_stat"].round(0).astype(int).tolist(), lb["lb_pvalue"].round(3).tolist()])
print(pd.DataFrame(summary, columns=["series", "model", "ARMA coefficients", "residual SD (log)",
                                     "Ljung-Box stat (7,14,28)", "p"]).to_string(index=False))

pd.DataFrame([[c, *choice[c][1], *choice[c][2][:3]] for c in y],
             columns=["series", "p", "d", "q", "P", "D", "Q"]).to_csv("outputs/arma_choice.csv", index=False)
