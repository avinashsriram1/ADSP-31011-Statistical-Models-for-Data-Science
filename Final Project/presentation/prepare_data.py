"""Export the numbers the slides chart (presentation/data.json) from the repo's tables.

Run from the Final Project folder after the numbered scripts:  python presentation/prepare_data.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "tables"
d = pd.read_csv(ROOT / "data/processed/monthly.csv", index_col=0, parse_dates=True)
full = pd.read_csv(ROOT / "data/processed/monthly_full.csv", index_col=0, parse_dates=True)

# live call: latest month-end VIX (its next month has not happened yet)
last = full["vix"].dropna().index.max()
v = float(full.loc[last, "vix"])
out = {"vix_now": v, "vix_date": last.strftime("%b %d, %Y")}
for name, col in [("drop", "y5"), ("rally", "y_up5")]:
    f = sm.GLM(d[col].astype(int), sm.add_constant(d[["log_vix"]]), family=sm.families.Binomial()).fit()
    pr = f.get_prediction(np.array([[1, np.log(v)]])).summary_frame()
    out[name] = dict(p=float(pr["mean"].iloc[0]), lo=float(pr["mean_ci_lower"].iloc[0]),
                     hi=float(pr["mean_ci_upper"].iloc[0]), base=float(d[col].mean()))

oos = pd.read_csv(T / "oos_predictions.csv", index_col=0, parse_dates=True)
out["oos"] = dict(dates=[x.strftime("%b %Y") for x in oos.index], m1=oos["M1"].round(4).tolist(),
                  m0=oos["M0"].round(4).tolist(),
                  events=[round(p, 4) if y == 1 else None for p, y in zip(oos["M1"], oos["y5"])])
o = pd.read_csv(T / "oos_model_comparison.csv", index_col=0)
short = {"M1": "VIX only", "M6": "Lasso (8 indicators)", "M7": "Firth, all seven", "M8": "VIX + macro",
         "M4": "All seven", "M10": "VIX + macro + |VIX change|", "M2": "Macro only",
         "M9": "VIX + macro + interaction", "M5": "Curved VIX + others"}
r = o.drop(index="M0").sort_values("BSS")
out["bss"] = dict(labels=[short[m] for m in r.index], values=[round(float(x), 3) for x in r.BSS],
                  models=list(r.index))
pr = pd.read_csv(T / "final_model_probabilities.csv")
out["probs"] = dict(vix=pr.vix.tolist(), p=[round(x, 4) for x in pr.p])
g = d.groupby(pd.qcut(d.vix, 8), observed=True).agg(lo=("vix", "min"), hi=("vix", "max"),
                                                    drop=("y5", "mean"), rally=("y_up5", "mean"))
out["groups"] = dict(labels=[f"{a:.0f}\u2013{c:.0f}" for a, c in zip(g.lo, g.hi)],
                     drop=[round(x, 4) for x in g["drop"]], rally=[round(x, 4) for x in g["rally"]])
blk = pd.read_csv(T / "event_rate_by_block.csv")
out["blocks"] = dict(labels=blk.block.str.replace("-", "\u2013").tolist(), events=blk.events_y5.tolist(),
                     months=blk.months.tolist())
# story slides: market level over time, every month as event / no event, and the in-sample
# vs. out-of-sample comparison for the same four models
out["market"] = dict(dates=[x.strftime("%b %Y") for x in d.index], level=d.index.map(
    lambda t: float(full.loc[t, "close"])).tolist())
out["waffle"] = d["y5"].astype(int).tolist()
m04 = pd.read_csv(T / "models_m0_m4_fit.csv", index_col=0)
m6 = pd.read_csv(T / "m6_model_comparison.csv", index_col=0)
ins = {"M1": m04.loc["M1", "AUC_in_sample"], "M8": m6.loc["M8", "AUC_in_sample"],
       "M4": m04.loc["M4", "AUC_in_sample"], "M9": m6.loc["M9", "AUC_in_sample"]}
out["flip"] = dict(labels=["VIX alone", "VIX + macro", "All seven", "VIX + macro + interaction"],
                   models=list(ins), in_sample=[round(float(v), 3) for v in ins.values()],
                   out_of_sample=[round(float(o.loc[m, "AUC"]), 3) for m in ins])
med = d.groupby("y5")["vix"].median()
out["vix_median"] = dict(before_drop=float(med.loc[1]), other=float(med.loc[0]))
# slide 2: growth of $10,000 (year-end values) and how deep each crash went (daily data)
man = json.loads((ROOT / "data/raw/manifest.json").read_text())
daily = pd.read_csv(ROOT / "data/raw" / man["sp500"]["file"], index_col=0, parse_dates=True).iloc[:, 0]
start = float(full.loc[d.index.min(), "close"])
ye = full["close"].loc[d.index.min():d.index.max() + pd.offsets.MonthEnd(1)].groupby(lambda t: t.year).last()
out["growth"] = dict(years=[int(y) for y in ye.index], value=[round(10000 * v / start) for v in ye.values])
crises = []
for name, a, b in [("Dot-com bust", "2000-01-01", "2003-06-30"), ("Financial crisis", "2007-06-01", "2009-12-31"),
                   ("COVID crash", "2020-01-01", "2020-12-31")]:
    w = daily.loc[a:b]
    peak = w.loc[:w.idxmin()].idxmax()
    crises.append(dict(name=name, peak=peak.strftime("%b %Y"), trough=w.idxmin().strftime("%b %Y"),
                       drop=float(w.min() / w.loc[peak] - 1),
                       months=int(round((w.idxmin() - peak).days / 30.44))))
out["crises"] = crises
# slide 3: every month's own return, by calendar month (Mar 1990 to the last complete month)
r = d["ret_next"]
heat = [dict(y=(t + pd.offsets.MonthEnd(1)).year, m=(t + pd.offsets.MonthEnd(1)).month, r=round(float(x), 4))
        for t, x in r.items()]
out["heat"] = heat
runs, cur = [], 0
for x in r.values:
    cur = cur + 1 if x <= -0.05 else 0
    runs.append(cur)
worst_t, best_t = r.idxmin(), r.idxmax()
out["heat_stats"] = dict(n_drop=int((r <= -0.05).sum()), n_rally=int((r >= 0.05).sum()), n=len(r),
                         worst=dict(month=(worst_t + pd.offsets.MonthEnd(1)).strftime("%b %Y"), r=float(r.min())),
                         best=dict(month=(best_t + pd.offsets.MonthEnd(1)).strftime("%b %Y"), r=float(r.max())),
                         longest_run=int(max(runs)))
# slide 8: median of each indicator right before a drop vs. in all other months
g = d.groupby("y5")[["vix", "credit", "dd", "mom12", "slope"]].median()
out["eda"] = {k: dict(other=float(g.loc[0, k]), before=float(g.loc[1, k])) for k in g.columns}
out["eda"]["corr_vix_rv"] = float(d["log_vix"].corr(d["log_rv"]))
blk2 = pd.read_csv(T / "event_clustering.csv", index_col=0)["value"]
out["eda"]["p_after"] = float(blk2.loc["P(event | previous month was an event)"])
out["eda"]["p_else"] = float(blk2.loc["P(event | previous month was not an event)"])
# slide 11: out-of-sample summary
out["oos_sum"] = dict(n=int(len(oos)), events=int(oos["y5"].sum()),
                      first_train_events=int(d.loc[:"2004-12-31", "y5"].sum()),
                      bss={m: round(float(o.loc[m, "BSS"]), 3) for m in ["M1", "M8", "M4", "M9"]})
(Path(__file__).parent / "data.json").write_text(json.dumps(out))
print(f"wrote data.json (live call uses VIX {out['vix_now']:.2f} on {out['vix_date']})")
