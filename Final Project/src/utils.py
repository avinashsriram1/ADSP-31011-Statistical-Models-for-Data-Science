"""Shared paths, constants, and helpers for the S&P 500 large-decline project.

Every script imports from here so that paths, the sample window, thresholds,
and variable definitions live in exactly one place.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths (resolved relative to this file, so scripts work from any directory)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
TABLES = ROOT / "tables"
REPORT = ROOT / "report"
for _p in (RAW, PROCESSED, FIGURES, TABLES, REPORT):
    _p.mkdir(parents=True, exist_ok=True)

MANIFEST = RAW / "manifest.json"
MONTHLY_CSV = PROCESSED / "monthly.csv"

# ---------------------------------------------------------------------------
# Study design constants
# ---------------------------------------------------------------------------
DAILY_START = "1988-12-01"   # gives 12-month momentum and 252-day drawdown by Feb 1990
SAMPLE_START = "1990-02-28"  # first month-end with dvix (VIXCLS starts Jan 1990)
SAMPLE_END = None            # None = last month whose next-month return is fully known
THRESHOLDS = (3, 5, 7, 10)   # percent declines defining y3, y5, y7, y10
MAIN_RESPONSE = "y5"
SEED = 31011

FRED_SERIES = {
    "VIXCLS": "vix",
    "T10Y2Y": "slope",
    "BAA10Y": "credit",
    "DFF": "dff",
}

# All candidate predictors (raw scale). EPV is computed against these.
PREDICTORS = ["vix", "dvix", "slope", "credit", "dff_chg", "mom12", "rv", "dd"]
# Parsimonious set: drop rv because it is expected to be highly collinear with vix
# (confirmed or revised in EDA via correlations and VIFs).
PREDICTORS_PARSIMONIOUS = ["vix", "dvix", "slope", "credit", "dff_chg", "mom12", "dd"]

# NBER US business-cycle recessions inside the sample (month precision),
# used only for shading time-series plots. Source: nber.org/research/business-cycle-dating
NBER_RECESSIONS = [
    ("1990-07-01", "1991-03-31"),
    ("2001-03-01", "2001-11-30"),
    ("2007-12-01", "2009-06-30"),
    ("2020-02-01", "2020-04-30"),
]

# ---------------------------------------------------------------------------
# Data dictionary (single source of truth; 02_build_features.py writes it out)
# ---------------------------------------------------------------------------
_SPX = "S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used)"
DATA_DICTIONARY = [
    dict(variable="month_end", role="index", type="date",
         units="calendar month-end date", source="derived",
         definition="Month t. Predictors use information available at the last trading day of month t.",
         timing="t"),
    dict(variable="ret_curr", role="EDA only", type="continuous", units="decimal return",
         source=_SPX, definition="P(t) / P(t-1) - 1 using month-end closes (return during month t).",
         timing="t"),
    dict(variable="ret_next", role="response (continuous)", type="continuous", units="decimal return",
         source=_SPX, definition="P(t+1) / P(t) - 1 using month-end closes (return during month t+1).",
         timing="t+1"),
    dict(variable="y3", role="response (sensitivity)", type="binary (0/1)", units="1 = event",
         source="derived from ret_next", definition="1 if ret_next <= -0.03, else 0.", timing="t+1"),
    dict(variable="y5", role="response (main)", type="binary (0/1)", units="1 = event",
         source="derived from ret_next", definition="1 if ret_next <= -0.05, else 0.", timing="t+1"),
    dict(variable="y7", role="response (sensitivity)", type="binary (0/1)", units="1 = event",
         source="derived from ret_next", definition="1 if ret_next <= -0.07, else 0.", timing="t+1"),
    dict(variable="y10", role="response (sensitivity)", type="binary (0/1)", units="1 = event",
         source="derived from ret_next", definition="1 if ret_next <= -0.10, else 0.", timing="t+1"),
    dict(variable="y_up5", role="EDA only (volatility check)", type="binary (0/1)", units="1 = event",
         source="derived from ret_next",
         definition="1 if ret_next >= +0.05. Used to check whether predictors flag big moves in either direction.",
         timing="t+1"),
    dict(variable="vix", role="predictor", type="continuous",
         units="index points (approx. annualized 30-day implied vol, %)",
         source="FRED VIXCLS (CBOE)", definition="VIX close on the last trading day of month t.", timing="t"),
    dict(variable="log_vix", role="predictor (transform)", type="continuous", units="log index points",
         source="derived", definition="Natural log of vix.", timing="t"),
    dict(variable="vix_avg5", role="predictor (alternative VIX measure)", type="continuous",
         units="index points", source="FRED VIXCLS",
         definition="Average VIX close over the last 5 trading days of month t.", timing="t"),
    dict(variable="vix_max5", role="predictor (alternative VIX measure)", type="continuous",
         units="index points", source="FRED VIXCLS",
         definition="Highest VIX close over the last 5 trading days of month t.", timing="t"),
    dict(variable="log_vix_avg5, log_vix_max5", role="predictor (transform)", type="continuous",
         units="log index points", source="derived",
         definition="Natural logs of vix_avg5 and vix_max5.", timing="t"),
    dict(variable="dvix", role="predictor", type="continuous", units="index points",
         source="FRED VIXCLS", definition="vix(t) - vix(t-1), month-end values.", timing="t"),
    dict(variable="slope", role="predictor", type="continuous", units="percentage points",
         source="FRED T10Y2Y", definition="10-year minus 2-year Treasury constant-maturity yield, month-end.",
         timing="t"),
    dict(variable="credit", role="predictor", type="continuous", units="percentage points",
         source="FRED BAA10Y (Moody's)",
         definition="Moody's seasoned Baa corporate yield minus 10-year Treasury yield, month-end.",
         timing="t"),
    dict(variable="dff", role="helper", type="continuous", units="percent",
         source="FRED DFF", definition="Effective federal funds rate, last daily value of month t.", timing="t"),
    dict(variable="dff_chg", role="predictor", type="continuous", units="percentage points",
         source="FRED DFF", definition="dff(t) - dff(t-1), month-end values.", timing="t"),
    dict(variable="mom12", role="predictor", type="continuous", units="decimal return",
         source=_SPX, definition="P(t) / P(t-12) - 1 (trailing 12-month return).", timing="t"),
    dict(variable="rv", role="predictor", type="continuous", units="annualized decimal volatility",
         source=_SPX, definition="Std. dev. of daily log returns within month t times sqrt(252).", timing="t"),
    dict(variable="log_rv", role="predictor (transform)", type="continuous", units="log annualized vol",
         source="derived", definition="Natural log of rv.", timing="t"),
    dict(variable="dd", role="predictor", type="continuous", units="decimal (<= 0)",
         source=_SPX,
         definition="P(t) / max(daily close over trailing 252 trading days) - 1 (drawdown from 1-year high).",
         timing="t"),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def latest_raw(prefix: str) -> Path:
    """Return the newest raw snapshot whose filename starts with `prefix`_."""
    hits = sorted(RAW.glob(f"{prefix}_*.csv"))
    if not hits:
        raise FileNotFoundError(f"No raw file for '{prefix}' in {RAW}. Run 01_get_data.py first.")
    return hits[-1]


def read_series(path: Path) -> pd.Series:
    """Read a two-column (date, value) raw CSV into a float Series with a DatetimeIndex."""
    df = pd.read_csv(path)
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(),
                  index=pd.to_datetime(df.iloc[:, 0]), name=df.columns[1])
    return s.sort_index()


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def save_manifest(m: dict) -> None:
    MANIFEST.write_text(json.dumps(m, indent=2, default=str))


def load_monthly() -> pd.DataFrame:
    return pd.read_csv(MONTHLY_CSV, index_col="month_end", parse_dates=["month_end"])


def df_to_markdown(df: pd.DataFrame, floatfmt: str = "{:.4g}", index: bool = True) -> str:
    """Small dependency-free markdown table writer (avoids requiring `tabulate`)."""
    d = df.copy()
    if index:
        d = d.reset_index()
    def fmt(v):
        if isinstance(v, float):
            return "" if pd.isna(v) else floatfmt.format(v)
        return str(v).replace("|", "\\|")  # escape pipes so they don't break the table
    cols = [str(c).replace("|", "\\|") for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for row in d.itertuples(index=False):
        lines.append("| " + " | ".join(fmt(v) for v in row) + " |")
    return "\n".join(lines)
