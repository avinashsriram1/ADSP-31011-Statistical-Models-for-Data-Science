"""Step 3: exploratory data analysis (implementation plan, Section 4).

Reads data/processed/monthly.csv and writes figures to figures/, tables to tables/,
and a numbers-filled summary to report/eda_notes.md.

Usage:  python src/03_eda.py
"""
from __future__ import annotations

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

from utils import (FIGURES, MAIN_RESPONSE, NBER_RECESSIONS, PREDICTORS, REPORT,
                   TABLES, THRESHOLDS, df_to_markdown, load_manifest, load_monthly)

warnings.filterwarnings("ignore", category=FutureWarning)
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})
EVENT_C, BASE_C, ACCENT = "#c0392b", "#7f8c8d", "#2c3e50"

LABELS = {
    "vix": "VIX (index pts)", "log_vix": "log(VIX)", "dvix": "Change in VIX (pts)",
    "slope": "10y-2y slope (pp)", "credit": "Baa-10y spread (pp)",
    "dff_chg": "Change in fed funds (pp)", "mom12": "12-month return",
    "rv": "Realized vol (annualized)", "log_rv": "log(realized vol)",
    "dd": "Drawdown from 1-yr high",
}
EDA_VARS = PREDICTORS + ["log_vix", "log_rv"]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


def shade_recessions(ax):
    for a, b in NBER_RECESSIONS:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="grey", alpha=0.15, lw=0)


def emp_logit(x: pd.Series, y: pd.Series, q: int = 10) -> pd.DataFrame:
    """Binned empirical logit with a 0.5 continuity correction (bins with 0 events are common)."""
    bins = pd.qcut(x, q, duplicates="drop")
    g = pd.DataFrame({"x": x, "y": y}).groupby(bins, observed=True)
    out = g.agg(x_mean=("x", "mean"), n=("y", "size"), events=("y", "sum"))
    out["elogit"] = np.log((out["events"] + 0.5) / (out["n"] - out["events"] + 0.5))
    return out


