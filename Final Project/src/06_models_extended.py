"""Step 6: remaining candidate models, link functions, and diagnostics (full sample).

Models (response y5 unless noted):
  M5   M4 with a natural cubic spline (df = 3) on log(VIX)       curved VIX effect
  M5b  M1 with the same spline                                     curved VIX effect, VIX only
  M6   Lasso logistic on all 8 standardized predictors              penalty tuned by time-series CV
  M7   Firth (bias-reduced) logistic on M4                          rare-event correction
  M8   log(VIX) + slope + credit + dff_chg                          VIX plus macro (M1 + M2)
  M9   M8 + drawdown + log(VIX) x drawdown                          interaction from the follow-ups
  plus checks of the momentum/drawdown overlap and a curved change-in-VIX term.

Then: logit vs. probit vs. complementary log-log for the leading specifications, and
full diagnostics (Hosmer-Lemeshow, binned residuals, calibration, residual autocorrelation,
influential months) for the leading models.

Outputs: tables/m6_*.csv, figures/fig13-fig15, report/models_extended_notes.md

Usage:  python src/06_models_extended.py
"""
from __future__ import annotations

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.outliers_influence import variance_inflation_factor

from utils import FIGURES, REPORT, SEED, TABLES, df_to_markdown, load_monthly

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10})
ACCENT, EVENT_C, UP_C, BASE_C = "#2c3e50", "#c0392b", "#2e86c1", "#95a5a6"
FMT = "%.6g"

M1 = ["log_vix"]
M2 = ["slope", "credit", "dff_chg"]
M4 = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "dd"]
M8 = ["log_vix", "slope", "credit", "dff_chg"]
ALL8 = ["log_vix", "dvix", "slope", "credit", "dff_chg", "mom12", "log_rv", "dd"]
LABELS = {"log_vix": "log(VIX)", "dvix": "Change in VIX", "slope": "10y-2y slope",
          "credit": "Baa-10y spread", "dff_chg": "Change in fed funds", "mom12": "12-month return",
          "dd": "Drawdown from 1-yr high", "log_rv": "log(realized vol)",
          "vix_x_dd": "log(VIX) x drawdown", "abs_dvix": "|Change in VIX|"}


# ---------------------------------------------------------------- helpers
def auc(y, p) -> float:
    y, p = np.asarray(y), np.asarray(p)
    return stats.mannwhitneyu(p[y == 1], p[y == 0]).statistic / ((y == 1).sum() * (y == 0).sum())


def glm(y, X, link=None):
    fam = sm.families.Binomial() if link is None else sm.families.Binomial(link=link)
    return sm.GLM(y, sm.add_constant(X, has_constant="add"), family=fam).fit()


def spline_basis(x: pd.Series, df: int = 3) -> pd.DataFrame:
    b = dmatrix(f"cr(x, df={df}) - 1", {"x": x}, return_type="dataframe")
    b.columns = [f"vix_s{i + 1}" for i in range(b.shape[1])]
    b.index = x.index
    # cr() basis sums to 1, so drop one column to avoid collinearity with the intercept
    return b.iloc[:, 1:]


def firth_logit(y, X, max_iter=100, tol=1e-8):
    """Firth's penalized-likelihood logistic regression (Jeffreys prior).

    Returns coefficients, Wald standard errors from the penalized information,
    and the penalized log-likelihood. Wald intervals are an approximation;
    profile-likelihood intervals would be slightly more accurate.
    """
    Xc = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    yv = np.asarray(y, float)
    beta = np.zeros(Xc.shape[1])
    for _ in range(max_iter):
        p = 1 / (1 + np.exp(-Xc @ beta))
        w = p * (1 - p)
        info = Xc.T @ (Xc * w[:, None])
        inv = np.linalg.inv(info)
        h = np.einsum("ij,jk,ik->i", Xc * np.sqrt(w)[:, None], inv, Xc * np.sqrt(w)[:, None])
        score = Xc.T @ (yv - p + h * (0.5 - p))
        step = inv @ score
        beta = beta + step
        if np.max(np.abs(step)) < tol:
            break
    p = 1 / (1 + np.exp(-Xc @ beta))
    info = Xc.T @ (Xc * (p * (1 - p))[:, None])
    se = np.sqrt(np.diag(np.linalg.inv(info)))
    ll = np.sum(yv * np.log(p) + (1 - yv) * np.log(1 - p)) + 0.5 * np.linalg.slogdet(info)[1]
    names = ["const"] + list(X.columns)
    return pd.Series(beta, names), pd.Series(se, names), ll, p


