#!/usr/bin/env python3
"""Freshflow Step 1: structural data and time-series audit.

Run from the repository root with::

    .venv/bin/python scripts/step1_data_audit.py

This script is deliberately diagnostic. It does not alter, impute, filter, or
reindex the source observations.
"""

from __future__ import annotations

from pathlib import Path
import warnings

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs" / "step1_audit"

FILES = {
    "train": "train.csv",
    "test": "test.csv",
    "stores": "stores.csv",
    "holidays_events": "holidays_events.csv",
    "oil": "oil.csv",
    "transactions": "transactions.csv",
    "sample_submission": "sample_submission.csv",
}

BUSINESS_KEYS = {
    "train": ["date", "store_nbr", "family"],
    "test": ["date", "store_nbr", "family"],
    "stores": ["store_nbr"],
    "holidays_events": ["date", "type", "locale", "locale_name", "description", "transferred"],
    "oil": ["date"],
    "transactions": ["date", "store_nbr"],
    "sample_submission": ["id"],
}

DATE_COLUMNS = {
    "train": "date",
    "test": "date",
    "holidays_events": "date",
    "oil": "date",
    "transactions": "date",
}


def read_tables() -> dict[str, pd.DataFrame]:
    """Read every supplied CSV, using compact dtypes for the large tables."""
    missing = [name for name in FILES.values() if not (DATA_DIR / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing required data files: {', '.join(missing)}")

    tables: dict[str, pd.DataFrame] = {}
    tables["train"] = pd.read_csv(
        DATA_DIR / FILES["train"],
        dtype={
            "id": "int32",
            "store_nbr": "int16",
            "family": "category",
            "sales": "float32",
            "onpromotion": "int16",
        },
        parse_dates=["date"],
    )
    tables["test"] = pd.read_csv(
        DATA_DIR / FILES["test"],
        dtype={
            "id": "int32",
            "store_nbr": "int16",
            "family": "category",
            "onpromotion": "int16",
        },
        parse_dates=["date"],
    )
    tables["stores"] = pd.read_csv(
        DATA_DIR / FILES["stores"],
        dtype={"store_nbr": "int16", "city": "category", "state": "category", "type": "category", "cluster": "int16"},
    )
    tables["holidays_events"] = pd.read_csv(
        DATA_DIR / FILES["holidays_events"], parse_dates=["date"]
    )
    tables["oil"] = pd.read_csv(DATA_DIR / FILES["oil"], parse_dates=["date"])
    tables["transactions"] = pd.read_csv(
        DATA_DIR / FILES["transactions"],
        dtype={"store_nbr": "int16", "transactions": "int32"},
        parse_dates=["date"],
    )
    tables["sample_submission"] = pd.read_csv(
        DATA_DIR / FILES["sample_submission"], dtype={"id": "int32", "sales": "float32"}
    )
    return tables


def make_table_overview(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, df in tables.items():
        date_col = DATE_COLUMNS.get(name)
        keys = BUSINESS_KEYS[name]
        rows.append(
            {
                "table": name,
                "file_name": FILES[name],
                "rows": len(df),
                "columns": len(df.columns),
                "date_min": df[date_col].min().date().isoformat() if date_col and len(df) else "",
                "date_max": df[date_col].max().date().isoformat() if date_col and len(df) else "",
                "missing_cells": int(df.isna().sum().sum()),
                "duplicate_rows": int(df.duplicated().sum()),
                "duplicate_business_keys": int(df.duplicated(keys, keep=False).sum()),
                "business_key": " + ".join(keys),
            }
        )
    return pd.DataFrame(rows)


def longest_true_run(values: pd.Series) -> int:
    arr = values.to_numpy(dtype=bool, copy=False)
    if not arr.any():
        return 0
    changes = np.diff(np.r_[False, arr, False].astype(np.int8))
    starts = np.flatnonzero(changes == 1)
    ends = np.flatnonzero(changes == -1)
    return int((ends - starts).max())


def lag7_calendar_corr(group: pd.DataFrame) -> float:
    s = pd.Series(group["sales"].to_numpy(dtype="float64"), index=group["date"])
    left, right = s.align(s.shift(freq="7D"), join="inner")
    valid = left.notna() & right.notna()
    if valid.sum() < 3 or left[valid].nunique() < 2 or right[valid].nunique() < 2:
        return np.nan
    return float(left[valid].corr(right[valid]))


def make_series_quality(train: pd.DataFrame) -> pd.DataFrame:
    key = ["store_nbr", "family"]
    train = train.sort_values(key + ["date"], kind="stable")
    grouped = train.groupby(key, observed=True, sort=True)
    positive = train[train["sales"] > 0]
    positive_grouped = positive.groupby(key, observed=True, sort=True)

    result = grouped.agg(
        total_calendar_observations=("date", "size"),
        first_date=("date", "min"),
        last_date=("date", "max"),
        positive_day_count=("sales", lambda x: int((x > 0).sum())),
        zero_sales_share=("sales", lambda x: float((x == 0).mean())),
        total_sales=("sales", "sum"),
        mean_sales=("sales", "mean"),
        median_sales=("sales", "median"),
        std_sales=("sales", "std"),
        maximum_sales=("sales", "max"),
        p95_sales=("sales", lambda x: x.quantile(0.95)),
        p99_sales=("sales", lambda x: x.quantile(0.99)),
        fractional_sales_share=("sales", lambda x: float((np.abs(x - np.round(x)) > 1e-6).mean())),
        distinct_sales_values=("sales", "nunique"),
    )
    result = result.join(
        positive_grouped.agg(
            first_positive_sales_date=("date", "min"),
            last_positive_sales_date=("date", "max"),
            positive_sales_p95=("sales", lambda x: x.quantile(0.95)),
        ),
        how="left",
    )

    max_date = train["date"].max()
    recent_start = max_date - pd.Timedelta(days=89)
    prior_start = recent_start - pd.Timedelta(days=90)
    recent = train[train["date"] >= recent_start].groupby(key, observed=True, sort=True)
    prior = train[(train["date"] >= prior_start) & (train["date"] < recent_start)].groupby(
        key, observed=True, sort=True
    )
    result = result.join(
        recent.agg(
            recent_90_day_mean=("sales", "mean"),
            recent_90_day_zero_share=("sales", lambda x: float((x == 0).mean())),
            recent_90_positive_days=("sales", lambda x: int((x > 0).sum())),
        ),
        how="left",
    ).join(
        prior.agg(
            prior_90_day_mean=("sales", "mean"),
            prior_90_day_zero_share=("sales", lambda x: float((x == 0).mean())),
            prior_90_positive_days=("sales", lambda x: int((x > 0).sum())),
        ),
        how="left",
    )

    denominator = result["prior_90_day_mean"].astype(float)
    numerator = result["recent_90_day_mean"].astype(float)
    result["recent_prior_level_ratio"] = np.select(
        [denominator > 0, (denominator == 0) & (numerator > 0)],
        [numerator / denominator.replace(0, np.nan), np.inf],
        default=np.nan,
    )
    result["robust_spike_ratio"] = result["maximum_sales"] / result["positive_sales_p95"].replace(0, np.nan)

    zero_runs = grouped["sales"].apply(lambda x: longest_true_run(x == 0), include_groups=False)
    zero_runs.name = "longest_consecutive_zero_run"
    lag7 = grouped.apply(lag7_calendar_corr, include_groups=False)
    lag7.name = "lag_7_autocorrelation"
    result = result.join(zero_runs).join(lag7)

    # Activity within the commercial span avoids calling pre-opening zeros intermittent.
    span_stats = []
    for series_key, group in grouped:
        positive_mask = group["sales"].to_numpy() > 0
        if positive_mask.any():
            indices = np.flatnonzero(positive_mask)
            active_span = group.iloc[indices[0] : indices[-1] + 1]
            span_zero_share = float((active_span["sales"] == 0).mean())
        else:
            span_zero_share = np.nan
        span_stats.append((*series_key, span_zero_share))
    span_df = pd.DataFrame(span_stats, columns=key + ["active_span_zero_share"]).set_index(key)
    result = result.join(span_df)

    result["all_zero"] = result["positive_day_count"] == 0
    result["over_90pct_zero"] = result["zero_sales_share"] > 0.90
    result["constant"] = result["distinct_sales_values"] <= 1
    result["newly_active"] = (
        result["first_positive_sales_date"].notna()
        & (result["first_positive_sales_date"] >= max_date - pd.Timedelta(days=364))
    )
    result["recently_dormant"] = (
        (result["positive_day_count"] > 0)
        & (result["recent_90_positive_days"] == 0)
        & (result["last_positive_sales_date"] < recent_start)
    )
    ratio = result["recent_prior_level_ratio"]
    result["large_level_shift"] = (
        (result["recent_90_positive_days"] >= 15)
        & (result["prior_90_positive_days"] >= 15)
        & ((ratio >= 3.0) | (ratio <= 1.0 / 3.0))
    )
    result["extreme_spike"] = (
        (result["positive_day_count"] >= 10) & (result["robust_spike_ratio"] >= 8.0)
    )
    result["intermittent"] = (
        (result["positive_day_count"] > 0) & (result["active_span_zero_share"] >= 0.20)
    )
    result["continuously_active"] = (
        (result["positive_day_count"] > 0) & (result["active_span_zero_share"] <= 0.01)
    )

    result = result.reset_index()
    result["family"] = result["family"].astype(str)
    result = result.drop(columns=["distinct_sales_values", "positive_sales_p95"])
    date_cols = ["first_date", "last_date", "first_positive_sales_date", "last_positive_sales_date"]
    for col in date_cols:
        result[col] = result[col].dt.strftime("%Y-%m-%d")
    return result


def make_bucket_summary(series: pd.DataFrame) -> pd.DataFrame:
    definitions = [
        ("all_series", pd.Series(True, index=series.index), "All store-family series"),
        ("all_zero", series["all_zero"], "No positive sales on any supplied date"),
        ("over_90pct_zero", series["over_90pct_zero"], "More than 90% of supplied dates have zero sales"),
        ("constant", series["constant"], "Only one distinct sales value"),
        ("newly_active", series["newly_active"], "First positive sale occurs in the final 365 calendar days"),
        ("recently_dormant", series["recently_dormant"], "Previously positive but no positive sale in the final 90 days"),
        ("intermittent", series["intermittent"], "At least 20% zeros between first and last positive sale"),
        ("continuously_active", series["continuously_active"], "At most 1% zeros between first and last positive sale"),
        ("large_level_shift", series["large_level_shift"], "Recent/prior 90-day mean ratio outside [1/3, 3], with >=15 positive days in each window"),
        ("extreme_spike", series["extreme_spike"], "Maximum is at least 8x the positive-sales p95, with >=10 positive days"),
    ]
    total_sales = float(series["total_sales"].sum())
    rows = []
    for group, mask, definition in definitions:
        mask = mask.fillna(False).astype(bool)
        sales = float(series.loc[mask, "total_sales"].sum())
        rows.append(
            {
                "diagnostic_group": group,
                "definition": definition,
                "series_count": int(mask.sum()),
                "series_share": float(mask.mean()),
                "total_sales": sales,
                "sales_share": sales / total_sales if total_sales else np.nan,
                "exclusive_group": False,
            }
        )
    return pd.DataFrame(rows)


def make_date_quality(train: pd.DataFrame) -> pd.DataFrame:
    by_date = train.groupby("date", sort=True, observed=True).agg(
        total_sales=("sales", "sum"),
        active_series=("sales", lambda x: int((x > 0).sum())),
        zero_series_share=("sales", lambda x: float((x == 0).mean())),
        active_stores=("store_nbr", lambda x: int(x[train.loc[x.index, "sales"] > 0].nunique())),
        promotion_coverage=("onpromotion", lambda x: float((x > 0).mean())),
    )
    # Same-weekday centered baseline handles broad trend and weekly seasonality.
    by_date["weekday"] = by_date.index.dayofweek
    by_date["same_weekday_13week_median_sales"] = by_date.groupby("weekday")["total_sales"].transform(
        lambda x: x.rolling(13, center=True, min_periods=7).median()
    )
    ratio = by_date["total_sales"] / by_date["same_weekday_13week_median_sales"].replace(0, np.nan)
    log_ratio = np.log(ratio.where(ratio > 0))
    center = float(log_ratio.median())
    mad = float((log_ratio - center).abs().median())
    robust_z = (log_ratio - center) / (1.4826 * mad) if mad > 0 else pd.Series(np.nan, index=log_ratio.index)
    by_date["robust_activity_z"] = robust_z
    by_date["unusually_low_activity"] = robust_z < -6.0
    by_date["unusually_high_activity"] = robust_z > 6.0
    return by_date.reset_index().drop(columns="weekday")


def make_store_lifecycle(
    train: pd.DataFrame, stores: pd.DataFrame, transactions: pd.DataFrame
) -> pd.DataFrame:
    max_date = train["date"].max()
    recent_start = max_date - pd.Timedelta(days=89)
    store_sales = train.groupby(["store_nbr", "date"], observed=True, sort=True)["sales"].sum().reset_index()
    positive = store_sales[store_sales["sales"] > 0]
    life = positive.groupby("store_nbr", observed=True).agg(
        first_positive_sales_date=("date", "min"), last_positive_sales_date=("date", "max")
    )
    recent = store_sales[store_sales["date"] >= recent_start].groupby("store_nbr", observed=True).agg(
        recent_90_total_sales=("sales", "sum"),
        recent_90_active_days=("sales", lambda x: int((x > 0).sum())),
    )
    trans = transactions.groupby("store_nbr", observed=True).agg(
        first_transaction_date=("date", "min"),
        last_transaction_date=("date", "max"),
        transaction_observation_days=("date", "size"),
    )
    result = stores.set_index("store_nbr").join(trans).join(life).join(recent).reset_index()

    def note(row: pd.Series) -> str:
        first = row["first_positive_sales_date"]
        if pd.isna(first):
            return "no positive sales in training"
        parts = []
        if first <= train["date"].min() + pd.Timedelta(days=7):
            parts.append("active at dataset start")
        else:
            parts.append(f"positive sales begin later ({first.date().isoformat()})")
        if row["recent_90_active_days"] == 0:
            parts.append("no positive sales in final 90 days")
        elif row["recent_90_active_days"] < 80:
            parts.append("some inactive days in final 90 days")
        else:
            parts.append("active through recent period")
        return "; ".join(parts)

    result["lifecycle_note"] = result.apply(note, axis=1)
    for col in [
        "first_transaction_date",
        "last_transaction_date",
        "first_positive_sales_date",
        "last_positive_sales_date",
    ]:
        result[col] = pd.to_datetime(result[col]).dt.strftime("%Y-%m-%d")
    return result


def finding(table: str, severity: str, check: str, value: object, details: str) -> dict[str, object]:
    return {"table": table, "severity": severity, "check": check, "value": value, "details": details}


def make_auxiliary_findings(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    train, test = tables["train"], tables["test"]
    stores, holidays = tables["stores"], tables["holidays_events"]
    oil, transactions = tables["oil"], tables["transactions"]
    sample = tables["sample_submission"]
    rows: list[dict[str, object]] = []

    train_stores, train_families = set(train["store_nbr"]), set(train["family"].astype(str))
    rows.append(finding("stores", "ok" if not stores.isna().any().any() else "warning", "missing cells", int(stores.isna().sum().sum()), "Store metadata missing-cell count."))
    rows.append(finding("stores", "ok" if set(stores["store_nbr"]) == train_stores else "error", "store coverage vs train", len(set(stores["store_nbr"]) & train_stores), f"Metadata rows cover {len(train_stores)} training stores; extras={sorted(set(stores['store_nbr']) - train_stores)}; missing={sorted(train_stores - set(stores['store_nbr']))}."))
    rows.append(finding("stores", "ok", "metadata cardinality", f"{stores['city'].nunique()} cities; {stores['state'].nunique()} states; {stores['type'].nunique()} types; {stores['cluster'].nunique()} clusters", "Categorical metadata provide multiple store groupings; no ordinal meaning should be assumed for cluster labels."))

    holiday_date_duplicates = int(holidays.duplicated(["date"], keep=False).sum())
    rows.append(finding("holidays_events", "info", "multiple records per date", holiday_date_duplicates, "Rows on dates having more than one holiday/event record; this can be legitimate across locales and must not be collapsed blindly."))
    rows.append(finding("holidays_events", "info", "transferred records", int(holidays["transferred"].sum()), "Transferred holidays need interpretation alongside Transfer records; the source flag is not a direct closure indicator."))
    out_of_train_holidays = int(((holidays["date"] < train["date"].min()) | (holidays["date"] > train["date"].max())).sum())
    rows.append(finding("holidays_events", "info", "outside training date range", out_of_train_holidays, "Holiday/event rows outside the training sales period."))

    oil_calendar = pd.date_range(oil["date"].min(), oil["date"].max(), freq="D")
    rows.append(finding("oil", "warning" if oil["dcoilwtico"].isna().any() else "ok", "missing price values", int(oil["dcoilwtico"].isna().sum()), "Explicit NA values in the oil price column; no imputation is performed."))
    rows.append(finding("oil", "info", "calendar dates absent", int(len(oil_calendar.difference(oil["date"]))), "Oil is not a daily calendar-complete series (weekends/market closures are expected contributors)."))
    rows.append(finding("oil", "ok" if not oil.duplicated("date").any() else "error", "duplicate dates", int(oil.duplicated("date", keep=False).sum()), "Oil date-key duplication count."))

    rows.append(finding("transactions", "ok" if not transactions.duplicated(["date", "store_nbr"]).any() else "error", "duplicate store-date keys", int(transactions.duplicated(["date", "store_nbr"], keep=False).sum()), "Transaction table business-key duplication count."))
    rows.append(finding("transactions", "warning" if (transactions["transactions"] <= 0).any() else "ok", "nonpositive transactions", int((transactions["transactions"] <= 0).sum()), "Rows with zero or negative transaction counts."))
    train_store_dates = train[["date", "store_nbr"]].drop_duplicates()
    merged = train_store_dates.merge(transactions[["date", "store_nbr"]], how="left", indicator=True)
    rows.append(finding("transactions", "info", "training store-dates without transaction row", int((merged["_merge"] == "left_only").sum()), "Absence may reflect pre-opening periods or closures and is not automatically missing data."))

    expected_test_rows = test["date"].nunique() * len(train_stores) * len(train_families)
    rows.append(finding("test", "ok" if len(test) == expected_test_rows and not test.duplicated(["date", "store_nbr", "family"]).any() else "error", "date-store-family grid", f"{len(test)}/{expected_test_rows}", "Observed versus expected rows from test dates x training stores x training families."))
    rows.append(finding("test", "ok" if test["date"].min() > train["date"].max() else "error", "temporal separation from train", f"{train['date'].max().date()} -> {test['date'].min().date()}", "Last training date and first test date."))
    rows.append(finding("test", "ok" if set(test["store_nbr"]) == train_stores and set(test["family"].astype(str)) == train_families else "error", "key domains match train", len(test), "Test store and family domains compared with train."))

    id_match = sample["id"].equals(test["id"].reset_index(drop=True))
    rows.append(finding("sample_submission", "ok" if len(sample) == len(test) and id_match else "error", "IDs align with test", bool(id_match), "Row count and ordered IDs compared with test."))
    rows.append(finding("sample_submission", "info", "placeholder sales distribution", f"unique={sample['sales'].nunique()}, zero_share={(sample['sales'] == 0).mean():.3f}", "Submission values are a template, not observed outcomes."))
    rows.append(finding("sample_submission", "ok" if not sample["id"].duplicated().any() else "error", "duplicate IDs", int(sample["id"].duplicated(keep=False).sum()), "Submission identifier duplication count."))
    return pd.DataFrame(rows)


def format_examples(series: pd.DataFrame, mask: pd.Series, sort_col: str, n: int = 8) -> str:
    subset = series.loc[mask].sort_values(sort_col, ascending=False).head(n)
    if subset.empty:
        return "None."
    items = []
    for row in subset.itertuples():
        items.append(
            f"store {row.store_nbr} / {row.family} "
            f"(zero share {row.zero_sales_share:.1%}, total {row.total_sales:,.1f}, max {row.maximum_sales:,.1f})"
        )
    return "; ".join(items) + "."


def write_summary(
    tables: dict[str, pd.DataFrame],
    overview: pd.DataFrame,
    series: pd.DataFrame,
    buckets: pd.DataFrame,
    dates: pd.DataFrame,
    stores: pd.DataFrame,
    aux: pd.DataFrame,
) -> None:
    train = tables["train"]
    observed_dates = pd.DatetimeIndex(train["date"].drop_duplicates().sort_values())
    full_calendar = pd.date_range(observed_dates.min(), observed_dates.max(), freq="D")
    missing_dates = full_calendar.difference(observed_dates)
    per_date_keys = train.groupby("date", observed=True).size()
    expected_keys = train["store_nbr"].nunique() * train["family"].nunique()
    incomplete_supplied_dates = per_date_keys[per_date_keys != expected_keys]
    uniform_counts = series["total_calendar_observations"].nunique() == 1
    low_dates = dates[dates["unusually_low_activity"]].sort_values("robust_activity_z").head(10)
    high_dates = dates[dates["unusually_high_activity"]].sort_values("robust_activity_z", ascending=False).head(10)

    def date_lines(frame: pd.DataFrame) -> str:
        if frame.empty:
            return "None under the stated rule."
        return "; ".join(
            f"{r.date.date().isoformat()} (sales {r.total_sales:,.1f}, active series {r.active_series}, z {r.robust_activity_z:.1f})"
            for r in frame.itertuples()
        ) + "."

    bucket_map = buckets.set_index("diagnostic_group")["series_count"].to_dict()
    late_stores = stores[stores["lifecycle_note"].str.contains("begin later", na=False)]
    recent_inactive_stores = stores[stores["recent_90_active_days"].fillna(0) == 0]
    late_store_text = "; ".join(
        f"store {int(r.store_nbr)} ({r.first_positive_sales_date})" for r in late_stores.itertuples()
    )
    lag7_defined = series["lag_7_autocorrelation"].dropna()
    comparable_windows = (
        (series["recent_90_positive_days"] >= 15)
        & (series["prior_90_positive_days"] >= 15)
        & series["recent_prior_level_ratio"].notna()
    )
    level_up = int((comparable_windows & (series["recent_prior_level_ratio"] >= 1.5)).sum())
    level_down = int((comparable_windows & (series["recent_prior_level_ratio"] <= 2 / 3)).sum())
    missing_transaction_store_dates = int(
        aux.loc[
            (aux["table"] == "transactions")
            & (aux["check"] == "training store-dates without transaction row"),
            "value",
        ].iloc[0]
    )
    holiday_dates = set(tables["holidays_events"]["date"])
    flagged_dates = dates[dates["unusually_low_activity"] | dates["unusually_high_activity"]]
    flagged_holiday_overlap = int(flagged_dates["date"].isin(holiday_dates).sum())

    report = f"""# Step 1 data and time-series audit

## Scope and source structure

All seven supplied CSV files were read. The training table has {len(train):,} rows, {train['date'].nunique():,} supplied dates, {train['store_nbr'].nunique()} stores, {train['family'].nunique()} families, and {len(series):,} store-family series. Its observed range is {train['date'].min().date()} through {train['date'].max().date()}.

The Cartesian store-family grid contains {expected_keys:,} keys. Every **supplied** training date has all {expected_keys:,} rows: {len(incomplete_supplied_dates)} supplied dates have a different key count, and duplicate date-store-family keys total {int(train.duplicated(['date', 'store_nbr', 'family'], keep=False).sum()):,}. However, the numeric calendar span contains {len(full_calendar):,} days, so {len(missing_dates)} whole calendar dates are absent: {', '.join(d.date().isoformat() for d in missing_dates) if len(missing_dates) else 'none'}. These absent dates are not represented as zero-sales rows.

All series have the same number of supplied observations ({series['total_calendar_observations'].min():,} to {series['total_calendar_observations'].max():,}; uniform={uniform_counts}) and the same numeric first/last supplied dates. This row completeness is distinct from commercial activity: zeros are observed values, not missing values, and late first-positive dates indicate different selling lifecycles inside the common numeric coverage.

## Commercial activity and suspicious series

The overlapping diagnostic counts are: {bucket_map['all_zero']:,} all-zero; {bucket_map['over_90pct_zero']:,} over 90% zero; {bucket_map['constant']:,} constant; {bucket_map['newly_active']:,} newly active; {bucket_map['recently_dormant']:,} recently dormant; {bucket_map['intermittent']:,} intermittent within their active span; {bucket_map['continuously_active']:,} continuously active within their active span; {bucket_map['large_level_shift']:,} large recent/prior level shifts; and {bucket_map['extreme_spike']:,} extreme-spike flags. These groups intentionally overlap.

- All-zero examples: {format_examples(series, series['all_zero'], 'zero_sales_share')}
- Almost-all-zero examples: {format_examples(series, series['over_90pct_zero'] & ~series['all_zero'], 'zero_sales_share')}
- Recently dormant examples: {format_examples(series, series['recently_dormant'], 'total_sales')}
- Large level-shift examples: {format_examples(series, series['large_level_shift'], 'recent_prior_level_ratio')}
- Extreme-spike examples: {format_examples(series, series['extreme_spike'], 'robust_spike_ratio')}

The robust spike ratio is maximum sales divided by the 95th percentile of **positive** sales, so a zero median does not collapse its denominator. `extreme_spike` requires at least 10 positive days and a ratio of at least 8. `large_level_shift` requires at least 15 positive days in each 90-day window and a recent/prior mean ratio at or beyond 3 or 1/3. A zero prior mean with a positive recent mean is represented as infinity; two zero means produce an undefined ratio. `newly_active` means the first positive sale is in the final 365 calendar days. `recently_dormant` means a historically positive series has no positive sale in the final 90 days. `intermittent` and `continuously_active` use zero shares only between the first and last positive sale (thresholds >=20% and <=1%, respectively), avoiding automatic punishment of pre-opening periods.

Fractional sales occur in {int((series['fractional_sales_share'] > 0).sum()):,} series. This may be valid for weighed goods or transformed units rather than a data error. Sparse specialty categories, store openings, assortment changes, holiday closures, promotions, and one-off bulk purchases may likewise produce zeros, lifecycle shifts, or spikes without corruption. The flags identify review candidates; they do not justify deletion or winsorization.

Scale, dispersion, intermittency, recent level, and weekly dependence are strongly heterogeneous. Across series, median total sales are {series['total_sales'].median():,.1f} (10th-90th percentiles {series['total_sales'].quantile(.1):,.1f}-{series['total_sales'].quantile(.9):,.1f}); median daily means are {series['mean_sales'].median():,.2f} ({series['mean_sales'].quantile(.1):,.2f}-{series['mean_sales'].quantile(.9):,.2f}); and median daily standard deviations are {series['std_sales'].median():,.2f} ({series['std_sales'].quantile(.1):,.2f}-{series['std_sales'].quantile(.9):,.2f}). The median all-period zero share is {series['zero_sales_share'].median():.1%}, versus 10th-90th percentiles {series['zero_sales_share'].quantile(.1):.1%}-{series['zero_sales_share'].quantile(.9):.1%}. A coefficient of variation is deliberately not reported because zero and tiny means make it unstable. Calendar lag-7 autocorrelation is defined for {len(lag7_defined):,} series and has median {lag7_defined.median():.2f} (10th-90th percentiles {lag7_defined.quantile(.1):.2f}-{lag7_defined.quantile(.9):.2f}); the {series['lag_7_autocorrelation'].isna().sum():,} undefined cases are retained as missing rather than assigned a value. Among {int(comparable_windows.sum()):,} series with at least 15 positive days in each recent/prior window, {level_up} have a recent/prior ratio >=1.5 and {level_down} have a ratio <=2/3. This window comparison is a level-change proxy, not proof of a persistent trend.

## Date and store patterns

Store lifecycle metadata show {len(late_stores)} stores whose first positive aggregate sales occur more than seven days after the dataset starts: {late_store_text}. There are {len(recent_inactive_stores)} stores with no positive aggregate-sales day in the final 90 days. The transaction table lacks a row for {missing_transaction_store_dates:,} training store-dates; these include plausible pre-opening or closure periods and are not automatically interpreted as missing.

Date activity uses total sales relative to a centered 13-observation median for the same weekday. A robust z-score is computed from log ratios using median/MAD, and |z| > 6 is flagged. This is a screening rule, not a causal label.

- Unusually low aggregate dates: {date_lines(low_dates)}
- Unusually high aggregate dates: {date_lines(high_dates)}
- {len(flagged_dates)} total dates are flagged; {flagged_holiday_overlap} share a date with at least one holiday/event record. Coincidence does not establish that the event caused the anomaly.

## Auxiliary-table facts

`table_overview.csv` records dimensions, ranges, missing cells, duplicate rows, and duplicate business keys. `auxiliary_table_findings.csv` records structured checks for store metadata, holidays/events, oil, transactions, test, and sample submission. Notable cautions include {int(tables['oil']['dcoilwtico'].isna().sum())} explicit missing oil values, {int(tables['holidays_events'].duplicated(['date'], keep=False).sum())} holiday/event rows falling on dates with multiple records, and transaction rows that are not calendar-complete by store. Multiple holiday rows can be legitimate locale-specific records; market-calendar gaps in oil can be expected; transaction absence can align with pre-opening or closure periods.

## Potential preprocessing decisions for later review

No preprocessing is applied here. Later decisions may need to address: whether absent whole-calendar dates should remain absent or be explicitly represented; how to model store/family pre-activation periods; whether all-zero or recently dormant series need separate strategies; whether sparse demand needs occurrence/size treatment; how to handle missing oil values; how to encode transferred and locale-specific holidays without row multiplication; whether extreme spikes are retained, capped, or modeled with event information; and whether scale-sensitive models require per-series transformations or normalization. Each decision should be tested rather than inferred from a flag.

## Proposed diagnostic plots for the brainstorming step (not created)

1. Calendar heatmap of active-series share and aggregate sales, annotated with whole-calendar gaps and holidays/events.
2. Store x date heatmap of positive-sales and transaction presence to expose openings, closures, and shared shutdowns.
3. Small multiples for representative all-zero, sparse, newly active, dormant, shifted, spiky, and continuous series, showing raw sales and promotions.
4. Scale-versus-intermittency scatter (log total/mean scale against active-span zero share), sized or colored by volatility and family.
5. Distribution of calendar lag-7 autocorrelation by family and activity group, with undefined cases counted explicitly.

## Open questions for human brainstorming

- Are the absent whole-calendar dates known chain-wide closures, and should future model calendars encode rather than fill them?
- Which all-zero and nearly all-zero combinations are structurally impossible assortments versus possible future demand?
- What business definition should separate store opening, assortment activation, dormancy, and permanent closure?
- Should evaluation include every series equally, or should dormant/impossible combinations receive a distinct forecasting policy?
- Which spike examples correspond to promotions, holidays, stock corrections, unit changes, or legitimate bulk demand?
- Is fractional sales expected for specific families, and are units consistent across the full period?
- How should national, regional, and local holidays be resolved for each store without duplicating dates?
- Is external confirmation available for store openings, relocations, earthquake disruption, and transaction-table gaps?
"""
    (OUT_DIR / "audit_summary.md").write_text(report, encoding="utf-8")


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables = read_tables()
    overview = make_table_overview(tables)
    series = make_series_quality(tables["train"])
    buckets = make_bucket_summary(series)
    dates = make_date_quality(tables["train"])
    stores = make_store_lifecycle(tables["train"], tables["stores"], tables["transactions"])
    aux = make_auxiliary_findings(tables)

    overview.to_csv(OUT_DIR / "table_overview.csv", index=False)
    series.to_csv(OUT_DIR / "series_quality.csv", index=False)
    buckets.to_csv(OUT_DIR / "series_bucket_summary.csv", index=False)
    dates.to_csv(OUT_DIR / "date_quality.csv", index=False)
    stores.to_csv(OUT_DIR / "store_lifecycle.csv", index=False)
    aux.to_csv(OUT_DIR / "auxiliary_table_findings.csv", index=False)
    write_summary(tables, overview, series, buckets, dates, stores, aux)

    observed_dates = pd.DatetimeIndex(tables["train"]["date"].unique())
    missing_dates = pd.date_range(observed_dates.min(), observed_dates.max()).difference(observed_dates)
    print(
        "Step 1 audit complete: "
        f"{len(tables['train']):,} train rows, {len(series):,} series, "
        f"{tables['train']['date'].nunique():,} supplied dates, {len(missing_dates)} absent calendar dates."
    )
    print(
        "Flags: "
        f"all-zero={int(series['all_zero'].sum())}, "
        f">90% zero={int(series['over_90pct_zero'].sum())}, "
        f"dormant={int(series['recently_dormant'].sum())}, "
        f"level-shift={int(series['large_level_shift'].sum())}, "
        f"extreme-spike={int(series['extreme_spike'].sum())}."
    )
    print(f"Wrote 7 audit outputs to {OUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
