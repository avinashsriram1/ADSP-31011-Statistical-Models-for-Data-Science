"""Step 5: follow-up analyses requested in the instructor's feedback on the progress report.

1. VIX measured over the last 5 trading days (average and max) vs. the month-end close.
2. Outliers: capping (winsorizing) predictors at the 1st/99th percentiles, the effect on
   correlations, VIFs and coefficients, plus refits without the most influential months.
3. Misclassification: what happened after high-VIX months that were NOT followed by a drop,
   and whether interaction terms help.
4. Consecutive event months: the runs of back-to-back drops, and whether the current
   month's return adds information.
5. Robustness: a 3% event cutoff.

All fits are full-sample logistic regressions (in-sample). Out-of-sample evaluation follows
in a later script.

Outputs: tables/fu*_*.csv, figures/fig10-fig12 and fig21, report/followups_notes.md

Usage:  python src/05_instructor_followups.py
"""
from __future__ import annotations

import warnings

import matplotlib
import matplotlib.dates

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

from utils import FIGURES, REPORT, TABLES, df_to_markdown, load_monthly

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})
EVENT_C, UP_C, BASE_C, ACCENT = "#c0392b", "#2e86c1", "#95a5a6", "#2c3e50"
PURPLE = "#7d3c98"
FMT = "%.6g"

MODELS = {
    "M1": ["log_vix"],
    "M2": ["slope", "credit", "dff_chg"],
    "M3": ["log_vix", "dvix", "mom12", "dd"],
    "M4": ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "dd"],
}
M4 = MODELS["M4"]
CORE = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "log_rv", "dd"]
LABELS = {
    "log_vix": "log(VIX), month-end close", "log_vix_avg5": "log(VIX), 5-day average",
    "log_vix_max5": "log(VIX), 5-day max", "dvix": "Change in VIX", "slope": "10y-2y slope",
    "credit": "Baa-10y spread", "dff_chg": "Change in fed funds", "mom12": "12-month return",
    "dd": "Drawdown from 1-yr high", "log_rv": "log(realized vol)", "ret_curr": "Current-month return",
}


# ---------------------------------------------------------------- helpers
def auc(y, p) -> float:
    y, p = np.asarray(y), np.asarray(p)
    return stats.mannwhitneyu(p[y == 1], p[y == 0]).statistic / ((y == 1).sum() * (y == 0).sum())


def fit(y, X):
    X = sm.add_constant(X, has_constant="add") if X.shape[1] else np.ones((len(y), 1))
    return sm.GLM(y, X, family=sm.families.Binomial()).fit()


def or_rows(f, X, tag):
    sd, ci = X.std(), f.conf_int()
    return [dict(spec=tag, predictor=v, OR_sd=np.exp(f.params[v] * sd[v]),
                 lo=np.exp(ci.loc[v, 0] * sd[v]), hi=np.exp(ci.loc[v, 1] * sd[v]), p=f.pvalues[v])
            for v in X.columns]


def summary_row(f, y, X, **kw):
    return dict(**kw, k=X.shape[1], AIC=f.aic, BIC=f.bic_llf,
                AUC=auc(y, f.predict()) if X.shape[1] else 0.5)


def lr_test(big, small, df_diff):
    lr = 2 * (big.llf - small.llf)
    return lr, stats.chi2.sf(lr, df_diff)


def winsorize(s: pd.Series, lo=0.01, hi=0.99) -> tuple[pd.Series, int]:
    a, b = s.quantile(lo), s.quantile(hi)
    return s.clip(a, b), int(((s < a) | (s > b)).sum())


def zs(s):
    return (s - s.mean()) / s.std()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- 1. VIX measures