def hosmer_lemeshow(y, p, g=10):
    d = pd.DataFrame({"y": np.asarray(y), "p": np.asarray(p)})
    d["grp"] = pd.qcut(d["p"].rank(method="first"), g, labels=False)
    t = d.groupby("grp").agg(obs=("y", "sum"), exp=("p", "sum"), n=("y", "size"))
    stat = (((t.obs - t.exp) ** 2) / (t.exp * (1 - t.exp / t.n))).sum()
    return stat, stats.chi2.sf(stat, g - 2), t


def zs(s):
    return (s - s.mean()) / s.std()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- main
def main() -> None:
    df = load_monthly()
    y = df["y5"].astype(int)
    sd = df[ALL8].std()
    df = df.assign(abs_dvix=df["dvix"].abs(),
                   vix_x_dd=zs(df["log_vix"]) * zs(df["dd"]))  # centered interaction
    m0 = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial()).fit()

    rows, ors = [], []

    def record(name, desc, f, cols, k=None):
        k = len(cols) if k is None else k
        lr = 2 * (f.llf - m0.llf)
        rows.append(dict(model=name, description=desc, k=k, loglik=f.llf, AIC=f.aic, BIC=f.bic_llf,
                         AUC_in_sample=auc(y, f.predict()), LR_vs_M0=lr, p_vs_M0=stats.chi2.sf(lr, k)))
        ci = f.conf_int()
        for v in cols:
            if v in sd.index:
                s = sd[v]
            else:
                s = df[v].std() if v in df else 1.0
            ors.append(dict(model=name, predictor=v, label=LABELS.get(v, v),
                            OR_sd=np.exp(f.params[v] * s), lo=np.exp(ci.loc[v, 0] * s),
                            hi=np.exp(ci.loc[v, 1] * s), p=f.pvalues[v]))
        return f

    fits = {}
    fits["M1"] = record("M1", "VIX only", glm(y, df[M1]), M1)
    fits["M2"] = record("M2", "Macro and credit", glm(y, df[M2]), M2)
    fits["M4"] = record("M4", "All seven", glm(y, df[M4]), M4)

    # M5 / M5b: spline on log(VIX)
    B = spline_basis(df["log_vix"])
    X5 = pd.concat([B, df[[c for c in M4 if c != "log_vix"]]], axis=1)
    fits["M5"] = record("M5", "M4 with curved log(VIX)", glm(y, X5), [], k=X5.shape[1])
    fits["M5b"] = record("M5b", "Curved log(VIX) only", glm(y, B), [], k=B.shape[1])
    lr5 = 2 * (fits["M5"].llf - fits["M4"].llf)
    p5 = stats.chi2.sf(lr5, B.shape[1] - 1)
    lr5b = 2 * (fits["M5b"].llf - fits["M1"].llf)
    p5b = stats.chi2.sf(lr5b, B.shape[1] - 1)

    # M8 / M9
    fits["M8"] = record("M8", "VIX plus macro", glm(y, df[M8]), M8)
    M9 = M8 + ["dd", "vix_x_dd"]
    fits["M9"] = record("M9", "VIX plus macro, with VIX x drawdown", glm(y, df[M9]), M9)
    lr9 = 2 * (fits["M9"].llf - fits["M8"].llf)
    p9 = stats.chi2.sf(lr9, 2)

    # momentum vs drawdown overlap, and a curved change-in-VIX term
    side = []
    for name, cols in [("M4 without 12-month return", [c for c in M4 if c != "mom12"]),
                       ("M4 without drawdown", [c for c in M4 if c != "dd"]),
                       ("M1 + change in VIX", M1 + ["dvix"]),
                       ("M1 + |change in VIX|", M1 + ["abs_dvix"]),
                       ("M1 + change in VIX + |change in VIX|", M1 + ["dvix", "abs_dvix"]),
                       ("M8 + |change in VIX|", M8 + ["abs_dvix"])]:
        f = glm(y, df[cols])
        side.append(dict(model=name, k=len(cols), AIC=f.aic, BIC=f.bic_llf,
                         AUC_in_sample=auc(y, f.predict()),
                         notes="; ".join(f"{LABELS.get(c, c)} p={f.pvalues[c]:.3f}"
                                         for c in cols if c not in M1)))
    side = pd.DataFrame(side)
    side.to_csv(TABLES / "m6_overlap_and_dvix_checks.csv", index=False, float_format=FMT)

    # M7: Firth on M4
    b, se, llf, p7 = firth_logit(y, df[M4])
    firth = pd.DataFrame({"predictor": M4, "label": [LABELS[v] for v in M4],
                          "OR_sd_firth": np.exp(b[M4].values * sd[M4].values),
                          "lo": np.exp((b[M4] - 1.96 * se[M4]).values * sd[M4].values),
                          "hi": np.exp((b[M4] + 1.96 * se[M4]).values * sd[M4].values),
                          "p": 2 * stats.norm.sf(np.abs((b[M4] / se[M4]).values)),
                          "OR_sd_mle": np.exp(fits["M4"].params[M4].values * sd[M4].values)})
    firth["pct_change_vs_mle"] = 100 * (np.log(firth["OR_sd_firth"]) / np.log(firth["OR_sd_mle"]) - 1)
    firth.to_csv(TABLES / "m6_firth_vs_mle.csv", index=False, float_format=FMT)
    rows.append(dict(model="M7", description="Firth logistic on M4", k=7, loglik=np.nan, AIC=np.nan,
                     BIC=np.nan, AUC_in_sample=auc(y, p7), LR_vs_M0=np.nan, p_vs_M0=np.nan))
    # Firth on M8 too (smaller model), for the final candidate
    b8, se8, _, _ = firth_logit(y, df[M8])
    firth8 = pd.DataFrame({"predictor": M8, "OR_sd_firth": np.exp(b8[M8].values * sd[M8].values),
                           "OR_sd_mle": np.exp(fits["M8"].params[M8].values * sd[M8].values)})
    firth8.to_csv(TABLES / "m6_firth_vs_mle_m8.csv", index=False, float_format=FMT)

    # M6: lasso with the penalty tuned by time-series CV (expanding window, log loss)
    X = df[ALL8].values
    Cs = np.logspace(-2.5, 1.5, 40)
    tscv = TimeSeriesSplit(n_splits=5)
    cv_loss = []
    for C in Cs:
        losses = []
        for tr, te in tscv.split(X):
            if y.iloc[tr].nunique() < 2:
                continue
            mdl = make_pipeline(StandardScaler(), LogisticRegression(
                penalty="l1", solver="liblinear", C=C, max_iter=5000, random_state=SEED))
            mdl.fit(X[tr], y.iloc[tr])
            pr = np.clip(mdl.predict_proba(X[te])[:, 1], 1e-6, 1 - 1e-6)
            yt = y.iloc[te].values
            losses.append(-np.mean(yt * np.log(pr) + (1 - yt) * np.log(1 - pr)))
        cv_loss.append(np.mean(losses))
    cv_loss = np.array(cv_loss)
    best_C = Cs[np.argmin(cv_loss)]
    path = []
    for C in Cs:
        mdl = make_pipeline(StandardScaler(), LogisticRegression(
            penalty="l1", solver="liblinear", C=C, max_iter=5000, random_state=SEED)).fit(X, y)
        path.append(mdl[-1].coef_[0])
    path = pd.DataFrame(path, columns=ALL8, index=Cs)
    lasso_best = make_pipeline(StandardScaler(), LogisticRegression(
        penalty="l1", solver="liblinear", C=best_C, max_iter=5000, random_state=SEED)).fit(X, y)
    coefs = pd.Series(lasso_best[-1].coef_[0], index=ALL8)
    lasso_tab = pd.DataFrame({"label": [LABELS[v] for v in ALL8], "coef_per_sd": coefs.values,
                              "OR_per_sd": np.exp(coefs.values),
                              "selected": coefs.abs().values > 1e-3},  # ignore numerically-zero coefs
                             index=ALL8)
    lasso_tab.to_csv(TABLES / "m6_lasso_selected.csv", float_format=FMT)
    pd.DataFrame({"C": Cs, "cv_log_loss": cv_loss}).to_csv(TABLES / "m6_lasso_cv.csv", index=False,
                                                           float_format=FMT)
    base_loss = []
    for tr, te in tscv.split(X):
        pr = np.full(len(te), y.iloc[tr].mean())
        yt = y.iloc[te].values
        base_loss.append(-np.mean(yt * np.log(pr) + (1 - yt) * np.log(1 - pr)))
    base_loss = float(np.mean(base_loss))
    rows.append(dict(model="M6", description="Lasso on all 8 predictors", k=int(lasso_tab.selected.sum()),
                     loglik=np.nan, AIC=np.nan, BIC=np.nan,
                     AUC_in_sample=auc(y, lasso_best.predict_proba(X)[:, 1]), LR_vs_M0=np.nan, p_vs_M0=np.nan))

    comp = pd.DataFrame(rows).set_index("model").loc[["M1", "M2", "M4", "M5", "M5b", "M6", "M7", "M8", "M9"]]
    comp.to_csv(TABLES / "m6_model_comparison.csv", float_format=FMT)
    pd.DataFrame(ors).to_csv(TABLES / "m6_odds_ratios.csv", index=False, float_format=FMT)

    # ------------------------------------------------------------ link functions
    links = {"logit": sm.families.links.Logit(), "probit": sm.families.links.Probit(),
             "cloglog": sm.families.links.CLogLog()}
    lk = []
    for spec, cols in [("M1", M1), ("M2", M2), ("M8", M8)]:
        for lname, l in links.items():
            f = glm(y, df[cols], link=l)
            lk.append(dict(specification=spec, link=lname, AIC=f.aic, BIC=f.bic_llf,
                           AUC_in_sample=auc(y, f.predict())))
    lk = pd.DataFrame(lk)
    lk["dAIC_vs_logit"] = lk["AIC"] - lk.groupby("specification")["AIC"].transform(
        lambda s: s.iloc[0])
    lk.to_csv(TABLES / "m6_link_functions.csv", index=False, float_format=FMT)

    # ------------------------------------------------------------ diagnostics for leading models
    diag, hl_tables, acfs, top_infl = [], {}, {}, {}
    for name, cols in [("M1", M1), ("M2", M2), ("M8", M8)]:
        f = fits[name]
        p = f.predict()
        hl, hl_p, t = hosmer_lemeshow(y, p)
        hl_tables[name] = t
        resid = f.resid_pearson
        lb = acorr_ljungbox(resid, lags=[1, 3, 6, 12], return_df=True)
        acfs[name] = sm.tsa.acf(resid, nlags=12)
        cooks = pd.Series(f.get_influence().cooks_distance[0], index=df.index)
        top = cooks.sort_values(ascending=False).head(5)
        top_infl[name] = ", ".join(f"{d:%b %Y}" for d in top.index)
        keep = ~df.index.isin(top.index)
        fd = glm(y[keep], df.loc[keep, cols])
        max_shift = max(abs(np.exp(fd.params[c] * sd[c]) / np.exp(f.params[c] * sd[c]) - 1) for c in cols)
        hac = sm.GLM(y, sm.add_constant(df[cols]), family=sm.families.Binomial()).fit(
            cov_type="HAC", cov_kwds={"maxlags": 3})
        diag.append(dict(model=name, HL_stat=hl, HL_p=hl_p, LjungBox_p_lag1=lb.loc[1, "lb_pvalue"],
                         LjungBox_p_lag12=lb.loc[12, "lb_pvalue"], acf_lag1=acfs[name][1],
                         max_VIF=np.nan if len(cols) == 1 else max(
                             variance_inflation_factor(sm.add_constant(df[cols]).values, i)
                             for i in range(1, len(cols) + 1)),
                         top5_influential=top_infl[name],
                         max_OR_shift_without_top5_pct=100 * max_shift,
                         max_SE_ratio_HAC=float((hac.bse[cols] / f.bse[cols]).max())))
    diag = pd.DataFrame(diag)
    diag.to_csv(TABLES / "m6_diagnostics.csv", index=False, float_format=FMT)

    # ------------------------------------------------------------ figures
    # fig13: lasso path and CV curve
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ax = axes[0]
    for v in ALL8:
        ax.plot(np.log10(Cs), path[v], label=LABELS[v], lw=1.4)
    ax.axvline(np.log10(best_C), color="black", ls="--", lw=0.8)
    ax.axhline(0, color="grey", lw=0.6)
    ax.set_xlabel("log10(C)  (left = stronger penalty)")
    ax.set_ylabel("Coefficient per 1 SD")
    ax.set_title("Lasso path (dashed = penalty chosen by time-series CV)")
    ax.legend(fontsize=7, frameon=False, loc="upper left")
    ax = axes[1]
    ax.plot(np.log10(Cs), cv_loss, color=ACCENT)
    ax.axhline(base_loss, color=EVENT_C, ls=":", lw=1, label="Baseline (historical rate)")
    ax.axvline(np.log10(best_C), color="black", ls="--", lw=0.8)
    ax.set_xlabel("log10(C)")
    ax.set_ylabel("Average log loss on later folds")
    ax.set_title("Time-series cross-validation for the lasso")
    ax.legend(fontsize=8, frameon=False)
    save(fig, "fig13_lasso_path_cv.png")

    # fig14: shape of the VIX effect (spline vs. log-linear), VIX-only models
    grid = pd.Series(np.linspace(df["log_vix"].min(), df["log_vix"].max(), 200))
    allx = pd.concat([df["log_vix"], grid], ignore_index=True)
    Ball = spline_basis(allx)
    Bg = Ball.iloc[len(df):]
    f5b = fits["M5b"]
    Xg = sm.add_constant(Bg, has_constant="add")
    eta = Xg.values @ f5b.params.values
    se_eta = np.sqrt(np.einsum("ij,jk,ik->i", Xg.values, f5b.cov_params().values, Xg.values))
    f1 = fits["M1"]
    eta1 = f1.params["const"] + f1.params["log_vix"] * grid.values
    expit = lambda z: 1 / (1 + np.exp(-z))  # noqa: E731
    fig, ax = plt.subplots(figsize=(7, 4))
    vix = np.exp(grid.values)
    ax.fill_between(vix, expit(eta - 1.96 * se_eta), expit(eta + 1.96 * se_eta), color=UP_C, alpha=0.15)
    ax.plot(vix, expit(eta), color=UP_C, label="Curved (spline, M5b)")
    ax.plot(vix, expit(eta1), color=ACCENT, ls="--", label="Log-linear (M1)")
    ax.set_xscale("log")
    ax.set_xticks([10, 15, 20, 30, 40, 60], ["10", "15", "20", "30", "40", "60"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("VIX at the end of month t (log scale)")
    ax.set_ylabel("Predicted chance of a 5%+ drop next month")
    ax.set_title("Is the VIX effect a straight line on the log-odds scale?")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig14_vix_effect_shape.png")

    # fig15: diagnostics for M8 (calibration and residual autocorrelation)
    t8 = hl_tables["M8"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ax = axes[0]
    ax.plot([0, t8["exp"].div(t8["n"]).max() * 1.1], [0, t8["exp"].div(t8["n"]).max() * 1.1],
            color="grey", ls="--", lw=0.8)
    ax.scatter(t8["exp"] / t8["n"], t8["obs"] / t8["n"], color=ACCENT)
    ax.set_xlabel("Average predicted probability (decile of months)")
    ax.set_ylabel("Share of months followed by a 5%+ drop")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title("M8 in-sample calibration (dashed = perfect)")
    ax = axes[1]
    a = acfs["M8"]
    ax.bar(range(1, 13), a[1:], color=ACCENT)
    band = 1.96 / np.sqrt(len(y))
    ax.axhline(band, color=EVENT_C, ls=":", lw=1)
    ax.axhline(-band, color=EVENT_C, ls=":", lw=1)
    ax.set_xlabel("Lag (months)")
    ax.set_ylabel("Autocorrelation of Pearson residuals")
    ax.set_title("M8 residual autocorrelation (dotted = 95% band)")
    save(fig, "fig15_m8_diagnostics.png")

    # ------------------------------------------------------------ notes
    ors_df = pd.DataFrame(ors)
    lines = ["# Extended models and diagnostics (auto-generated)", "",
             "_Generated by `src/06_models_extended.py`. All fits are in-sample (full 441 months)._", "",
             "## Model comparison", "", df_to_markdown(comp), "",
             f"Spline tests: M5 vs M4 LR = {lr5:.2f} on {B.shape[1] - 1} df, p = {p5:.3f}; "
             f"M5b vs M1 LR = {lr5b:.2f}, p = {p5b:.3f}.", "",
             f"Interaction test: M9 vs M8 LR = {lr9:.2f} on 2 df, p = {p9:.3f}.", "",
             "## Odds ratios (per 1 SD)", "", df_to_markdown(ors_df[ors_df.model.isin(["M8", "M9"])], index=False), "",
             "## Momentum/drawdown overlap and curved change-in-VIX checks", "",
             df_to_markdown(side, index=False), "",
             "## Firth (M7) vs ordinary maximum likelihood (M4)", "", df_to_markdown(firth, index=False), "",
             df_to_markdown(firth8, index=False), "",
             "## Lasso (M6)", "",
             f"Penalty chosen by 5-fold time-series CV: C = {best_C:.4g}; CV log loss "
             f"{cv_loss.min():.4f} vs. baseline {base_loss:.4f}.", "", df_to_markdown(lasso_tab), "",
             "## Link functions", "", df_to_markdown(lk, index=False), "",
             "## Diagnostics", "", df_to_markdown(diag, index=False), ""]
    (REPORT / "models_extended_notes.md").write_text("\n".join(lines) + "\n")

    pd.set_option("display.width", 220)
    print(comp.round(3).to_string())
    print(f"\nspline M5 vs M4 p={p5:.3f}; M5b vs M1 p={p5b:.3f}; M9 vs M8 p={p9:.3f}")
    print("\n", ors_df[ors_df.model.isin(["M8", "M9"])].round(3).to_string())
    print("\n", side.round(3).to_string())
    print("\n", firth.round(3).to_string())
    print("\n", firth8.round(3).to_string())
    print(f"\nlasso best C={best_C:.4g} cv={cv_loss.min():.4f} base={base_loss:.4f}\n", lasso_tab.round(3).to_string())
    print("\n", lk.round(3).to_string())
    print("\n", diag.round(3).to_string())


if __name__ == "__main__":
    main()