def main() -> None:
    df = load_monthly()
    y = df[MAIN_RESPONSE].astype(int)
    man = load_manifest()
    rtype = man.get("sp500", {}).get("return_type", "unknown")
    notes = {}

    # ================================================================ 4.1 response
    # Fig 1: returns timeline, events highlighted, VIX on secondary axis
    fig, ax = plt.subplots(figsize=(11, 4.2))
    shade_recessions(ax)
    r = df["ret_next"]
    ev = df[y == 1]
    ax.bar(df.index, r, width=25, color=BASE_C, alpha=0.6, label="Next-month return")
    ax.bar(ev.index, ev["ret_next"], width=25, color=EVENT_C, label="Event (<= -5%)")
    ax.axhline(-0.05, color=EVENT_C, ls="--", lw=1)
    ax.set_ylabel(f"Return in month t+1 ({rtype})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax2 = ax.twinx()
    ax2.plot(df.index, df["vix"], color=ACCENT, lw=0.9, alpha=0.8, label="VIX at end of month t")
    ax2.set_ylabel("VIX (index points)")
    ax2.grid(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=8, frameon=False)
    ax.set_title("S&P 500 next-month returns and VIX (grey = NBER recessions)")
    ax.xaxis.set_major_locator(mdates.YearLocator(5))
    save(fig, "fig01_returns_timeline.png")

    # Event rates by threshold and by 5-year block
    blocks = (df.index.year // 5) * 5
    blk = df.groupby(blocks).agg(months=("y5", "size"),
                                 **{f"events_y{k}": (f"y{k}", "sum") for k in THRESHOLDS})
    blk["rate_y5"] = blk["events_y5"] / blk["months"]
    blk.index = [f"{b}-{min(b + 4, df.index.year.max())}" for b in blk.index]
    blk.index.name = "block"
    blk.to_csv(TABLES / "event_rate_by_block.csv")
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar(blk.index, blk["rate_y5"], color=EVENT_C, alpha=0.8)
    ax.axhline(y.mean(), color=ACCENT, ls="--", lw=1, label=f"Full-sample rate {y.mean():.1%}")
    for i, (rt, n) in enumerate(zip(blk["rate_y5"], blk["events_y5"])):
        ax.text(i, rt, f"{int(n)}", ha="center", va="bottom", fontsize=8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Share of months with next-month return <= -5%")
    ax.set_title("Event rate by 5-year block (labels = event counts)")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "fig02_event_rate_by_block.png")

    # Clustering: does an event month follow an event month?
    # Row t-1's y5 = 1 means month t itself had a <= -5% return.
    prev = df[MAIN_RESPONSE].shift(1)
    both = pd.DataFrame({"prev": prev, "cur": y}).dropna()
    p_uncond = both["cur"].mean()
    p_after = both.loc[both["prev"] == 1, "cur"].mean()
    p_after_none = both.loc[both["prev"] == 0, "cur"].mean()
    runs = (y.diff().ne(0).cumsum())[y == 1].value_counts()
    clus = pd.DataFrame({
        "quantity": ["P(event)", "P(event | previous month was an event)",
                     "P(event | previous month was not an event)",
                     "n events following an event", "longest run of consecutive events"],
        "value": [p_uncond, p_after, p_after_none,
                  int(((both["prev"] == 1) & (both["cur"] == 1)).sum()),
                  int(runs.max()) if len(runs) else 0]}).set_index("quantity")
    clus.to_csv(TABLES / "event_clustering.csv")
    notes["clustering"] = clus

    # ================================================================ 4.2 predictors
    summ = df[EDA_VARS].describe().T[["mean", "50%", "std", "min", "max"]]
    summ.columns = ["mean", "median", "sd", "min", "max"]
    summ["skew"] = df[EDA_VARS].skew()
    summ.to_csv(TABLES / "predictor_summary.csv")
    notes["summary"] = summ

    fig, axes = plt.subplots(2, 5, figsize=(14, 5.2))
    for ax, v in zip(axes.flat, EDA_VARS):
        ax.hist(df[v], bins=40, color=ACCENT, alpha=0.75)
        ax.set_title(f"{LABELS[v]}\nskew = {summ.loc[v, 'skew']:.2f}", fontsize=9)
    fig.suptitle("Predictor distributions (monthly, end of month t)")
    save(fig, "fig03_predictor_histograms.png")

    fig, axes = plt.subplots(4, 2, figsize=(12, 9), sharex=True)
    for ax, v in zip(axes.flat, PREDICTORS):
        shade_recessions(ax)
        ax.plot(df.index, df[v], color=ACCENT, lw=0.8)
        ax.scatter(ev.index, ev[v], color=EVENT_C, s=10, zorder=3)
        ax.set_title(LABELS[v], fontsize=9)
    fig.suptitle("Predictors over time (red dots = months followed by a <= -5% month; grey = recessions)")
    save(fig, "fig04_predictor_timeseries.png")

    # ================================================================ 4.3 vs response
    fig, axes = plt.subplots(2, 5, figsize=(14, 5.5))
    for ax, v in zip(axes.flat, EDA_VARS):
        data = [df.loc[y == 0, v], df.loc[y == 1, v]]
        bp = ax.boxplot(data, widths=0.6, patch_artist=True, showfliers=True,
                        flierprops=dict(markersize=3, alpha=0.5))
        for patch, c in zip(bp["boxes"], [BASE_C, EVENT_C]):
            patch.set_facecolor(c)
            patch.set_alpha(0.6)
        ax.set_xticks([1, 2], ["No event", "Event"])
        ax.set_title(LABELS[v], fontsize=9)
    fig.suptitle("Predictors at end of month t, by whether month t+1 fell 5% or more")
    save(fig, "fig05_boxplots_by_event.png")

    fig, axes = plt.subplots(2, 5, figsize=(14, 5.5))
    for ax, v in zip(axes.flat, EDA_VARS):
        el = emp_logit(df[v], y)
        ax.plot(el["x_mean"], el["elogit"], "o-", color=ACCENT, ms=4)
        lo = sm.nonparametric.lowess(el["elogit"], el["x_mean"], frac=0.8)
        ax.plot(lo[:, 0], lo[:, 1], color=EVENT_C, lw=1, alpha=0.7)
        ax.set_title(LABELS[v], fontsize=9)
        ax.set_ylabel("empirical logit" if ax in axes[:, 0] else "")
    fig.suptitle("Empirical logit of y5 by predictor decile (0.5 correction; red = lowess). "
                 "Roughly linear = linear term OK")
    save(fig, "fig06_empirical_logits.png")

    # Univariate logistic screens (intuition only, NOT for variable selection)
    rows = []
    for resp in [MAIN_RESPONSE, "y_up5"]:
        yy = df[resp].astype(int)
        for v in EDA_VARS:
            z = (df[v] - df[v].mean()) / df[v].std()
            try:
                f = sm.GLM(yy, sm.add_constant(z), family=sm.families.Binomial()).fit()
                b, se, p = f.params.iloc[1], f.bse.iloc[1], f.pvalues.iloc[1]
                lo_, hi_ = np.exp(f.conf_int().iloc[1])
                auc = stats.mannwhitneyu(df.loc[yy == 1, v], df.loc[yy == 0, v]).statistic / (
                    (yy == 1).sum() * (yy == 0).sum())
                rows.append(dict(response=resp, predictor=v, OR_per_SD=np.exp(b), CI_low=lo_,
                                 CI_high=hi_, p_value=p, AUC=auc, SD=df[v].std()))
            except Exception as e:  # noqa: BLE001
                rows.append(dict(response=resp, predictor=v, note=str(e)))
    uni = pd.DataFrame(rows).set_index(["response", "predictor"])
    uni.to_csv(TABLES / "univariate_logistic.csv")
    notes["univariate"] = uni

    # ================================================================ 4.4 among predictors
    corr_vars = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "log_rv", "dd"]
    corr = df[corr_vars].corr()
    corr.to_csv(TABLES / "correlation_matrix.csv")
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_vars)), [LABELS[v] for v in corr_vars], rotation=45, ha="right")
    ax.set_yticks(range(len(corr_vars)), [LABELS[v] for v in corr_vars])
    for i in range(len(corr_vars)):
        for j in range(len(corr_vars)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(corr.iloc[i, j]) > 0.6 else "black")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Pearson correlations among predictors")
    save(fig, "fig07_correlation_heatmap.png")

    def vifs(cols):
        X = sm.add_constant(df[cols])
        return pd.Series([variance_inflation_factor(X.values, i) for i in range(1, X.shape[1])],
                         index=cols)
    vif = pd.DataFrame({
        "VIF_all_8 (log vix, log rv)": vifs(corr_vars),
        "VIF_without_rv": vifs([c for c in corr_vars if c != "log_rv"]),
    })
    vif.to_csv(TABLES / "vif.csv")
    notes["vif"] = vif

    # ================================================================ notes
    write_notes(df, y, rtype, notes, corr)
    print(f"EDA done: figures in {FIGURES}, tables in {TABLES}, notes in {REPORT / 'eda_notes.md'}")


