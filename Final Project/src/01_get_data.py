"""Step 1: download raw daily data and save untouched snapshots to data/raw/.

Sources
-------
* S&P 500 daily closes from Yahoo Finance. Preferred: ^SP500TR (total return).
  Fallbacks: ^GSPC (price index) on Yahoo, then ^SPX on Stooq (price index).
  The ticker actually used is recorded in data/raw/manifest.json and must be
  stated in the report (total return vs. price return).
* FRED daily series: VIXCLS, T10Y2Y, BAA10Y, DFF.
  If the environment variable FRED_API_KEY is set, series come from the official
  FRED API (api.stlouisfed.org). Otherwise the keyless fredgraph.csv download is used.
  The keyless endpoint does not respond to GitHub Actions runners, so the workflow
  needs the key (repo secret FRED_API_KEY); local runs work without one.

Progress is saved to data/raw/manifest.json after EACH successful series, so a
failure partway through keeps everything downloaded so far. The script tries every
series, then exits with an error listing any that failed.

Snapshots are saved with the download date in the filename. By default the script
does NOT re-download if a snapshot already exists, because FRED series can be revised
and Yahoo data can change; pass --refresh to force a new snapshot.

Usage:  python src/01_get_data.py [--refresh]
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from utils import DAILY_START, FRED_SERIES, RAW, load_manifest, save_manifest

TODAY = date.today().isoformat()
FRED_API_KEY = os.environ.get("FRED_API_KEY", "").strip()
TIMEOUT = (10, 30)  # (connect, read) seconds
UA = {"User-Agent": "Mozilla/5.0 (academic project; ADSP 31011)"}
# A series is "complete enough" if it starts within ~6 weeks of what we need.
NEED_DAILY_START = pd.Timestamp(DAILY_START) + pd.Timedelta(days=45)
NEED_VIX_START = pd.Timestamp("1990-01-31")


def _scrub(text: str) -> str:
    """Remove the API key from any message before it can reach a log."""
    return text.replace(FRED_API_KEY, "***") if FRED_API_KEY else text


def _get(url: str, tries: int = 2, params: dict | None = None) -> requests.Response:
    """GET with short timeouts and a brief backoff. Errors never contain the API key."""
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, params=params, timeout=TIMEOUT)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            msg = _scrub(f"{type(e).__name__}: {e}")
            if i == tries - 1:
                raise RuntimeError(msg) from None
            print(f"  retry {i + 1} after error: {msg}; sleeping 5s")
            time.sleep(5)
    raise RuntimeError("unreachable")


# ---------------------------------------------------------------------------
# S&P 500
# ---------------------------------------------------------------------------
def _yahoo(ticker: str) -> pd.Series:
    import yfinance as yf
    end = (date.today() + timedelta(days=1)).isoformat()  # yfinance `end` is exclusive
    for i in range(3):
        try:
            h = yf.Ticker(ticker).history(start=DAILY_START, end=end, auto_adjust=False)
            if len(h):
                s = h["Close"].copy()
                s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
                return s.dropna()
        except Exception as e:  # noqa: BLE001
            print(f"  yfinance {ticker} attempt {i + 1} failed: {e}")
        time.sleep(10 * (i + 1))
    return pd.Series(dtype=float)


def _stooq_spx() -> pd.Series:
    txt = _get("https://stooq.com/q/d/l/?s=%5Espx&i=d").text
    df = pd.read_csv(io.StringIO(txt))
    s = pd.Series(df["Close"].to_numpy(), index=pd.to_datetime(df["Date"]))
    return s[s.index >= DAILY_START].dropna()


def _check_daily(s: pd.Series, name: str) -> list[str]:
    """Return a list of problems (empty list = acceptable)."""
    problems = []
    if s.empty:
        return ["empty"]
    if s.index.min() > NEED_DAILY_START:
        problems.append(f"starts {s.index.min().date()}, need <= {NEED_DAILY_START.date()}")
    gaps = s.index.to_series().diff().dt.days
    if (gaps > 10).any():
        problems.append(f"{int((gaps > 10).sum())} gaps longer than 10 calendar days "
                        f"(largest {int(gaps.max())} days ending {gaps.idxmax().date()})")
    if (s <= 0).any():
        problems.append("non-positive closes")
    if problems:
        print(f"  {name}: " + "; ".join(problems))
    return problems


def get_sp500(manifest: dict, refresh: bool) -> bool:
    if not refresh and "sp500" in manifest and (RAW / manifest["sp500"]["file"]).exists():
        print(f"S&P 500: using existing snapshot {manifest['sp500']['file']}")
        return True
    candidates = [
        ("^SP500TR", "yahoo", "total return", lambda: _yahoo("^SP500TR")),
        ("^GSPC", "yahoo", "price", lambda: _yahoo("^GSPC")),
        ("^SPX", "stooq", "price", _stooq_spx),
    ]
    for ticker, source, rtype, fetch in candidates:
        print(f"S&P 500: trying {ticker} ({source})")
        try:
            s = fetch()
        except Exception as e:  # noqa: BLE001
            print(f"  failed: {e}")
            continue
        problems = _check_daily(s, ticker)
        if problems:
            continue
        fname = f"sp500_daily_{ticker.strip('^').lower()}_{TODAY}.csv"
        out = s.rename("close").rename_axis("date").to_frame()
        out.to_csv(RAW / fname)
        manifest["sp500"] = dict(
            file=fname, ticker=ticker, source=source, return_type=rtype,
            rows=len(s), first=str(s.index.min().date()), last=str(s.index.max().date()),
            downloaded_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        save_manifest(manifest)  # persist progress immediately
        print(f"  saved {fname}: {len(s)} rows, {s.index.min().date()} to {s.index.max().date()} "
              f"[{rtype} index]")
        return True
    print("ERROR: could not obtain a usable S&P 500 daily series from any source.")
    return False


# ---------------------------------------------------------------------------
# FRED
# ---------------------------------------------------------------------------
class FredClient:
    """Fetch FRED series via the official API (if a key is set) or fredgraph.csv.

    Circuit breaker: after two series in a row fail on the keyless endpoint, it is
    marked unreachable and skipped for the rest of the run, so an outage costs
    about two minutes in total instead of several minutes per series.
    """

    def __init__(self) -> None:
        self.csv_failures = 0
        self.csv_down = False

    def _api(self, sid: str) -> pd.Series:
        r = _get("https://api.stlouisfed.org/fred/series/observations",
                 params={"series_id": sid, "api_key": FRED_API_KEY, "file_type": "json"})
        obs = r.json().get("observations", [])
        if not obs:
            raise RuntimeError(f"FRED API returned no observations for {sid}")
        df = pd.DataFrame(obs)
        return pd.Series(pd.to_numeric(df["value"], errors="coerce").to_numpy(),  # "." -> NaN
                         index=pd.to_datetime(df["date"]), name=sid)

    def _csv(self, sid: str) -> pd.Series:
        if self.csv_down:
            raise RuntimeError("keyless fredgraph.csv endpoint marked unreachable earlier in this run")
        try:
            txt = _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").text
        except Exception:
            self.csv_failures += 1
            if self.csv_failures >= 2:
                self.csv_down = True
            raise
        self.csv_failures = 0
        df = pd.read_csv(io.StringIO(txt), na_values=".")
        df.columns = ["date", sid]  # robust to header name changes
        return pd.Series(pd.to_numeric(df[sid], errors="coerce").to_numpy(),
                         index=pd.to_datetime(df["date"]), name=sid)

    def get(self, sid: str) -> tuple[pd.Series, str]:
        """Return (series, method). Tries the API first when a key is available."""
        errors = []
        methods = (["api", "fredgraph.csv"] if FRED_API_KEY else ["fredgraph.csv"])
        for method in methods:
            try:
                s = self._api(sid) if method == "api" else self._csv(sid)
                return s.sort_index(), method
            except Exception as e:  # noqa: BLE001
                errors.append(f"{method}: {_scrub(str(e))}")
                print(f"  {sid} via {method} failed: {_scrub(str(e))}")
        raise RuntimeError("; ".join(errors))


def get_fred(manifest: dict, refresh: bool) -> list[str]:
    """Download each FRED series, saving the manifest after every success.

    Returns the list of series that could not be downloaded.
    """
    manifest.setdefault("fred", {})
    client = FredClient()
    print("FRED: using " + ("official API (FRED_API_KEY is set)" if FRED_API_KEY
                            else "keyless fredgraph.csv (no FRED_API_KEY)"))
    failed = []
    for sid in FRED_SERIES:
        prev = manifest["fred"].get(sid)
        if not refresh and prev and (RAW / prev["file"]).exists():
            print(f"FRED {sid}: using existing snapshot {prev['file']}")
            continue
        print(f"FRED {sid}: downloading")
        try:
            s, method = client.get(sid)
            note = ""
            need = NEED_VIX_START if sid == "VIXCLS" else NEED_DAILY_START
            if sid == "BAA10Y" and s.dropna().index.min() > need:
                # Fallback: rebuild the spread from its components if FRED shortened the history.
                print("  BAA10Y history is shorter than needed; rebuilding as DBAA - DGS10")
                s = (client.get("DBAA")[0] - client.get("DGS10")[0]).rename("BAA10Y")
                note = "constructed as DBAA - DGS10 because BAA10Y history was truncated"
        except Exception as e:  # noqa: BLE001
            failed.append(sid)
            print(f"  ERROR: {sid} not downloaded ({_scrub(str(e))})")
            continue
        first = s.dropna().index.min()
        if first > need:
            print(f"  WARNING: {sid} starts {first.date()}, later than needed ({need.date()}). "
                  "Early months will be missing; this is reported in the data-quality report.")
        fname = f"{sid}_{TODAY}.csv"
        s.rename(sid).rename_axis("date").to_frame().to_csv(RAW / fname)
        manifest["fred"][sid] = dict(
            file=fname, method=method, rows=int(s.notna().sum()), first=str(first.date()),
            last=str(s.dropna().index.max().date()), note=note,
            downloaded_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        save_manifest(manifest)  # persist progress immediately
        print(f"  saved {fname} via {method}: {int(s.notna().sum())} non-missing rows, "
              f"{first.date()} to {s.dropna().index.max().date()}")
    return failed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download even if snapshots exist")
    args = ap.parse_args()
    manifest = load_manifest()
    sp_ok = get_sp500(manifest, args.refresh)
    failed = get_fred(manifest, args.refresh)
    save_manifest(manifest)
    print(f"Manifest written to {RAW / 'manifest.json'}")
    if not sp_ok or failed:
        missing = (["S&P 500"] if not sp_ok else []) + failed
        hint = ("" if FRED_API_KEY or not failed else
                " The keyless FRED endpoint does not respond on GitHub Actions: add a "
                "FRED_API_KEY repository secret, or run this script locally and commit data/raw/.")
        sys.exit(f"ERROR: not downloaded: {', '.join(missing)}. Everything else was saved; "
                 f"re-running will only fetch what is missing.{hint}")


if __name__ == "__main__":
    main()
