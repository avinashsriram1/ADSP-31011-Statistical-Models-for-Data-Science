"""Step 4 (preliminary, for the Dec 4 progress report): full-sample logistic models M0-M4.

Fits the first five candidate models in the order they are described in the report:
M0 (intercept only), M1 (log VIX), M2 (macro/credit), M3 (market behavior), and M4 (all
seven predictors), then runs diagnostics on M4. M5-M7 (spline, lasso, Firth) and the
out-of-sample evaluation follow in later scripts.

Outputs
-------
tables/models_m0_m4_fit.csv    k, log-likelihood, AIC, BIC, in-sample AUC, LR test vs. M0
tables/models_m0_m4_ors.csv    ORs per 1 SD with 95% CIs for every predictor in M1-M4
tables/m4_coefficients.csv     ORs per 1 SD and per meaningful unit, conventional and HAC 95% CIs
tables/m4_fit_stats.csv        n, events, log-likelihood, AIC, BIC, in-sample AUC vs. M0 and M1
tables/m4_vif.csv              VIFs for the M4 predictors
tables/m4_pred_probs.csv       predicted P(decline) at VIX = 15 / 25 / 40, others at medians
tables/m4_binned_residuals.csv binned residual diagnostic
figures/fig08_m4_forest.png    forest plot of ORs per 1 SD (conventional vs HAC CIs)
figures/fig09_m4_binned_residuals.png
report/m4_notes.md             numbers-filled summary

Usage:  python src/04_models_fullsample.py
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

from utils import FIGURES, MAIN_RESPONSE, REPORT, TABLES, df_to_markdown, load_monthly

M4 = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "dd"]
MODELS = {  # candidate models M0-M4, in report order
    "M0": [],
    "M1": ["log_vix"],
    "M2": ["slope", "credit", "dff_chg"],
    "M3": ["log_vix", "dvix", "mom12", "dd"],
    "M4": M4,
}
MODEL_NAMES = {"M0": "Baseline (intercept only)", "M1": "VIX only", "M2": "Macro and credit",
               "M3": "Market behavior", "M4": "All seven predictors"}
HAC_LAGS = 3

# (scale on the raw variable, human-readable unit) for "meaningful unit" odds ratios
UNITS = {
    "log_vix": (np.log(2), "doubling of VIX"),
    "dvix": (5.0, "+5 VIX points over the month"),
    "slope": (1.0, "+1 pp yield-curve slope"),
    "credit": (1.0, "+1 pp Baa-Treasury spread"),
    "dff_chg": (0.25, "+25 bp change in fed funds"),
    "mom12": (0.10, "+10 pp trailing 12-month return"),
    "dd": (0.10, "10 pp shallower drawdown"),
}
LABELS = {
    "log_vix": "log(VIX)", "dvix": "Change in VIX", "slope": "10y-2y slope",
    "credit": "Baa-10y spread", "dff_chg": "Change in fed funds",
    "mom12": "12-month return", "dd": "Drawdown from 1-yr high",
}

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})


def auc(y, p) -> float:
    y = np.asarray(y)
    return stats.mannwhitneyu(p[y == 1], p[y == 0]).statistic / ((y == 1).sum() * (y == 0).sum())


def fit(y, X, hac=False):
    model = sm.GLM(y, sm.add_constant(X, has_constant="add"), family=sm.families.Binomial())
    if hac:
        return model.fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
    return model.fit()


def main() -> None:
    df = load_monthly()
    y = df[MAIN_RESPONSE].astype(int)
    X = df[M4]
    sd = X.std()

    m4 = fit(y, X)
    m4_hac = fit(y, X, hac=True)
    m0 = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial()).fit()
    m1 = fit(y, df[["log_vix"]])

    # ---------------------------------------------------------------- M0-M4 in order
    fits = {"M0": m0}
    for name, cols in MODELS.items():
        if cols:
            fits[name] = fit(y, df[cols])
    fit_rows, or_rows = [], []
    for name, f in fits.items():
        cols = MODELS[name]
        lr_m = 2 * (f.llf - m0.llf)
        fit_rows.append(dict(
            model=name, description=MODEL_NAMES[name], predictors=", ".join(cols) or "none",
            k=len(cols), loglik=f.llf, AIC=f.aic, BIC=f.bic_llf,
            AUC_in_sample=auc(y, f.predict()) if cols else 0.5,
            LR_vs_M0=lr_m if cols else np.nan,
            p_vs_M0=stats.chi2.sf(lr_m, len(cols)) if cols else np.nan,
            n_sig_05=int((f.pvalues.drop("const") < 0.05).sum()) if cols else 0))
        ci_m = f.conf_int()
        for v in cols:
            or_rows.append(dict(model=name, predictor=v, label=LABELS[v],
                                OR_sd=np.exp(f.params[v] * sd[v]),
                                lo=np.exp(ci_m.loc[v, 0] * sd[v]), hi=np.exp(ci_m.loc[v, 1] * sd[v]),
                                p=f.pvalues[v]))
    pd.DataFrame(fit_rows).set_index("model").to_csv(TABLES / "models_m0_m4_fit.csv", float_format="%.6g")
    pd.DataFrame(or_rows).to_csv(TABLES / "models_m0_m4_ors.csv", index=False, float_format="%.6g")

    # ---------------------------------------------------------------- coefficients
    ci = m4.conf_int()
    ci_h = m4_hac.conf_int()
    rows = []
    for v in M4:
        b = m4.params[v]
        k, unit = UNITS[v]
        rows.append(dict(
            predictor=v, label=LABELS[v], coef=b, se=m4.bse[v], se_hac=m4_hac.bse[v],
            p=m4.pvalues[v], p_hac=m4_hac.pvalues[v], sd=sd[v],
            OR_sd=np.exp(b * sd[v]),
            OR_sd_lo=np.exp(ci.loc[v, 0] * sd[v]), OR_sd_hi=np.exp(ci.loc[v, 1] * sd[v]),
            OR_sd_lo_hac=np.exp(ci_h.loc[v, 0] * sd[v]), OR_sd_hi_hac=np.exp(ci_h.loc[v, 1] * sd[v]),
            unit=unit, OR_unit=np.exp(b * k),
            OR_unit_lo=np.exp(ci.loc[v, 0] * k), OR_unit_hi=np.exp(ci.loc[v, 1] * k),
            OR_unit_lo_hac=np.exp(ci_h.loc[v, 0] * k), OR_unit_hi_hac=np.exp(ci_h.loc[v, 1] * k),
        ))
    coef = pd.DataFrame(rows).set_index("predictor")
    coef.to_csv(TABLES / "m4_coefficients.csv", float_format="%.6g")

    # separation / instability check
    max_z = float((m4.params.abs() / m4.bse).max())
    max_se = float(m4.bse.drop("const").max())

    # ---------------------------------------------------------------- fit stats
    p4 = m4.predict()
    fs = pd.DataFrame([
        dict(model="M0 intercept only", k=0, loglik=m0.llf, AIC=m0.aic, BIC=m0.bic_llf,
             AUC_in_sample=0.5),
        dict(model="M1 log(VIX)", k=1, loglik=m1.llf, AIC=m1.aic, BIC=m1.bic_llf,
             AUC_in_sample=auc(y, m1.predict())),
        dict(model="M4 seven predictors", k=len(M4), loglik=m4.llf, AIC=m4.aic, BIC=m4.bic_llf,
             AUC_in_sample=auc(y, p4)),
    ]).set_index("model")
    lr = 2 * (m4.llf - m0.llf)
    lr_p = stats.chi2.sf(lr, len(M4))
    fs.to_csv(TABLES / "m4_fit_stats.csv", float_format="%.6g")

    # M1 (log VIX alone) for comparison with M4's log(VIX) coefficient
    b1, ci1 = m1.params["log_vix"], m1.conf_int().loc["log_vix"]
    m1_tab = pd.DataFrame([dict(
        model="M1 log(VIX) only", OR_doubling=np.exp(b1 * np.log(2)),
        lo=np.exp(ci1[0] * np.log(2)), hi=np.exp(ci1[1] * np.log(2)), p=m1.pvalues["log_vix"],
        OR_sd=np.exp(b1 * sd["log_vix"]))]).set_index("model")
    m1_tab.to_csv(TABLES / "m1_coefficient.csv", float_format="%.6g")

    # ---------------------------------------------------------------- VIF
    Xc = sm.add_constant(X)
    vif = pd.Series([variance_inflation_factor(Xc.values, i) for i in range(1, Xc.shape[1])],
                    index=M4, name="VIF")
    vif.to_csv(TABLES / "m4_vif.csv", float_format="%.6g")

    # ---------------------------------------------------------------- predicted probabilities
    med = X.median()
    pp_rows = []
    for v in (15, 25, 40):
        row = med.copy()
        row["log_vix"] = np.log(v)
        Xn = sm.add_constant(pd.DataFrame([row]), has_constant="add")
        # delta-method CI on the logit scale
        x = Xn.values.ravel()
        eta = float(x @ m4.params.values)
        se_eta = float(np.sqrt(x @ m4.cov_params().values @ x))
        expit = lambda z: 1 / (1 + np.exp(-z))  # noqa: E731
        pp_rows.append(dict(vix=v, p=expit(eta), lo=expit(eta - 1.96 * se_eta),
                            hi=expit(eta + 1.96 * se_eta)))
    pp = pd.DataFrame(pp_rows).set_index("vix")
    pp.to_csv(TABLES / "m4_pred_probs.csv", float_format="%.6g")

    # ---------------------------------------------------------------- binned residuals
    nb = 20
    order = np.argsort(p4)
    bins = np.array_split(order, nb)
    br = []
    for b in bins:
        pb = p4[b]
        rb = y.values[b] - pb
        br.append(dict(p_mean=pb.mean(), resid_mean=rb.mean(), n=len(b),
                       band=2 * np.sqrt(pb.mean() * (1 - pb.mean()) / len(b))))
    br = pd.DataFrame(br)
    br["outside"] = br["resid_mean"].abs() > br["band"]
    br.to_csv(TABLES / "m4_binned_residuals.csv", index=False, float_format="%.6g")

    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(br["p_mean"], br["band"], color="grey", lw=1)
    ax.plot(br["p_mean"], -br["band"], color="grey", lw=1)
    ax.axhline(0, color="black", lw=0.8)
    ax.scatter(br["p_mean"], br["resid_mean"], color=np.where(br["outside"], "#c0392b", "#2c3e50"), zorder=3)
    ax.set_xlabel("Mean fitted probability in bin")
    ax.set_ylabel("Mean residual (observed - fitted)")
    ax.set_title(f"M4 binned residuals ({nb} bins of ~{len(y) // nb} months; grey = +/-2 SE)")
    fig.tight_layout()
    fig.savefig(FIGURES / "fig09_m4_binned_residuals.png", bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)

    # ---------------------------------------------------------------- forest plot
    c = coef.iloc[::-1]
    yy = np.arange(len(c))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.errorbar(c["OR_sd"], yy + 0.12, xerr=[c["OR_sd"] - c["OR_sd_lo"], c["OR_sd_hi"] - c["OR_sd"]],
                fmt="o", color="#2c3e50", capsize=3, label="Conventional 95% CI")
    ax.errorbar(c["OR_sd"], yy - 0.12,
                xerr=[c["OR_sd"] - c["OR_sd_lo_hac"], c["OR_sd_hi_hac"] - c["OR_sd"]],
                fmt="s", color="#c0392b", capsize=3, ms=4, label=f"HAC 95% CI (lag {HAC_LAGS})")
    ax.axvline(1, color="black", lw=0.8, ls="--")
    ax.set_xscale("log")
    ticks = [0.25, 0.5, 1, 2, 4]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlim(0.3, 3.5)
    ax.set_yticks(yy, c["label"])
    ax.set_xlabel("Odds ratio per 1 SD increase (log scale)")
    ax.set_title("M4: odds of a <= -5% month next month, holding other predictors fixed")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig08_m4_forest.png", bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)

    # ---------------------------------------------------------------- notes
    show = coef[["label", "OR_sd", "OR_sd_lo", "OR_sd_hi", "OR_sd_lo_hac", "OR_sd_hi_hac", "p", "p_hac"]]
    lines = [
        "# M4 preliminary full-sample fit (auto-generated)", "",
        f"Response `{MAIN_RESPONSE}`; n = {len(y)} months, {int(y.sum())} events. "
        f"Predictors: {', '.join(M4)}.", "",
        "## Odds ratios per 1 SD", "", df_to_markdown(show), "",
        "## Fit statistics", "", df_to_markdown(fs), "",
        "## M1 for comparison (OR per doubling of VIX)", "", df_to_markdown(m1_tab), "",
        f"Likelihood-ratio test of M4 vs. M0: chi2 = {lr:.2f} on {len(M4)} df, p = {lr_p:.2g}.", "",
        "## Diagnostics", "",
        f"* Max |coef / SE| = {max_z:.2f}; max SE (excl. intercept) = {max_se:.3g}; "
        f"converged = {m4.converged}. "
        + ("No sign of separation." if m4.converged and max_se < 20 else
           "WARNING: possible separation or instability; consider Firth regression."),
        f"* Binned residuals: {int(br['outside'].sum())} of {nb} bins outside +/-2 SE.", "",
        df_to_markdown(vif.to_frame()), "",
        "## Predicted P(<= -5% next month), other predictors at medians", "",
        df_to_markdown(pp),
    ]
    (REPORT / "m4_notes.md").write_text("\n".join(lines) + "\n")

    print(df_to_markdown(show))
    print(fs.to_string())
    print(f"LR chi2={lr:.2f} p={lr_p:.3g}; max|z|={max_z:.2f}; binned outside={int(br['outside'].sum())}/{nb}")
    print(vif.round(2).to_string())
    print(pp.to_string())
    print(m1_tab.to_string())
    print(pd.DataFrame(fit_rows).set_index("model").drop(columns="predictors").round(3).to_string())
    print(pd.DataFrame(or_rows).round(3).to_string())


if __name__ == "__main__":
    main()
