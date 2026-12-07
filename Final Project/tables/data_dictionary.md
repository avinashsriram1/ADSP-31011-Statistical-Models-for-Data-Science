# Data dictionary

Each row of `data/processed/monthly.csv` is month t. Timing `t` = known at the last trading day of month t; `t+1` = realized during the following month.

| variable | role | type | units | source | definition | timing |
|---|---|---|---|---|---|---|
| month_end | index | date | calendar month-end date | derived | Month t. Predictors use information available at the last trading day of month t. | t |
| ret_curr | EDA only | continuous | decimal return | S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used) | P(t) / P(t-1) - 1 using month-end closes (return during month t). | t |
| ret_next | response (continuous) | continuous | decimal return | S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used) | P(t+1) / P(t) - 1 using month-end closes (return during month t+1). | t+1 |
| y3 | response (sensitivity) | binary (0/1) | 1 = event | derived from ret_next | 1 if ret_next <= -0.03, else 0. | t+1 |
| y5 | response (main) | binary (0/1) | 1 = event | derived from ret_next | 1 if ret_next <= -0.05, else 0. | t+1 |
| y7 | response (sensitivity) | binary (0/1) | 1 = event | derived from ret_next | 1 if ret_next <= -0.07, else 0. | t+1 |
| y10 | response (sensitivity) | binary (0/1) | 1 = event | derived from ret_next | 1 if ret_next <= -0.10, else 0. | t+1 |
| y_up5 | EDA only (volatility check) | binary (0/1) | 1 = event | derived from ret_next | 1 if ret_next >= +0.05. Used to check whether predictors flag big moves in either direction. | t+1 |
| vix | predictor | continuous | index points (approx. annualized 30-day implied vol, %) | FRED VIXCLS (CBOE) | VIX close on the last trading day of month t. | t |
| log_vix | predictor (transform) | continuous | log index points | derived | Natural log of vix. | t |
| vix_avg5 | predictor (alternative VIX measure) | continuous | index points | FRED VIXCLS | Average VIX close over the last 5 trading days of month t. | t |
| vix_max5 | predictor (alternative VIX measure) | continuous | index points | FRED VIXCLS | Highest VIX close over the last 5 trading days of month t. | t |
| log_vix_avg5, log_vix_max5 | predictor (transform) | continuous | log index points | derived | Natural logs of vix_avg5 and vix_max5. | t |
| dvix | predictor | continuous | index points | FRED VIXCLS | vix(t) - vix(t-1), month-end values. | t |
| slope | predictor | continuous | percentage points | FRED T10Y2Y | 10-year minus 2-year Treasury constant-maturity yield, month-end. | t |
| credit | predictor | continuous | percentage points | FRED BAA10Y (Moody's) | Moody's seasoned Baa corporate yield minus 10-year Treasury yield, month-end. | t |
| dff | helper | continuous | percent | FRED DFF | Effective federal funds rate, last daily value of month t. | t |
| dff_chg | predictor | continuous | percentage points | FRED DFF | dff(t) - dff(t-1), month-end values. | t |
| mom12 | predictor | continuous | decimal return | S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used) | P(t) / P(t-12) - 1 (trailing 12-month return). | t |
| rv | predictor | continuous | annualized decimal volatility | S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used) | Std. dev. of daily log returns within month t times sqrt(252). | t |
| log_rv | predictor (transform) | continuous | log annualized vol | derived | Natural log of rv. | t |
| dd | predictor | continuous | decimal (<= 0) | S&P 500 index, Yahoo Finance (see data/raw/manifest.json for ticker used) | P(t) / max(daily close over trailing 252 trading days) - 1 (drawdown from 1-year high). | t |
