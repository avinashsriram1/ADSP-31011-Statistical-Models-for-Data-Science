"""Step 7: time-series (rolling-origin) cross-validation of every candidate model.

Design
------
* Expanding window, refit every January. For test year Y, models are trained on all
  rows dated before Jan 1 of Y and then predict the 12 rows of year Y. The first
  training window is Feb 1990 to Dec 2004; test months run from Jan 2005 to the end of
  the sample.
* No look-ahead: row t's outcome is month t+1's return, so the newest training row
  (Dec of year Y-1) has an outcome known by the end of January Y, before any test
  prediction is made. Everything estimated from data (standardization, the centering
  of the interaction, spline knots, the lasso penalty) uses the training window only.
* Metrics are pooled over all test months: ROC AUC, precision-recall AUC, Brier score,
  Brier skill score vs. the baseline (M0 = the training-window event rate), and log
  loss. Uncertainty comes from a moving-block bootstrap with 12-month blocks, paired
  across models so differences between models are compared on the same resamples.

Outputs: tables/oos_*.csv, figures/fig16-fig18, report/oos_notes.md

Usage:  python src/07_oos_evaluation.py
"""
from __future__ import annotations

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import build_design_matrices, dmatrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from utils import FIGURES, NBER_RECESSIONS, REPORT, SEED, TABLES, df_to_markdown, load_monthly

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})
ACCENT, EVENT_C, UP_C, BASE_C = "#2c3e50", "#c0392b", "#2e86c1", "#95a5a6"
FMT = "%.6g"
FIRST_TEST_YEAR = 2005
N_BOOT, BLOCK = 2000, 12

M1 = ["log_vix"]
M2 = ["slope", "credit", "dff_chg"]
M4 = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "dd"]
M8 = ["log_vix", "slope", "credit", "dff_chg"]
ALL8 = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "log_rv", "dd"]

MODELS = {  # name: (description, kind, columns)
    "M0": ("Baseline (historical rate)", "base", []),
    "M1": ("VIX only", "glm", M1),
    "M2": ("Macro and credit", "glm", M2),
    "M4": ("All seven", "glm", M4),
    "M5": ("M4 with curved log(VIX)", "spline", M4),
    "M6": ("Lasso (chooses from 8)", "lasso", ALL8),
    "M7": ("Firth on M4", "firth", M4),
    "M8": ("VIX plus macro", "glm", M8),
    "M9": ("VIX plus macro, with VIX x drawdown", "interact", M8 + ["dd"]),
    "M10": ("VIX plus macro, with |change in VIX|", "absdvix", M8),
}


# ---------------------------------------------------------------- model fitting
def glm_fit_predict(Xtr, ytr, Xte):
    f = sm.GLM(ytr, sm.add_constant(Xtr, has_constant="add"), family=sm.families.Binomial()).fit()
    return f.predict(sm.add_constant(Xte, has_constant="add"))


def firth_fit_predict(Xtr, ytr, Xte, max_iter=100, tol=1e-8):
    Xc = np.column_stack([np.ones(len(ytr)), np.asarray(Xtr, float)])
    yv = np.asarray(ytr, float)
    beta = np.zeros(Xc.shape[1])
    for _ in range(max_iter):
        p = 1 / (1 + np.exp(-Xc @ beta))
        w = p * (1 - p)
        inv = np.linalg.inv(Xc.T @ (Xc * w[:, None]))
        sw = Xc * np.sqrt(w)[:, None]
        h = np.einsum("ij,jk,ik->i", sw, inv, sw)
        step = inv @ (Xc.T @ (yv - p + h * (0.5 - p)))
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    Xt = np.column_stack([np.ones(len(Xte)), np.asarray(Xte, float)])
    return 1 / (1 + np.exp(-Xt @ beta))