def vix_measures(df, y, yup):
    rows = []
    for v in ["log_vix", "log_vix_avg5", "log_vix_max5"]:
        for resp, yy in [("y5 (drop >= 5%)", y), ("y_up5 (rally >= 5%)", yup)]:
            f = fit(yy, df[[v]])
            r = or_rows(f, df[[v]], "")[0]
            rows.append(dict(measure=LABELS[v], response=resp, OR_sd=r["OR_sd"], lo=r["lo"],
                             hi=r["hi"], p=r["p"], AIC=f.aic, AUC=auc(yy, f.predict())))
    one = pd.DataFrame(rows)
    rows = []
    for v in ["log_vix", "log_vix_avg5", "log_vix_max5"]:
        cols = [v] + [c for c in M4 if c != "log_vix"]
        f = fit(y, df[cols])
        rows.append(dict(measure=LABELS[v], model="M4 with this VIX measure", AIC=f.aic,
                         BIC=f.bic_llf, AUC=auc(y, f.predict()),
                         OR_sd_vix=or_rows(f, df[cols], "")[0]["OR_sd"], p_vix=f.pvalues[v]))
    inm4 = pd.DataFrame(rows)
    one.to_csv(TABLES / "fu1_vix_measures_single.csv", index=False, float_format=FMT)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, (a, b, ttl) in zip(axes, [("2007-06", "2009-12", "Financial crisis"), ("2019-09", "2021-03", "COVID")]):
        w = df.loc[a:b]
        ax.plot(w.index, w["vix_max5"], color=EVENT_C, lw=1.2, label="max of last 5 trading days")
        ax.plot(w.index, w["vix"], color=ACCENT, lw=1.8, label="month-end close (used)")
        ax.plot(w.index, w["vix_avg5"], color=UP_C, lw=1.2, ls="--", label="average of last 5 trading days")
        ax.set_title(ttl)
        ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1, 7]))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %Y"))
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set_ylabel("VIX")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig21_vix_measures.png")
    inm4.to_csv(TABLES / "fu1_vix_measures_in_m4.csv", index=False, float_format=FMT)
    corr = df[["vix", "vix_avg5", "vix_max5"]].corr()
    return one, inm4, corr


