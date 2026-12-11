"""Step 8: robustness and sensitivity checks of the final model (M1: log VIX only).

Checks
------
1. Event thresholds: 3%, 5%, 7% and 10% drops (10% is in-sample only, with Firth, because
   there are just 5 events in total and 3 in the test period).
2. Crisis exclusion: drop 2008-2009, 2020, or both.
3. Subperiods: 1990-2007 vs. 2008-2026, with a likelihood-ratio test for a change in slope.
4. Specification: raw VIX vs. log VIX.
5. Direction vs. volatility: does VIX predict big up months too, and among months with a big
   move either way, does VIX tell you which direction?
Each check reports the full-sample odds ratio per doubling of VIX (with ordinary and HAC
intervals where relevant) and, where there are enough events, out-of-sample AUC and Brier
skill using the same expanding-window design as script 07. M8 (VIX plus macro) is shown
alongside for the threshold check.

It also writes the final model's predicted probabilities at representative VIX levels.

Outputs: tables/rob_*.csv, tables/final_model_*.csv, figures/fig19-fig20, report/robustness_notes.md

Usage:  python src/08_robustness.py
"""
from __future__ import annotations

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.metrics import roc_auc_score

from utils import FIGURES, REPORT, TABLES, df_to_markdown, load_monthly

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})
ACCENT, EVENT_C, UP_C, BASE_C = "#2c3e50", "#c0392b", "#2e86c1", "#95a5a6"
FMT = "%.6g"
FIRST_TEST_YEAR = 2005
LN2 = np.log(2)
M8 = ["log_vix", "slope", "credit", "dff_chg"]


# ---------------------------------------------------------------- helpers
def glm(y, X, hac=False):
    m = sm.GLM(y, sm.add_constant(X, has_constant="add"), family=sm.families.Binomial())
    return m.fit(cov_type="HAC", cov_kwds={"maxlags": 3}) if hac else m.fit()


def firth(y, X, max_iter=100, tol=1e-8):
    Xc = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    yv = np.asarray(y, float)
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
    p = 1 / (1 + np.exp(-Xc @ beta))
    se = np.sqrt(np.diag(np.linalg.inv(Xc.T @ (Xc * (p * (1 - p))[:, None]))))
    return beta, se


def vix_or(y, X, col="log_vix", scale=LN2):
    """Odds ratio for the VIX term (per doubling for log VIX), ordinary and HAC 95% CIs."""
    f, fh = glm(y, X), glm(y, X, hac=True)
    b = f.params[col]
    ci, cih = f.conf_int().loc[col], fh.conf_int().loc[col]
    return dict(OR=np.exp(b * scale), lo=np.exp(ci[0] * scale), hi=np.exp(ci[1] * scale),
                lo_hac=np.exp(cih[0] * scale), hi_hac=np.exp(cih[1] * scale), p=f.pvalues[col],
                AIC=f.aic, events=int(y.sum()), months=len(y))


def oos(df, yname, cols, exclude=None):
    """Expanding-window predictions (refit each January), as in script 07."""
    d = df if exclude is None else df[~exclude]
    preds, base = [], []
    for year in range(FIRST_TEST_YEAR, d.index.max().year + 1):
        tr = d[d.index < f"{year}-01-01"]
        te = d[(d.index >= f"{year}-01-01") & (d.index < f"{year + 1}-01-01")]
        if te.empty:
            continue
        ytr = tr[yname].astype(int)
        f = glm(ytr, tr[cols])
        preds.append(pd.Series(f.predict(sm.add_constant(te[cols], has_constant="add")), index=te.index))
        base.append(pd.Series(ytr.mean(), index=te.index))
    p, p0 = pd.concat(preds), pd.concat(base)
    yt = d.loc[p.index, yname].astype(int)
    if yt.sum() < 5:
        return dict(oos_events=int(yt.sum()), oos_AUC=np.nan, oos_BSS=np.nan)
    b, b0 = np.mean((p - yt) ** 2), np.mean((p0 - yt) ** 2)
    return dict(oos_events=int(yt.sum()), oos_AUC=roc_auc_score(yt, p), oos_BSS=1 - b / b0)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- main
