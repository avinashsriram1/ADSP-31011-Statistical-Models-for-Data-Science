"""Step 2: build the monthly modeling dataset and run data-quality checks.

Timing convention: each row is month t. Every predictor uses information available
at the last trading day of month t; the response describes month t+1.

Outputs
-------
data/processed/monthly.csv          one row per month in the analysis sample
data/processed/monthly_full.csv     all months before trimming (for audit)
tables/data_dictionary.csv / .md    variable definitions
tables/event_counts.csv             events and rates by threshold
tables/missingness.csv              missing values before and after trimming
tables/extremes_*.csv               top-10 extreme months
report/data_quality.md              human-readable summary of every check

Usage:  python src/02_build_features.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.offsets import BDay

from utils import (DATA_DICTIONARY, FRED_SERIES, MONTHLY_CSV, PREDICTORS,
                   PREDICTORS_PARSIMONIOUS, PROCESSED, RAW, REPORT, SAMPLE_END,
                   SAMPLE_START, TABLES, THRESHOLDS, df_to_markdown, load_manifest,
                   read_series)

MONTH_END = "ME"  # pandas >= 2.2


def load_raw():
    man = load_manifest()
    if "sp500" not in man:
        raise SystemExit("No manifest entry for S&P 500. Run 01_get_data.py first.")
    close = read_series(RAW / man["sp500"]["file"]).dropna()
    close = close[~close.index.duplicated(keep="last")]
    fred = {}
    for sid in FRED_SERIES:
        s = read_series(RAW / man["fred"][sid]["file"])
        fred[sid] = s[~s.index.duplicated(keep="last")]
    return man, close, fred


def last_complete_month(close: pd.Series) -> pd.Timestamp:
    """Month-end of the last month whose final trading day is in the data.

    If the next business day after the last observation is still in the same month,
    that month is incomplete (e.g. data downloaded mid-month) and is excluded.
    """
    last = close.index.max()
    if (last + BDay(1)).month == last.month:
        return (last - pd.offsets.MonthEnd(1)).normalize()
    return (last + pd.offsets.MonthEnd(0)).normalize()


def build(close: pd.Series, fred: dict) -> pd.DataFrame:
    cutoff = last_complete_month(close)
    close = close[close.index <= cutoff]
    logret = np.log(close).diff()

    me = close.resample(MONTH_END).last()
    m = pd.DataFrame(index=me.index)
    m.index.name = "month_end"
    m["close"] = me
    m["last_trading_day"] = close.index.to_series().resample(MONTH_END).last()
    m["ret_curr"] = me.pct_change(fill_method=None)
    m["ret_next"] = m["ret_curr"].shift(-1)
    m["mom12"] = me / me.shift(12) - 1
    m["rv"] = logret.resample(MONTH_END).std() * np.sqrt(252)
    m["n_days"] = logret.resample(MONTH_END).count()
    m["dd"] = (close / close.rolling(252, min_periods=200).max() - 1).resample(MONTH_END).last()

    for sid, name in FRED_SERIES.items():
        s = fred[sid]
        s = s[s.index <= cutoff]
        # .last() takes the last NON-missing value in each month (handles FRED holiday gaps)
        m[name] = s.resample(MONTH_END).last().reindex(m.index)
        m[f"{name}_date"] = s.dropna().index.to_series().resample(MONTH_END).last().reindex(m.index)

    # Alternative VIX measures over the last 5 trading days of each month (instructor suggestion)
    vix_d = fred["VIXCLS"].dropna()
    vix_d = vix_d[vix_d.index <= cutoff]
    last5 = vix_d.groupby(vix_d.index.to_period("M")).tail(5)
    month_end = last5.index.to_period("M").to_timestamp(how="end").normalize()
    m["vix_avg5"] = last5.groupby(month_end).mean().reindex(m.index)
    m["vix_max5"] = last5.groupby(month_end).max().reindex(m.index)
    m["log_vix_avg5"] = np.log(m["vix_avg5"])
    m["log_vix_max5"] = np.log(m["vix_max5"])

    m["dvix"] = m["vix"].diff()
    m["dff_chg"] = m["dff"].diff()
    m["log_vix"] = np.log(m["vix"])
    m["log_rv"] = np.log(m["rv"])

    for k in THRESHOLDS:
        m[f"y{k}"] = (m["ret_next"] <= -k / 100).astype("Int64")
    m["y_up5"] = (m["ret_next"] >= 0.05).astype("Int64")
    ycols = [f"y{k}" for k in THRESHOLDS] + ["y_up5"]
    m.loc[m["ret_next"].isna(), ycols] = pd.NA
    return m


def main() -> None:
    man, close, fred = load_raw()
    full = build(close, fred)
    full.to_csv(PROCESSED / "monthly_full.csv")

    model_vars = PREDICTORS + ["ret_next"]
    end = pd.Timestamp(SAMPLE_END) if SAMPLE_END else full["ret_next"].last_valid_index()
    window = full.loc[SAMPLE_START:end].copy()
    miss_before = full[model_vars].isna().sum()
    miss_window = window[model_vars].isna().sum()
    dropped = window[window[model_vars].isna().any(axis=1)]
    df = window.dropna(subset=model_vars).copy()

    keep = (["ret_curr", "ret_next"] + [f"y{k}" for k in THRESHOLDS] + ["y_up5"]
            + ["vix", "log_vix", "vix_avg5", "vix_max5", "log_vix_avg5", "log_vix_max5",
               "dvix", "slope", "credit", "dff", "dff_chg", "mom12", "rv", "log_rv", "dd"])
    df[keep].to_csv(MONTHLY_CSV, float_format="%.8g")

    # ------------------------------------------------------------------ checks
    lines = ["# Data quality and alignment report", "",
             "_Auto-generated by `src/02_build_features.py`. Do not edit by hand._", ""]
    sp = man["sp500"]
    lines += ["## 1. Sources", "",
              f"* S&P 500: `{sp['ticker']}` from {sp['source']} (**{sp['return_type']} index**), "
              f"{sp['rows']} daily rows, {sp['first']} to {sp['last']}, downloaded {sp['downloaded_utc']}."]
    for sid, info in man["fred"].items():
        extra = f" Note: {info['note']}." if info.get("note") else ""
        lines.append(f"* FRED `{sid}` (via {info.get('method', 'fredgraph.csv')}): "
                     f"{info['rows']} non-missing daily rows, {info['first']} to "
                     f"{info['last']}, downloaded {info['downloaded_utc']}.{extra}")
    if sp["return_type"] != "total return":
        lines += ["", "> **Note for report:** returns are PRICE returns (dividends excluded) because "
                  "the total-return index was unavailable."]

    # 1. dimensions, dtypes, duplicates
    dup = int(df.index.duplicated().sum())
    gaps = df.index.to_series().diff().dropna()
    non_consec = int((gaps.dt.days > 31).sum())
    lines += ["", "## 2. Dimensions, types, duplicates", "",
              f"* Analysis sample: **{df.index.min():%b %Y} to {df.index.max():%b %Y}**, "
              f"**{len(df)} months**, {len(keep)} columns.",
              f"* Months in window before dropping missing: {len(window)}; dropped: {len(dropped)}"
              + (f" ({', '.join(f'{d:%b %Y}' for d in dropped.index)})" if len(dropped) else "") + ".",
              f"* Duplicate month indices: {dup}. Non-consecutive month gaps: {non_consec}.",
              f"* Fewest trading days in a month: {int(df['n_days'].min()) if 'n_days' in df else 'n/a'} "
              f"(used for `rv`).", "",
              df_to_markdown(df[keep].dtypes.astype(str).to_frame("dtype"))]

    # 2. missingness
    miss = pd.DataFrame({"all_months_built": miss_before, "in_sample_window": miss_window,
                         "after_dropna": df[model_vars].isna().sum()})
    miss.to_csv(TABLES / "missingness.csv")
    lines += ["", "## 3. Missingness (model variables)", "",
              "Missing values in the full build are expected at the edges (lags at the start, "
              "`ret_next` in the last month).", "", df_to_markdown(miss)]

    # Stale FRED values: month-end observation more than 5 days before month end
    stale = {}
    for name in FRED_SERIES.values():
        lag = (df.index.to_series() - pd.to_datetime(df[f"{name}_date"])).dt.days
        stale[name] = int((lag > 5).sum())
    lines += ["", "FRED month-end values taken more than 5 calendar days before month end "
              f"(stale-data check): {stale}."]

    # 3. alignment spot checks, computed independently from the raw daily files
    def raw_ret(a: str, b: str) -> float:
        pa = close[:a].iloc[-1]
        pb = close[:b].iloc[-1]
        return pb / pa - 1
    vix_raw = fred["VIXCLS"].dropna()
    checks = [
        ("Sep 2008 ret_next = Oct 2008 return", df.loc["2008-09", "ret_next"].iloc[0],
         raw_ret("2008-09-30", "2008-10-31"), (-0.20, -0.14)),
        ("Sep 2008 vix = VIX close 2008-09-30", df.loc["2008-09", "vix"].iloc[0],
         vix_raw[:"2008-09-30"].iloc[-1], (38.0, 41.0)),
        ("Feb 2020 ret_next = Mar 2020 return", df.loc["2020-02", "ret_next"].iloc[0],
         raw_ret("2020-02-29", "2020-03-31"), (-0.15, -0.10)),
        ("Feb 2020 vix = VIX close 2020-02-28", df.loc["2020-02", "vix"].iloc[0],
         vix_raw[:"2020-02-29"].iloc[-1], (35.0, 45.0)),
    ]
    rows, all_ok = [], True
    for label, built, raw, (lo, hi) in checks:
        ok = bool(np.isclose(built, raw) and lo <= built <= hi)
        all_ok &= ok
        rows.append(dict(check=label, built=round(float(built), 4), from_raw_daily=round(float(raw), 4),
                         expected_range=f"[{lo}, {hi}]", passed=ok))
    spot = pd.DataFrame(rows).set_index("check")
    spot.to_csv(TABLES / "alignment_spot_checks.csv")
    lines += ["", "## 4. Alignment spot checks", "",
              "`built` comes from monthly.csv; `from_raw_daily` is recomputed directly from the raw "
              "daily snapshot; `expected_range` is the historically known ballpark.", "",
              df_to_markdown(spot), "",
              "**All alignment checks passed.**" if all_ok else "**WARNING: an alignment check failed.**"]
    print("Alignment checks:", "PASS" if all_ok else "FAIL")

    # 4. extremes (real crisis months; kept, flagged as potential influential points)
    lines += ["", "## 5. Extreme values (kept; real market events)", ""]
    for col, asc, title in [("vix", False, "Highest month-end VIX"),
                            ("rv", False, "Highest realized volatility"),
                            ("ret_next", True, "Most negative next-month returns")]:
        other = "vix" if col == "ret_next" else "ret_next"
        ext = df[[col, other]].sort_values(col, ascending=asc).head(10)
        ext.index = ext.index.strftime("%Y-%m")
        ext.to_csv(TABLES / f"extremes_{col}.csv")
        lines += [f"**{title}**", "", df_to_markdown(ext), ""]

    # 5. event counts and 6. EPV
    ev = []
    for k in THRESHOLDS:
        n = int(df[f"y{k}"].sum())
        ev.append(dict(threshold=f"<= -{k}%", response=f"y{k}", events=n, months=len(df),
                       rate=n / len(df), EPV_all_8=n / len(PREDICTORS),
                       EPV_parsimonious_7=n / len(PREDICTORS_PARSIMONIOUS)))
    n_up = int(df["y_up5"].sum())
    ev.append(dict(threshold=">= +5% (up)", response="y_up5", events=n_up, months=len(df),
                   rate=n_up / len(df), EPV_all_8=np.nan, EPV_parsimonious_7=np.nan))
    ev = pd.DataFrame(ev).set_index("threshold")
    ev.to_csv(TABLES / "event_counts.csv")
    lines += ["## 6. Event counts and events per variable (EPV)", "", df_to_markdown(ev), "",
              "EPV below about 10 means the full model risks overfitting; this motivates the "
              "penalized (lasso) and Firth models and parsimonious candidate sets. "
              "Thresholds with fewer than 10 events are treated as descriptive or Firth-only."]

    (REPORT / "data_quality.md").write_text("\n".join(lines) + "\n")

    # data dictionary
    dd = pd.DataFrame(DATA_DICTIONARY).set_index("variable")
    dd.to_csv(TABLES / "data_dictionary.csv")
    (TABLES / "data_dictionary.md").write_text(
        "# Data dictionary\n\nEach row of `data/processed/monthly.csv` is month t. "
        "Timing `t` = known at the last trading day of month t; `t+1` = realized during the "
        "following month.\n\n" + df_to_markdown(dd) + "\n")

    print(f"Sample {df.index.min():%Y-%m} to {df.index.max():%Y-%m}: {len(df)} months "
          f"({len(dropped)} dropped for missing values)")
    print(ev[["events", "rate", "EPV_all_8"]].to_string())


if __name__ == "__main__":
    main()