# ---------------------------------------------------------------- 2. outliers and capping
def capping(df, y):
    capped, n_capped = pd.DataFrame(index=df.index), {}
    for v in CORE:
        capped[v], n_capped[v] = winsorize(df[v])
    # correlations: Pearson raw, Pearson capped, Spearman (rank-based, outlier-robust)
    pr, pc, sp = df[CORE].corr(), capped[CORE].corr(), df[CORE].corr(method="spearman")
    pairs = []
    for i, a in enumerate(CORE):
        for b in CORE[i + 1:]:
            pairs.append(dict(pair=f"{a} / {b}", pearson_raw=pr.loc[a, b], pearson_capped=pc.loc[a, b],
                              spearman=sp.loc[a, b]))
    pairs = pd.DataFrame(pairs)
    pairs["change_capped"] = pairs["pearson_capped"] - pairs["pearson_raw"]
    pairs = pairs.reindex(pairs["pearson_raw"].abs().sort_values(ascending=False).index)
    pairs.to_csv(TABLES / "fu2_correlations_raw_vs_capped.csv", index=False, float_format=FMT)

    def vifs(X):
        Xc = sm.add_constant(X)
        return pd.Series([variance_inflation_factor(Xc.values, i) for i in range(1, Xc.shape[1])],
                         index=X.columns)
    vif = pd.DataFrame({"VIF_raw": vifs(df[M4]), "VIF_capped": vifs(capped[M4])})
    vif.to_csv(TABLES / "fu2_vif_raw_vs_capped.csv", float_format=FMT)

    fit_rows, ors = [], []
    for name, cols in MODELS.items():
        for tag, data in [("raw", df), ("capped", capped)]:
            f = fit(y, data[cols])
            fit_rows.append(summary_row(f, y, data[cols], model=name, version=tag))
            ors += [dict(model=name, version=tag, **r) for r in or_rows(f, data[cols], tag)]
    fits = pd.DataFrame(fit_rows)
    ors = pd.DataFrame(ors).drop(columns="spec")
    fits.to_csv(TABLES / "fu2_models_raw_vs_capped.csv", index=False, float_format=FMT)

    # sensitivity to the capping level: none, 1st/99th (main choice), and a stricter 5th/95th
    lvl_rows = []
    for tag, lo, hi in [("none", 0.0, 1.0), ("1st/99th", 0.01, 0.99), ("5th/95th", 0.05, 0.95)]:
        cp = pd.DataFrame({v: (df[v] if tag == "none" else winsorize(df[v], lo, hi)[0]) for v in CORE}, index=df.index)
        f1 = fit(y, cp[["log_vix"]])
        f4 = fit(y, cp[MODELS["M4"]])
        ci1 = f1.conf_int().loc["log_vix"]
        lvl_rows.append(dict(capping=tag, months_capped_per_tail=int(round(lo * len(df))),
                             M1_OR_doubling=np.exp(f1.params["log_vix"] * np.log(2)),
                             M1_lo=np.exp(ci1[0] * np.log(2)), M1_hi=np.exp(ci1[1] * np.log(2)),
                             M1_AIC=f1.aic, M4_AIC=f4.aic,
                             max_corr_change=float((cp[CORE].corr() - df[CORE].corr()).abs().max().max())))
    pd.DataFrame(lvl_rows).to_csv(TABLES / "fu2_capping_levels.csv", index=False, float_format=FMT)
    ors.to_csv(TABLES / "fu2_odds_ratios_raw_vs_capped.csv", index=False, float_format=FMT)

    # most influential months in M4 (Cook's distance) and refit without them
    f4 = fit(y, df[M4])
    cooks = pd.Series(f4.get_influence().cooks_distance[0], index=df.index)
    top = cooks.sort_values(ascending=False).head(5)
    infl = pd.DataFrame({"cooks_distance": top, "y5": y[top.index], "vix": df.loc[top.index, "vix"],
                         "ret_next": df.loc[top.index, "ret_next"]})
    infl.index = infl.index.strftime("%Y-%m")
    infl.to_csv(TABLES / "fu2_m4_most_influential.csv", float_format=FMT)
    keep = ~df.index.isin(top.index)
    f4d = fit(y[keep], df.loc[keep, M4])
    drop_or = pd.DataFrame(or_rows(f4, df[M4], "all months") + or_rows(f4d, df.loc[keep, M4], "without top 5"))
    drop_or.to_csv(TABLES / "fu2_m4_without_influential.csv", index=False, float_format=FMT)

    # figure: M4 odds ratios raw vs capped vs without influential months
    o = ors[ors.model == "M4"]
    raw, cap = o[o.version == "raw"].set_index("predictor"), o[o.version == "capped"].set_index("predictor")
    wo = drop_or[drop_or.spec == "without top 5"].set_index("predictor")
    yy = np.arange(len(M4))[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for off, d, c, m, lab in [(0.18, raw, ACCENT, "o", "All months, raw"),
                              (0.0, cap, EVENT_C, "s", "Capped at 1st/99th pct"),
                              (-0.18, wo, UP_C, "^", "Without 5 most influential months")]:
        d = d.loc[M4]
        ax.errorbar(d["OR_sd"], yy + off, xerr=[d["OR_sd"] - d["lo"], d["hi"] - d["OR_sd"]],
                    fmt=m, color=c, capsize=2.5, ms=4.5, label=lab)
    ax.axvline(1, color="black", lw=0.8, ls="--")
    ax.set_xscale("log")
    ticks = [0.25, 0.5, 1, 2, 4]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_yticks(yy, [LABELS[v].replace(", month-end close", "") for v in M4])
    ax.set_xlabel("Odds ratio per 1 SD increase (log scale)")
    ax.set_title("M4 odds ratios: effect of outliers")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
    save(fig, "fig10_m4_outlier_sensitivity.png")
    return n_capped, pairs, vif, fits, ors, infl, drop_or


# ---------------------------------------------------------------- 3. high-VIX months and interactions
def high_vix(df, y):
    cut = df["vix"].quantile(0.90)
    hv = df[df["vix"] >= cut].copy()
    hv["outcome"] = np.select([hv["y5"] == 1, hv["y_up5"] == 1], ["drop >= 5%", "rally >= 5%"],
                              "in between")
    # episodes: consecutive high-VIX months grouped together
    ep_id = (hv.index.to_series().diff().dt.days > 40).cumsum()
    hv["episode"] = ep_id.values
    episodes = []
    for _, g in hv.groupby("episode"):
        episodes.append(dict(
            start=g.index.min().strftime("%b %Y"), end=g.index.max().strftime("%b %Y"), months=len(g),
            drops=int((g.outcome == "drop >= 5%").sum()), rallies=int((g.outcome == "rally >= 5%").sum()),
            in_between=int((g.outcome == "in between").sum()), peak_vix=g["vix"].max()))
    episodes = pd.DataFrame(episodes)
    episodes.to_csv(TABLES / "fu3_high_vix_episodes.csv", index=False, float_format=FMT)
    detail = hv[["vix", "dvix", "ret_curr", "ret_next", "dd", "credit", "outcome"]].copy()
    detail.index = detail.index.strftime("%Y-%m")
    detail.to_csv(TABLES / "fu3_high_vix_months.csv", float_format=FMT)
    # what separates high-VIX months that preceded a drop from those that did not
    comp = hv.groupby(hv["y5"].map({1: "followed by a drop", 0: "not followed by a drop"}))[
        ["vix", "dvix", "ret_curr", "dd", "credit", "mom12", "slope", "dff_chg"]].median()
    comp["n"] = hv.groupby(hv["y5"].map({1: "followed by a drop", 0: "not followed by a drop"})).size()
    comp.to_csv(TABLES / "fu3_high_vix_drop_vs_no_drop.csv", float_format=FMT)
    counts = hv["outcome"].value_counts()

    # figure: VIX at t vs next-month return; high-VIX months NOT followed by a drop in purple
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    high = df["vix"] >= cut
    cols = np.select([high & (df["y5"] == 1), high & (df["y5"] == 0), df["y5"] == 1],
                     [EVENT_C, PURPLE, "#e8a39b"], "#c8cdd3")
    ax.scatter(df["vix"], df["ret_next"], c=cols, s=np.where(high, 22, 12), alpha=0.9, zorder=3)
    ax.axvline(cut, color=ACCENT, ls="--", lw=1)
    ax.axhline(-0.05, color=EVENT_C, lw=0.8, ls=":")
    ax.axhline(0.05, color=UP_C, lw=0.8, ls=":")
    ax.set_xscale("log")
    ax.set_xticks([10, 15, 20, 30, 40, 60], ["10", "15", "20", "30", "40", "60"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.text(cut * 1.03, ax.get_ylim()[0] * 0.92, f"top 10% of VIX (>= {cut:.1f})", fontsize=8,
            color=ACCENT, va="bottom")
    ax.set_xlabel("VIX at the end of month t (log scale)")
    ax.set_ylabel("S&P 500 return in month t+1")
    ax.set_title("Most high-VIX months were NOT followed by a drop")
    for c, lab in [(PURPLE, "high VIX, no 5%+ drop next month"), (EVENT_C, "high VIX, 5%+ drop next month"),
                   ("#e8a39b", "lower VIX, 5%+ drop next month"), ("#c8cdd3", "all other months")]:
        ax.scatter([], [], c=c, s=18, label=lab)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    save(fig, "fig11_vix_vs_next_return.png")

    # interactions: log(VIX) x Z on standardized variables, base = log(VIX) + Z
    rows = []
    zv = zs(df["log_vix"])
    for z in ["credit", "dd", "mom12", "dvix", "ret_curr", "dff_chg", "slope"]:
        Z = zs(df[z])
        Xb = pd.DataFrame({"log_vix": zv, z: Z})
        Xi = Xb.assign(interaction=zv * Z)
        fb, fi = fit(y, Xb), fit(y, Xi)
        lr, p = lr_test(fi, fb, 1)
        ci = fi.conf_int().loc["interaction"]
        rows.append(dict(interaction=f"log(VIX) x {LABELS[z]}", OR_interaction=np.exp(fi.params["interaction"]),
                         lo=np.exp(ci[0]), hi=np.exp(ci[1]), p_wald=fi.pvalues["interaction"],
                         LR=lr, p_LR=p, AIC_main=fb.aic, AIC_with=fi.aic, dAIC=fi.aic - fb.aic))
    inter = pd.DataFrame(rows).sort_values("p_LR")
    inter.to_csv(TABLES / "fu3_interactions.csv", index=False, float_format=FMT)
    return cut, hv, episodes, comp, counts, inter


# ---------------------------------------------------------------- 4. consecutive event months
def runs(df, y):
    run_id = (y != y.shift()).cumsum()
    rows = []
    for _, g in df[y == 1].groupby(run_id[y == 1]):
        rows.append(dict(first_event_month=g.index.min().strftime("%b %Y"),
                         last_event_month=g.index.max().strftime("%b %Y"), length=len(g),
                         drop_months=", ".join((g.index.to_period("M") + 1).strftime("%b %Y")),
                         cumulative_return=float(np.prod(1 + g["ret_next"]) - 1),
                         vix_before=g["vix"].iloc[0], dd_before=g["dd"].iloc[0]))
    rr = pd.DataFrame(rows)
    rr.to_csv(TABLES / "fu4_event_runs.csv", index=False, float_format=FMT)
    multi = rr[rr.length > 1]

    prev = y.shift(1)
    grp = pd.Series(np.where(y == 0, "no event", np.where(prev == 1, "event right after an event",
                                                          "first event of a run")), index=df.index)
    prof = df.groupby(grp)[["vix", "dvix", "ret_curr", "dd", "credit", "mom12"]].median()
    prof["n"] = grp.value_counts()
    prof.to_csv(TABLES / "fu4_event_profiles.csv", float_format=FMT)

    # does this month's return (or "this month was itself a drop") add information?
    df2 = df.assign(drop_now=(df["ret_curr"] <= -0.05).astype(int))
    rows = []
    for base_name, base in [("M1", MODELS["M1"]), ("M2", MODELS["M2"]), ("M4", M4)]:
        fb = fit(y, df2[base])
        for add in ["ret_curr", "drop_now"]:
            fa = fit(y, df2[base + [add]])
            lr, p = lr_test(fa, fb, 1)
            sd = df2[add].std()
            rows.append(dict(base=base_name, added=add, OR_sd_added=np.exp(fa.params[add] * sd),
                             p_wald=fa.pvalues[add], LR=lr, p_LR=p, AIC_base=fb.aic, AIC_with=fa.aic,
                             dAIC=fa.aic - fb.aic))
    add = pd.DataFrame(rows)
    add.to_csv(TABLES / "fu4_add_current_return.csv", index=False, float_format=FMT)

    # figure: cumulative path through each multi-month run
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.bar(range(len(rr)), rr["cumulative_return"], color=np.where(rr.length > 1, EVENT_C, BASE_C))
    ax.set_xticks(range(len(rr)), [f"{a}" + (f" (+{n - 1})" if n > 1 else "")
                                   for a, n in zip(rr["first_event_month"], rr["length"])],
                  rotation=70, ha="right", fontsize=7)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Total return over the run")
    ax.set_title("Each run of event months (red = two or more in a row)")
    save(fig, "fig12_event_runs.png")
    return rr, multi, prof, add


# ---------------------------------------------------------------- 5. 3% cutoff
def cutoff3(df):
    fit_rows, ors = [], []
    for resp in ["y3", "y5"]:
        yy = df[resp].astype(int)
        f0 = fit(yy, df[[]])
        fit_rows.append(dict(response=resp, model="M0", k=0, events=int(yy.sum()), AIC=f0.aic,
                             BIC=f0.bic_llf, AUC=0.5, p_vs_M0=np.nan))
        for name, cols in MODELS.items():
            f = fit(yy, df[cols])
            _, p = lr_test(f, f0, len(cols))
            fit_rows.append(dict(response=resp, model=name, k=len(cols), events=int(yy.sum()),
                                 AIC=f.aic, BIC=f.bic_llf, AUC=auc(yy, f.predict()), p_vs_M0=p))
            ors += [dict(response=resp, model=name, **r) for r in or_rows(f, df[cols], "")]
    fits = pd.DataFrame(fit_rows)
    ors = pd.DataFrame(ors).drop(columns="spec")
    fits.to_csv(TABLES / "fu5_cutoff3_models.csv", index=False, float_format=FMT)
    ors.to_csv(TABLES / "fu5_cutoff3_odds_ratios.csv", index=False, float_format=FMT)
    return fits, ors


# ---------------------------------------------------------------- main
def main() -> None:
    df = load_monthly()
    y, yup = df["y5"].astype(int), df["y_up5"].astype(int)

    one, inm4, vcorr = vix_measures(df, y, yup)
    n_capped, pairs, vif, cfits, cors, infl, drop_or = capping(df, y)
    cut, hv, episodes, comp, counts, inter = high_vix(df, y)
    rr, multi, prof, add = runs(df, y)
    c3fits, c3ors = cutoff3(df)

    lines = ["# Follow-ups to instructor feedback (auto-generated)", "",
             "_Generated by `src/05_instructor_followups.py`. All fits are in-sample._", "",
             "## 1. VIX over the last 5 trading days", "",
             f"Correlation of the three VIX measures: close vs 5-day avg "
             f"{vcorr.loc['vix', 'vix_avg5']:.3f}, close vs 5-day max {vcorr.loc['vix', 'vix_max5']:.3f}.", "",
             df_to_markdown(one, index=False), "", df_to_markdown(inm4, index=False), "",
             "## 2. Outliers and capping (1st/99th percentile)", "",
             f"Months capped per variable: {n_capped}.", "",
             "Largest correlations, raw vs capped vs Spearman:", "",
             df_to_markdown(pairs.head(8), index=False), "",
             f"Largest absolute change in any correlation from capping: "
             f"{pairs['change_capped'].abs().max():.3f}.", "",
             df_to_markdown(vif), "", df_to_markdown(cfits, index=False), "",
             "Five most influential months in M4 (Cook's distance):", "", df_to_markdown(infl), "",
             "## 3. High-VIX months (top 10%) and interactions", "",
             f"Cutoff: VIX >= {cut:.2f}; {len(hv)} months. Outcomes next month: "
             f"{counts.to_dict()}.", "",
             df_to_markdown(episodes, index=False), "", df_to_markdown(comp), "",
             df_to_markdown(inter, index=False), "",
             "## 4. Consecutive event months", "",
             f"{len(rr)} runs of event months; {len(multi)} have two or more in a row.", "",
             df_to_markdown(rr, index=False), "", df_to_markdown(prof), "",
             df_to_markdown(add, index=False), "",
             "## 5. 3% event cutoff", "", df_to_markdown(c3fits, index=False), ""]
    (REPORT / "followups_notes.md").write_text("\n".join(lines) + "\n")

    pd.set_option("display.width", 200)
    for name, t in [("VIX single", one), ("VIX in M4", inm4), ("pairs", pairs.head(8)), ("VIF", vif),
                    ("capped fits", cfits), ("influential", infl), ("episodes", episodes),
                    ("high-VIX comp", comp), ("interactions", inter), ("runs", rr), ("profiles", prof),
                    ("add ret_curr", add), ("3% fits", c3fits)]:
        print(f"\n=== {name}\n{t.round(3).to_string()}")
    print("\nn_capped", n_capped, "\nhigh-VIX outcomes", counts.to_dict(), "cut", round(cut, 2))
    print("\nM4 ORs raw/capped/without-top5:\n",
          pd.concat([cors[(cors.model == 'M4') & (cors.version == 'raw')].set_index('predictor')['OR_sd'].rename('raw'),
                     cors[(cors.model == 'M4') & (cors.version == 'capped')].set_index('predictor')['OR_sd'].rename('capped'),
                     drop_or[drop_or.spec == 'without top 5'].set_index('predictor')['OR_sd'].rename('wo_top5')],
                    axis=1).round(3))
    print("\n3% ORs:\n", c3ors.round(3).to_string())


if __name__ == "__main__":
    main()
