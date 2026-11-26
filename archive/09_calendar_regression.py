# %% Cell 1 — Calendar design
# Why: Step 3 of PLAN.md. Step 2 found both series trend-stationary (ADF rejects a unit root,
# KPSS does not reject stationarity, under both gap fills), so a regression in log levels with
# deterministic terms is valid. Terms and why they are in:
#   t                linear trend (Step 1: rising level)
#   weekday, month   weekly and annual seasonality as dummies (Step 1: stable weekday shape, December peaks)
#   m15              days 1-5 of the month (month-start pay effect; Codex 06/07)
#   quake            2016-04-17..22, the relief-buying surge after the earthquake (visible spike)
#   nat_off          national day off (Holiday/Transfer/Bridge)  } added because the largest
#   pre_xmas         21-24 December                              } residuals fell on these days
# Missing days (25 Dec, 1 Jan, partial-store dates) drop out of OLS.
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf
warnings.filterwarnings("ignore", module="statsmodels")

y = pd.read_csv("outputs/series_daily.csv", parse_dates=["date"], index_col="date")
panel = pd.read_parquet("outputs/panel.parquet",
                        columns=["date", "family", "store_nbr", "onpromotion", "hol_national_off", "split"])
panel = panel[panel["split"] == "train"]

d = pd.DataFrame(index=y.index)
d["t"] = np.arange(len(d)) / 365.25                                  # years since start
d["wd"] = pd.Categorical(d.index.day_name().str[:3], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
d["month"] = d.index.month.astype(str)
d["year"] = d.index.year.astype(str)
d["m15"] = (d.index.day <= 5).astype(int)
d["quake"] = ((d.index >= "2016-04-17") & (d.index <= "2016-04-22")).astype(int)
d["nat_off"] = panel.groupby("date")["hol_national_off"].max().reindex(d.index, fill_value=False).astype(int)
d["pre_xmas"] = ((d.index.month == 12) & d.index.day.isin([21, 22, 23, 24])).astype(int)
print("Distinct dates identifying each special-day term:",
      d[["m15", "quake", "nat_off", "pre_xmas"]].sum().to_dict())

formula = "ly ~ t + C(wd) + C(month) + m15 + quake + nat_off + pre_xmas"
hac = {"cov_type": "HAC", "cov_kwds": {"maxlags": 28}}              # 4 weeks of residual dependence

# %% Cell 2 — Fit for both series; robust (HAC) Wald tests per block
fits = {}
for c in y:
    d["ly"] = np.log(y[c])
    fits[c] = smf.ols(formula, data=d, missing="drop").fit(**hac)

blocks = {"weekday": "C(wd)", "month": "C(month)"}
rows = []
for c, r in fits.items():
    for name, prefix in blocks.items():
        terms = [p for p in r.params.index if p.startswith(prefix)]
        w = r.wald_test(" = 0, ".join(terms) + " = 0", scalar=True)
        rows.append([c, name + " (joint)", len(terms), round(float(w.statistic), 1), f"{float(w.pvalue):.1e}"])
print("Robust Wald tests, H0: all dummies in the block are zero")
print(pd.DataFrame(rows, columns=["series", "block", "df", "stat", "p"]).to_string(index=False), "\n")

# Effects in % (exp(b)-1) with 95% HAC confidence intervals
show = ["C(wd)[T.Tue]", "C(wd)[T.Wed]", "C(wd)[T.Thu]", "C(wd)[T.Fri]", "C(wd)[T.Sat]", "C(wd)[T.Sun]",
        "t", "m15", "quake", "nat_off", "pre_xmas"]
table = {}
for c, r in fits.items():
    ci = r.conf_int().loc[show]
    table[c] = [f"{100*(np.exp(r.params[k])-1):+.1f} [{100*(np.exp(ci.loc[k, 0])-1):+.1f}, {100*(np.exp(ci.loc[k, 1])-1):+.1f}]"
                for k in show]
labels = ["Tue vs Mon", "Wed vs Mon", "Thu vs Mon", "Fri vs Mon", "Sat vs Mon", "Sun vs Mon",
          "trend per year", "days 1-5", "quake surge", "national day off", "21-24 Dec"]
print("Effects in % (95% HAC CI):")
print(pd.DataFrame(table, index=labels).to_string())
print("\nR2:", {c: round(r.rsquared, 3) for c, r in fits.items()},
      "| residual autocorrelation lag 1 / lag 7:",
      {c: (round(r.resid.autocorr(1), 2), round(r.resid.autocorr(7), 2)) for c, r in fits.items()})

# One figure: weekday effects with confidence intervals, both series
fig, ax = plt.subplots(figsize=(7, 4))
for k, (c, r) in enumerate(fits.items()):
    ci = r.conf_int().loc[show[:6]]
    est = 100 * (np.exp(r.params[show[:6]]) - 1)
    lo, hi = 100 * (np.exp(ci[0]) - 1), 100 * (np.exp(ci[1]) - 1)
    xpos = np.arange(6) + (k - 0.5) * 0.25
    ax.errorbar(xpos, est, yerr=[est - lo, hi - est], fmt="o", capsize=3, label=c)
ax.set_xticks(range(6), ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
ax.axhline(0, color="grey", lw=0.5)
ax.set_ylabel("% vs Monday (95% HAC CI)")
ax.legend()
ax.set_title("Weekday effects from the calendar regression")
fig.tight_layout()
fig.savefig("outputs/fig_step3_weekday_effects.png", dpi=120)

# %% Cell 3 — Is the weekday pattern stable over the years? (weekday x year interactions)
# Motivated by Step 1: the MEATS Friday profile rises from about +11% (2013) to +37% (2017).
for c in y:
    d["ly"] = np.log(y[c])
    r = smf.ols(formula + " + C(wd):C(year)", data=d, missing="drop").fit(**hac)
    inter = [p for p in r.params.index if ":C(year)" in p]
    w = r.wald_test(" = 0, ".join(inter) + " = 0", scalar=True)
    print(f"{c}: weekday x year interactions, robust Wald stat {float(w.statistic):.1f}, "
          f"df {len(inter)}, p = {float(w.pvalue):.1e}")

# %% Cell 4 — MEATS: how much of the Friday effect goes with the promotion count?
# A conditional check, not a causal estimate: promotion timing may itself follow expected demand.
# Promotion counts are not available as a known schedule at the forecast origin, so this term
# does not enter the forecasting models. Promotions are counted in the same 40 stores as sales,
# per 1,000 promoted items. NOTE: onpromotion is 0 throughout 2013 (likely not yet recorded).
fixed_stores = pd.read_csv("outputs/fixed_stores.csv")["store_nbr"]
promo = (panel[(panel["family"] == "MEATS") & panel["store_nbr"].isin(fixed_stores)]
         .groupby("date")["onpromotion"].sum().reindex(d.index))
print("\nMean promoted MEATS items, Fridays vs other days, by year:")
print(pd.DataFrame({"Friday": promo[promo.index.dayofweek == 4].groupby(lambda x: x.year).mean(),
                    "other days": promo[promo.index.dayofweek != 4].groupby(lambda x: x.year).mean()})
        .round(0).T.to_string())
d["promo_k"] = promo / 1000
d["ly"] = np.log(y["meats"])
for label, f in [("without promotion", formula), ("with promoted items", formula + " + promo_k")]:
    base = smf.ols(f, data=d, missing="drop").fit(**hac)
    full = smf.ols(f + " + C(wd):C(year)", data=d, missing="drop").fit(**hac)
    inter = [p for p in full.params.index if ":C(year)" in p]
    w = full.wald_test(" = 0, ".join(inter) + " = 0", scalar=True)
    fri, lo, hi = 100 * (np.exp([base.params["C(wd)[T.Fri]"], *base.conf_int().loc["C(wd)[T.Fri]"]]) - 1)
    extra = ""
    if "promo_k" in f:
        b, (plo, phi) = base.params["promo_k"], base.conf_int().loc["promo_k"]
        extra = f", +1,000 promoted items: {100*(np.exp(b)-1):+.1f}% [{100*(np.exp(plo)-1):+.1f}, {100*(np.exp(phi)-1):+.1f}]"
    print(f"MEATS {label}: Friday {fri:+.1f}% [{lo:+.1f}, {hi:+.1f}], "
          f"weekday x year Wald {float(w.statistic):.1f} (p = {float(w.pvalue):.1e}){extra}")