def write_notes(df, y, rtype, notes, corr):
    pairs = (corr.where(np.triu(np.ones(corr.shape, dtype=bool), 1)).stack()
             .sort_values(key=abs, ascending=False).head(5))
    uni = notes["univariate"]
    lines = [
        "# EDA notes (auto-generated numbers)", "",
        "_Generated by `src/03_eda.py`. The interpretation paragraph in Section 6 is written by "
        "the team after looking at the figures._", "",
        f"Sample: {df.index.min():%b %Y} to {df.index.max():%b %Y}, {len(df)} months; "
        f"returns are {rtype}. Events (y5): {int(y.sum())} ({y.mean():.1%}).", "",
        "## 1. Event clustering", "", df_to_markdown(notes["clustering"]), "",
        "## 2. Predictor summary", "", df_to_markdown(notes["summary"]), "",
        "## 3. Univariate logistic screens (OR per 1 SD; intuition only)", "",
        "AUC here is the univariate rank AUC (0.5 = no separation). Compare `y5` (big down "
        "months) with `y_up5` (big up months): if the same predictors flag both, they capture "
        "volatility rather than direction.", "",
        df_to_markdown(uni.drop(columns=["SD"], errors="ignore")), "",
        "## 4. Strongest predictor correlations", "",
        df_to_markdown(pairs.to_frame("r")), "",
        "## 5. Variance inflation factors", "", df_to_markdown(notes["vif"]), "",
        "## 6. What the EDA implies (to be written by the team)", "",
        "- Transforms: compare skew of vix vs log_vix and rv vs log_rv; check empirical-logit "
        "linearity (fig06).",
        "- Collinearity: decide on the vix/rv and mom12/dd pairs using the correlations and VIFs above.",
        "- Clustering: if P(event | previous event) is well above P(event), carry ret_curr or rv "
        "and check residual autocorrelation / HAC SEs.",
        "- Candidate models: confirm or revise M1–M7 in the implementation plan.",
    ]
    (REPORT / "eda_notes.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