def main() -> None:
    df = load_monthly()
    y5 = df["y5"].astype(int)
    rows = []

    # 1. thresholds
    thr_rows = []
    for k in (3, 5, 7, 10):
        yk = df[f"y{k}"].astype(int)
        r1 = vix_or(yk, df[["log_vix"]])
        o1 = oos(df, f"y{k}", ["log_vix"]) if k < 10 else dict(oos_events=int(yk[df.index >= "2005"].sum()),
                                                               oos_AUC=np.nan, oos_BSS=np.nan)
        thr_rows.append(dict(threshold=f"<= -{k}%", model="M1", **r1, **o1))
        f8 = glm(yk, df[M8])
        o8 = oos(df, f"y{k}", M8) if k < 10 else dict(oos_events=o1["oos_events"], oos_AUC=np.nan, oos_BSS=np.nan)
        thr_rows.append(dict(threshold=f"<= -{k}%", model="M8", OR=np.exp(f8.params["log_vix"] * LN2),
                             lo=np.exp(f8.conf_int().loc["log_vix", 0] * LN2),
                             hi=np.exp(f8.conf_int().loc["log_vix", 1] * LN2), p=f8.pvalues["log_vix"],
                             AIC=f8.aic, events=int(yk.sum()), months=len(yk), **o8))
        if k != 5:  # the 5% threshold is the main model, reported separately
            rows.append(dict(check=f"Threshold {k}%", **r1, **o1))
    thr = pd.DataFrame(thr_rows)
    b10, se10 = firth(df["y10"].astype(int), df[["log_vix"]])
    firth10 = dict(OR=np.exp(b10[1] * LN2), lo=np.exp((b10[1] - 1.96 * se10[1]) * LN2),
                   hi=np.exp((b10[1] + 1.96 * se10[1]) * LN2), p=2 * stats.norm.sf(abs(b10[1] / se10[1])))
    thr.to_csv(TABLES / "rob_thresholds.csv", index=False, float_format=FMT)

    # 2. crisis exclusion
    yrs = df.index.year
    crises = {"Without 2008-2009": (yrs == 2008) | (yrs == 2009), "Without 2020": yrs == 2020,
              "Without 2008-2009 and 2020": (yrs == 2008) | (yrs == 2009) | (yrs == 2020)}
    for name, mask in crises.items():
        keep = ~mask
        r = vix_or(y5[keep], df.loc[keep, ["log_vix"]])
        rows.append(dict(check=name, **r, **oos(df, "y5", ["log_vix"], exclude=mask)))

    # 3. subperiods + test for a change in slope
    early, late = df.index < "2008-01-01", df.index >= "2008-01-01"
    for name, mask in [("1990-2007 only", early), ("2008-2026 only", late)]:
        rows.append(dict(check=name, **vix_or(y5[mask], df.loc[mask, ["log_vix"]]),
                         oos_events=np.nan, oos_AUC=np.nan, oos_BSS=np.nan))
    Xs = pd.DataFrame({"log_vix": df["log_vix"], "late": late.astype(int)}, index=df.index)
    Xs["vix_x_late"] = Xs["log_vix"] * Xs["late"]
    f_base, f_int = glm(y5, Xs[["log_vix", "late"]]), glm(y5, Xs)
    lr_sub = 2 * (f_int.llf - f_base.llf)
    p_sub = stats.chi2.sf(lr_sub, 1)

    # 4. raw vs log VIX (raw VIX odds ratio per 10 points)
    raw = vix_or(y5, df[["vix"]], col="vix", scale=10)
    rows.append(dict(check="Raw VIX instead of log (OR per 10 points)", **raw,
                     **oos(df, "y5", ["vix"])))
    full = vix_or(y5, df[["log_vix"]])
    rows.insert(0, dict(check="Main model (5% drop, all months)", **full, **oos(df, "y5", ["log_vix"])))
    rob = pd.DataFrame(rows)
    rob.to_csv(TABLES / "rob_summary.csv", index=False, float_format=FMT)

    # 5. direction vs volatility
    up = df["y_up5"].astype(int)
    big = ((df["ret_next"] <= -0.05) | (df["ret_next"] >= 0.05)).astype(int)
    dir_rows = []
    for name, yy, data in [("Big drop (<= -5%)", y5, df), ("Big rally (>= +5%)", up, df),
                           ("Big move either way (|return| >= 5%)", big, df)]:
        r = vix_or(yy, data[["log_vix"]])
        f = glm(yy, data[["log_vix"]])
        dir_rows.append(dict(outcome=name, **r, AUC_in_sample=roc_auc_score(yy, f.predict()),
                             **oos(df.assign(_y=yy), "_y", ["log_vix"])))
    bm = df[big == 1]
    yb = bm["y5"].astype(int)  # among big-move months: 1 = it was a drop, 0 = it was a rally
    r = vix_or(yb, bm[["log_vix"]])
    f = glm(yb, bm[["log_vix"]])
    dir_rows.append(dict(outcome="Among big-move months: drop rather than rally", **r,
                         AUC_in_sample=roc_auc_score(yb, f.predict()),
                         oos_events=np.nan, oos_AUC=np.nan, oos_BSS=np.nan))
    direction = pd.DataFrame(dir_rows)
    direction.to_csv(TABLES / "rob_direction_vs_volatility.csv", index=False, float_format=FMT)
    # same check with the macro model: does adding credit/macro help pick the direction?
    f8b = glm(yb, bm[M8])
    dir_m8 = dict(AUC_in_sample=roc_auc_score(yb, f8b.predict()),
                  p_credit=f8b.pvalues["credit"], OR_credit_per_pp=np.exp(f8b.params["credit"]))

    # final model: coefficients and predicted probabilities at representative VIX levels
    f1 = glm(y5, df[["log_vix"]])
    f1h = glm(y5, df[["log_vix"]], hac=True)
    coef = pd.DataFrame({"estimate": f1.params, "se": f1.bse, "se_hac": f1h.bse, "p": f1.pvalues})
    coef.to_csv(TABLES / "final_model_coefficients.csv", float_format=FMT)
    levels = [12, 15, 20, 25, 30, 40]
    Xl = sm.add_constant(pd.DataFrame({"log_vix": np.log(levels)}), has_constant="add")
    pr = f1.get_prediction(Xl).summary_frame(alpha=0.05)
    probs = pd.DataFrame({"vix": levels, "p": pr["mean"].values, "lo": pr["mean_ci_lower"].values,
                          "hi": pr["mean_ci_upper"].values})
    share = [(df["vix"] <= v).mean() for v in levels]
    probs["share_of_months_at_or_below"] = share
    probs.to_csv(TABLES / "final_model_probabilities.csv", index=False, float_format=FMT)

    # ------------------------------------------------------------ figures
    # fig19: odds ratio per doubling of VIX across robustness checks
    show = rob[rob["check"] != "Raw VIX instead of log (OR per 10 points)"].reset_index(drop=True)
    show = pd.concat([show, pd.DataFrame([dict(check="Threshold 10% (Firth, in-sample)", **firth10)])],
                     ignore_index=True)
    show = show[show["check"] != "Threshold 10%"]
    yy = np.arange(len(show))[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    main_or = show.loc[0, "OR"]
    ax.axvline(1, color="black", lw=0.8, ls="--")
    ax.axvline(main_or, color=BASE_C, lw=0.8, ls=":")
    cols = [ACCENT if i == 0 else UP_C for i in range(len(show))]
    for i, (yi, (_, r)) in enumerate(zip(yy, show.iterrows())):
        ax.errorbar(r["OR"], yi, xerr=[[r["OR"] - r["lo"]], [r["hi"] - r["OR"]]], fmt="o",
                    color=cols[i], capsize=3)
    ax.set_xscale("log")
    ticks = [1, 2, 4, 8, 16, 32, 64, 128]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_yticks(yy, show["check"], fontsize=8)
    ax.set_xlabel("Odds ratio for a doubling of VIX (log scale, 95% CI)")
    ax.set_title("The VIX effect across robustness checks (dotted = main model)")
    save(fig, "fig19_robustness_forest.png")

    # fig20: final model predicted probability vs VIX, with observed rates by VIX bin
    grid = np.linspace(df["log_vix"].min(), df["log_vix"].max(), 200)
    Xg = sm.add_constant(pd.DataFrame({"log_vix": grid}), has_constant="add")
    pg = f1.get_prediction(Xg).summary_frame(alpha=0.05)
    bins = pd.qcut(df["vix"], 8)
    obs = df.groupby(bins, observed=True).agg(vix=("vix", "median"), rate=("y5", "mean"), n=("y5", "size"))
    upr = df.groupby(bins, observed=True)["y_up5"].mean()
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    v = np.exp(grid)
    ax.fill_between(v, pg["mean_ci_lower"], pg["mean_ci_upper"], color=ACCENT, alpha=0.12)
    ax.plot(v, pg["mean"], color=ACCENT, label="Model's estimate of the chance of a 5%+ drop")
    ax.scatter(obs["vix"], obs["rate"], color=EVENT_C, zorder=3, label="What actually happened: share of months with a 5%+ drop")
    ax.scatter(obs["vix"], upr.values, color=UP_C, marker="^", zorder=3, label="What actually happened: share of months with a 5%+ rally")
    ax.set_xscale("log")
    ax.set_xticks([10, 15, 20, 30, 40, 60], ["10", "15", "20", "30", "40", "60"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("VIX at the end of the month")
    ax.set_ylabel("Chance of a big move next month")
    ax.set_title("Higher VIX: more big drops, and even more big rallies")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig20_final_model_probability.png")

    # ------------------------------------------------------------ notes
    lines = ["# Robustness and sensitivity (auto-generated)", "",
             "_Generated by `src/08_robustness.py`. Final model: M1 (log VIX only). Odds ratios are per "
             "doubling of VIX unless noted; HAC intervals use Newey-West with 3 lags; out-of-sample (oos) "
             "columns use the expanding-window design from script 07._", "",
             "## Summary of checks", "", df_to_markdown(rob, index=False), "",
             f"10% threshold, Firth (in-sample, {int(df['y10'].sum())} events): OR {firth10['OR']:.2f} "
             f"(95% CI {firth10['lo']:.2f} to {firth10['hi']:.2f}), p = {firth10['p']:.3f}.", "",
             f"Subperiod test (does the VIX slope differ after 2008?): LR = {lr_sub:.2f} on 1 df, "
             f"p = {p_sub:.3f}.", "",
             "## Thresholds, M1 vs M8 (VIX odds ratio and out-of-sample skill)", "",
             df_to_markdown(thr, index=False), "",
             "## Direction vs volatility", "", df_to_markdown(direction, index=False), "",
             f"Among big-move months, adding the macro predictors (M8) gives in-sample AUC "
             f"{dir_m8['AUC_in_sample']:.3f}; credit spread OR per 1 pp {dir_m8['OR_credit_per_pp']:.2f} "
             f"(p = {dir_m8['p_credit']:.3f}).", "",
             "## Final model", "", df_to_markdown(coef), "", df_to_markdown(probs, index=False), ""]
    (REPORT / "robustness_notes.md").write_text("\n".join(lines) + "\n")

    pd.set_option("display.width", 220)
    print(rob.round(3).to_string())
    print(f"\nFirth 10%: {firth10}\nsubperiod LR p = {p_sub:.3f}")
    print("\n", thr.round(3).to_string())
    print("\n", direction.round(3).to_string())
    print("\nM8 among big moves:", dir_m8)
    print("\n", coef.round(4).to_string())
    print("\n", probs.round(3).to_string())


if __name__ == "__main__":
    main()