def lasso_fit_predict(Xtr, ytr, Xte, Cs=np.logspace(-2.5, 1.5, 20)):
    """Tune C by an inner time-series CV on the training window only."""
    X, yv = np.asarray(Xtr), np.asarray(ytr)
    inner = TimeSeriesSplit(n_splits=5)
    best, best_loss = Cs[0], np.inf
    for C in Cs:
        losses = []
        for tr, te in inner.split(X):
            if len(np.unique(yv[tr])) < 2:
                continue
            m = make_pipeline(StandardScaler(), LogisticRegression(
                penalty="l1", solver="liblinear", C=C, max_iter=5000, random_state=SEED)).fit(X[tr], yv[tr])
            pr = np.clip(m.predict_proba(X[te])[:, 1], 1e-6, 1 - 1e-6)
            losses.append(-np.mean(yv[te] * np.log(pr) + (1 - yv[te]) * np.log(1 - pr)))
        if losses and np.mean(losses) < best_loss:
            best, best_loss = C, np.mean(losses)
    m = make_pipeline(StandardScaler(), LogisticRegression(
        penalty="l1", solver="liblinear", C=best, max_iter=5000, random_state=SEED)).fit(X, yv)
    return m.predict_proba(np.asarray(Xte))[:, 1], best


def spline_design(xtr, xte, df=3):
    """Natural cubic spline basis with knots set on the training window only."""
    dm = dmatrix(f"cr(x, df={df}) - 1", {"x": xtr}, return_type="dataframe")
    lo, hi = xtr.min(), xtr.max()
    te = build_design_matrices([dm.design_info], {"x": np.clip(xte, lo, hi)}, return_type="dataframe")[0]
    return dm.iloc[:, 1:].set_index(xtr.index), te.iloc[:, 1:].set_index(xte.index)


def predict_model(kind, cols, tr, te, y):
    ytr = y.loc[tr.index]
    if kind == "base":
        return np.full(len(te), ytr.mean()), None
    if kind == "glm":
        return glm_fit_predict(tr[cols], ytr, te[cols]).values, None
    if kind == "firth":
        return firth_fit_predict(tr[cols], ytr, te[cols]), None
    if kind == "lasso":
        return lasso_fit_predict(tr[cols], ytr, te[cols])
    if kind == "spline":
        Btr, Bte = spline_design(tr["log_vix"], te["log_vix"])
        other = [c for c in cols if c != "log_vix"]
        Xtr = pd.concat([Btr, tr[other]], axis=1)
        Xte = pd.concat([Bte, te[other]], axis=1)
        return glm_fit_predict(Xtr, ytr, Xte).values, None
    if kind == "interact":
        mu, sd = tr[["log_vix", "dd"]].mean(), tr[["log_vix", "dd"]].std()
        def add(d):
            z = (d[["log_vix", "dd"]] - mu) / sd
            return d[cols].assign(vix_x_dd=z["log_vix"] * z["dd"])
        return glm_fit_predict(add(tr), ytr, add(te)).values, None
    if kind == "absdvix":
        return glm_fit_predict(tr[cols].assign(abs_dvix=tr["dvix"].abs()), ytr,
                               te[cols].assign(abs_dvix=te["dvix"].abs())).values, None
    raise ValueError(kind)


