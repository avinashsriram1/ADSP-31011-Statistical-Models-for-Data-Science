# Final Project: Predicting Large Monthly S&P 500 Declines

Can widely watched stress indicators (VIX, credit spreads, the yield curve, momentum,
drawdowns) tell us when the risk of a large S&P 500 decline next month is elevated?

## Timing convention
Each row of `data/processed/monthly.csv` is month **t**. All predictors use information
available at the **last trading day of month t**; the response (`ret_next`, `y5`, `y7`, `y10`)
describes month **t+1**. There is no look-ahead.

## Reproduce locally
```bash
cd "Final Project"
pip install -r requirements.txt
python src/01_get_data.py          # downloads raw snapshots (skips if already present; --refresh to force)
python src/02_build_features.py    # builds monthly.csv, data dictionary, data-quality report
python src/03_eda.py               # EDA figures, tables, and notes
python src/04_models_fullsample.py # full-sample logistic models M0-M4 and diagnostics
python src/05_instructor_followups.py  # follow-ups to instructor feedback (see below)
python src/06_models_extended.py   # spline, lasso, Firth, VIX + macro, interaction, links, diagnostics
python src/07_oos_evaluation.py    # time-series cross-validation of every model (2005 onward)
python src/08_robustness.py        # robustness of the final model (thresholds, crises, subperiods, direction)
python src/progress_report_dec4.py # builds report/progress_report_dec4.pdf (Dec 4 progress report)
python src/final_report.py         # builds report/final_report.pdf (final report)
```
Then commit `data/`, `figures/`, `tables/`, and `report/`.

## Or build on GitHub (optional)
`ci/final-project-data.yml` is a GitHub Actions workflow that runs the steps above on
GitHub's servers and commits the outputs. To enable it, create the file
`.github/workflows/final-project-data.yml` at the **repo root** (Add file > Create new file
on github.com) and paste in the contents of `ci/final-project-data.yml`. It then runs whenever
`Final Project/src/` changes, or on demand from the Actions tab ("Run workflow").

## Layout
| Path | Contents |
|---|---|
| `data/raw/` | Untouched downloads, date in filename; `manifest.json` records tickers, coverage, download time |
| `data/processed/monthly.csv` | Analysis dataset (one row per month); `monthly_full.csv` is the untrimmed audit version |
| `src/` | Numbered scripts, run in order; `utils.py` holds paths, constants, and the data dictionary |
| `tables/` | Data dictionary, event counts, missingness, alignment checks, EDA tables |
| `figures/` | EDA figures (`fig01`–`fig07`) and preliminary-model figures (`fig08`–`fig09`) |
| `report/` | `data_quality.md`, `eda_notes.md`, `m4_notes.md` (auto-generated) and `progress_report_dec4.pdf` |
| `ci/` | GitHub Actions workflow (runs every numbered script, then the report builders) |

## Data sources
* S&P 500 daily closes: Yahoo Finance `^SP500TR` (total return). If unavailable, the script falls
  back to `^GSPC` and then Stooq `^SPX` (price index) and records which one was used.
* FRED: `VIXCLS` (VIX), `T10Y2Y` (10y–2y slope), `BAA10Y` (Baa–10y credit spread),
  `DFF` (daily effective fed funds rate; used instead of monthly `FEDFUNDS` so the
  month-end value is unambiguously known at t).

## Status
- [x] Dec 1–2: data acquisition, monthly dataset, alignment checks, data dictionary
- [x] Dec 2–3: EDA
- [x] Dec 3–4: preliminary full-sample logistic model (M4) and progress report (`report/progress_report_dec4.pdf`)
- [x] Instructor feedback follow-ups (`src/05_instructor_followups.py`, summary in `report/followups_notes.md`):
  5-day VIX measures, outlier capping and influential months, high-VIX months and interactions,
  consecutive event months, 3% event cutoff
- [x] Extended models (`src/06_models_extended.py`, summary in `report/models_extended_notes.md`):
  M5 spline, M6 lasso, M7 Firth, M8 VIX + macro, M9 with VIX x drawdown, link functions, diagnostics
- [x] Time-series cross-validation (`src/07_oos_evaluation.py`, summary in `report/oos_notes.md`):
  final model = M1 (VIX only); no richer model clearly beats it out of sample
- [x] Robustness (`src/08_robustness.py`, summary in `report/robustness_notes.md`):
  thresholds, crisis exclusion, subperiods, raw vs log VIX, direction vs volatility
- [x] Final report (`src/final_report.py` builds `report/final_report.pdf`)
- [x] Presentation (`presentation/`, see `presentation/README.md`)