# ---------------------------------------------------------------- metrics
def metrics(y, p, p0):
    y, p, p0 = np.asarray(y), np.clip(np.asarray(p), 1e-6, 1 - 1e-6), np.asarray(p0)
    brier, brier0 = np.mean((p - y) ** 2), np.mean((p0 - y) ** 2)
    return dict(AUC=roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
                PR_AUC=average_precision_score(y, p) if y.sum() > 0 else np.nan,
                Brier=brier, BSS=1 - brier / brier0,
                log_loss=-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def block_indices(n, block, rng):
    starts = rng.integers(0, n - block + 1, size=int(np.ceil(n / block)))
    return np.concatenate([np.arange(s, s + block) for s in starts])[:n]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- main
def main() -> None:
    df = load_monthly()
    y = df["y5"].astype(int)
    last_year = df.index.max().year
    preds = {m: [] for m in MODELS}
    lasso_C = {}
    for year in range(FIRST_TEST_YEAR, last_year + 1):
        tr = df[df.index < f"{year}-01-01"]
        te = df[(df.index >= f"{year}-01-01") & (df.index < f"{year + 1}-01-01")]
        if te.empty:
            continue
        for name, (_, kind, cols) in MODELS.items():
            p, extra = predict_model(kind, cols, tr, te, y)
            preds[name].append(pd.Series(p, index=te.index))
            if kind == "lasso":
                lasso_C[year] = extra
    P = pd.DataFrame({m: pd.concat(v) for m, v in preds.items()})
    yt = y.loc[P.index]
    P.insert(0, "y5", yt)
    P.insert(1, "ret_next", df.loc[P.index, "ret_next"])
    P.to_csv(TABLES / "oos_predictions.csv", float_format=FMT)
    n, ev = len(P), int(yt.sum())

    # point estimates
    rows = []
    for m, (desc, _, cols) in MODELS.items():
        rows.append(dict(model=m, description=desc, n_predictors=len(cols) + (1 if m in ("M9", "M10") else 0),
                         **metrics(yt, P[m], P["M0"])))
    res = pd.DataFrame(rows).set_index("model")

    # paired moving-block bootstrap
    rng = np.random.default_rng(SEED)
    boot = {m: {"AUC": [], "BSS": [], "dAUC_vs_M1": [], "dBSS_vs_M1": []} for m in MODELS}
    for _ in range(N_BOOT):
        idx = block_indices(n, BLOCK, rng)
        yb = yt.values[idx]
        if yb.sum() == 0 or yb.sum() == len(yb):
            continue
        p0 = P["M0"].values[idx]
        b0 = np.mean((p0 - yb) ** 2)
        m1p = P["M1"].values[idx]
        auc1, bss1 = roc_auc_score(yb, m1p), 1 - np.mean((m1p - yb) ** 2) / b0
        for m in MODELS:
            pb = P[m].values[idx]
            a = roc_auc_score(yb, pb) if m != "M0" else 0.5
            s = 1 - np.mean((pb - yb) ** 2) / b0
            boot[m]["AUC"].append(a)
            boot[m]["BSS"].append(s)
            boot[m]["dAUC_vs_M1"].append(a - auc1)
            boot[m]["dBSS_vs_M1"].append(s - bss1)
    for m in MODELS:
        for k in ["AUC", "BSS"]:
            arr = np.array(boot[m][k])
            res.loc[m, f"{k}_lo"], res.loc[m, f"{k}_hi"] = np.percentile(arr, [2.5, 97.5])
        res.loc[m, "P(BSS > 0)"] = np.mean(np.array(boot[m]["BSS"]) > 0)
        d = np.array(boot[m]["dBSS_vs_M1"])
        res.loc[m, "dBSS_vs_M1"] = res.loc[m, "BSS"] - res.loc["M1", "BSS"]
        res.loc[m, "dBSS_vs_M1_lo"], res.loc[m, "dBSS_vs_M1_hi"] = np.percentile(d, [2.5, 97.5])
    res.loc["M0", ["AUC", "AUC_lo", "AUC_hi"]] = 0.5
    order = ["description", "n_predictors", "AUC", "AUC_lo", "AUC_hi", "PR_AUC", "Brier", "BSS",
             "BSS_lo", "BSS_hi", "P(BSS > 0)", "dBSS_vs_M1", "dBSS_vs_M1_lo", "dBSS_vs_M1_hi", "log_loss"]
    res = res[order]
    res.to_csv(TABLES / "oos_model_comparison.csv", float_format=FMT)

    # decide the final model: start from the simplest strong model (M1, VIX only) and only
    # switch to a richer model if its improvement over M1 is clearly positive, i.e. the
    # whole 95% block-bootstrap interval for the gain in Brier skill is above zero.
    better = res.drop(index=["M0", "M1"])
    better = better[better["dBSS_vs_M1_lo"] > 0].sort_values("BSS", ascending=False)
    if len(better):
        final = better.index[0]
        note = (f"{final} improves on M1 with a 95% interval for the gain in Brier skill of "
                f"{res.loc[final, 'dBSS_vs_M1_lo']:.3f} to {res.loc[final, 'dBSS_vs_M1_hi']:.3f}.")
    else:
        final = "M1"
    runner = res.drop(index=["M0", final])["BSS"].idxmax()  # best model other than the final one
    if final == "M1":
        note = (f"No richer model clearly beats VIX alone; the closest is {runner} "
                f"(gain in Brier skill {res.loc[runner, 'dBSS_vs_M1']:.3f}, 95% interval "
                f"{res.loc[runner, 'dBSS_vs_M1_lo']:.3f} to {res.loc[runner, 'dBSS_vs_M1_hi']:.3f}).")

    # calibration of the leading models (quintiles of predicted probability)
    cal_rows = []
    for m in ["M0", "M1", "M8", runner, final]:
        if m in [r["model"] for r in cal_rows]:
            continue
        q = pd.qcut(P[m].rank(method="first"), 5, labels=False)
        g = pd.DataFrame({"p": P[m], "y": yt, "q": q}).groupby("q").agg(pred=("p", "mean"), obs=("y", "mean"),
                                                                      n=("y", "size"), events=("y", "sum"))
        for qi, r in g.iterrows():
            cal_rows.append(dict(model=m, quintile=int(qi) + 1, **r.to_dict()))
    cal = pd.DataFrame(cal_rows)
    cal.to_csv(TABLES / "oos_calibration.csv", index=False, float_format=FMT)

    # where are the events ranked? share of events in the model's top 20% riskiest months
    hit = {}
    for m in MODELS:
        if m == "M0":
            continue
        thr = P[m].quantile(0.80)
        flagged = P[m] >= thr
        hit[m] = dict(share_of_events_in_top20pct=yt[flagged].sum() / ev,
                      event_rate_in_top20pct=yt[flagged].mean(), event_rate_rest=yt[~flagged].mean())
    hit = pd.DataFrame(hit).T
    hit.to_csv(TABLES / "oos_top20pct_capture.csv", float_format=FMT)

    # ------------------------------------------------------------ figures
    # fig16: OOS predicted probability over time (top) and what the market actually did (bottom)
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 5.6), sharex=True, gridspec_kw={"height_ratios": [1.6, 1]})
    for axx in (ax, ax2):
        for a, b in NBER_RECESSIONS:
            if pd.Timestamp(b) >= P.index.min():
                axx.axvspan(max(pd.Timestamp(a), P.index.min()), pd.Timestamp(b), color="grey", alpha=0.15, lw=0)
    ax.plot(P.index, P[final], color=ACCENT, lw=1.2, label=f"{final}: {MODELS[final][0]}")
    if final != "M1":
        ax.plot(P.index, P["M1"], color=UP_C, lw=0.9, alpha=0.8, label="M1: VIX only")
    ax.plot(P.index, P["M0"], color=BASE_C, lw=1, ls="--", label="Historical rate")
    evm = P.index[yt == 1]
    ax.scatter(evm, P.loc[evm, final], color=EVENT_C, s=22, zorder=4, label="Event month")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Predicted chance\nof a 5%+ drop")
    ax.set_title("Out-of-sample predictions, 2005 onward (each year predicted using only earlier data)")
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=3)
    rn = P["ret_next"]
    bar_c = np.select([rn <= -0.05, rn >= 0.05], [EVENT_C, "#1e8e5a"], "#c8cdd3")
    ax2.bar(P.index, rn, width=25, color=bar_c)
    ax2.axhline(0, color="black", lw=0.6)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax2.set_ylabel("Actual return\nnext month")
    ax2.set_title("What the market actually did (red: fell 5%+, green: rose 5%+)", fontsize=10)
    save(fig, "fig16_oos_predictions_over_time.png")

    # fig17: ROC and calibration
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    ax = axes[0]
    show = list(dict.fromkeys([final, runner, "M8", "M10", "M4"]))
    colors = dict(zip(show, [ACCENT, UP_C, "#16a085", "#8e44ad", "#d35400"]))
    for m in show:
        fpr, tpr, _ = roc_curve(yt, P[m])
        ax.plot(fpr, tpr, color=colors[m], lw=1.4, label=f"{m} (AUC {res.loc[m, 'AUC']:.2f})")
    ax.plot([0, 1], [0, 1], color=BASE_C, ls="--", lw=1, label="Baseline (0.50)")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("Out-of-sample ROC curves")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax = axes[1]
    lim = max(cal["pred"].max(), cal["obs"].max()) * 1.1
    ax.plot([0, lim], [0, lim], color=BASE_C, ls="--", lw=1)
    for m, c, mk in [(runner, UP_C, "s"), (final, ACCENT, "o")]:
        d = cal[cal.model == m]
        ax.plot(d["pred"], d["obs"], marker=mk, color=c, lw=1, label=f"{m}: {MODELS[m][0]}")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Average predicted probability (quintile of months)")
    ax.set_ylabel("Share actually followed by a 5%+ drop")
    ax.set_title("Out-of-sample calibration (dashed = perfect)")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "fig17_oos_roc_calibration.png")

    # fig18: Brier skill with block-bootstrap intervals
    r = res.drop(index="M0").sort_values("BSS")
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    yy = np.arange(len(r))
    ax.errorbar(r["BSS"], yy, xerr=[r["BSS"] - r["BSS_lo"], r["BSS_hi"] - r["BSS"]], fmt="o",
                color=ACCENT, capsize=3)
    ax.axvline(0, color=EVENT_C, ls="--", lw=1)
    ax.set_yticks(yy, [f"{m}: {r.loc[m, 'description']}" for m in r.index], fontsize=8)
    ax.set_xlabel("Brier skill score vs. the historical rate (higher is better; 0 = no skill)")
    ax.set_title("Out-of-sample skill with 95% block-bootstrap intervals")
    save(fig, "fig18_oos_brier_skill.png")

    # ------------------------------------------------------------ notes
    lines = ["# Out-of-sample evaluation (auto-generated)", "",
             "_Generated by `src/07_oos_evaluation.py`._", "",
             f"Test months: {P.index.min():%b %Y} to {P.index.max():%b %Y} ({n} months, {ev} events). "
             f"Expanding window refit each January; first training window Feb 1990 to Dec 2004 "
             f"({int(y[y.index < f'{FIRST_TEST_YEAR}-01-01'].sum())} events). Block bootstrap: "
             f"{N_BOOT} resamples of {BLOCK}-month blocks.", "",
             "## Model comparison", "", df_to_markdown(res), "",
             f"**Final model:** {final}. {note}", "",
             "## Calibration by quintile of predicted risk", "", df_to_markdown(cal, index=False), "",
             "## Events captured by the riskiest 20% of months", "", df_to_markdown(hit), "",
             "## Lasso penalty chosen in each refit (inner time-series CV)", "",
             ", ".join(f"{k}: {v:.3g}" for k, v in lasso_C.items()), ""]
    (REPORT / "oos_notes.md").write_text("\n".join(lines) + "\n")

    pd.set_option("display.width", 250)
    print(f"test months {n}, events {ev}")
    print(res.round(3).to_string())
    print("\nfinal:", final, "|", note)
    print("\n", cal.round(3).to_string())
    print("\n", hit.round(3).to_string())


if __name__ == "__main__":
    main()
