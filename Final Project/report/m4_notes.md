# M4 preliminary full-sample fit (auto-generated)

Response `y5`; n = 441 months, 39 events. Predictors: log_vix, dvix, slope, credit, dff_chg, mom12, dd.

## Odds ratios per 1 SD

| predictor | label | OR_sd | OR_sd_lo | OR_sd_hi | OR_sd_lo_hac | OR_sd_hi_hac | p | p_hac |
|---|---|---|---|---|---|---|---|---|
| log_vix | log(VIX) | 1.383 | 0.7521 | 2.543 | 0.8066 | 2.371 | 0.2969 | 0.2385 |
| dvix | Change in VIX | 1.178 | 0.8578 | 1.619 | 0.8255 | 1.682 | 0.3108 | 0.3659 |
| slope | 10y-2y slope | 0.7205 | 0.4645 | 1.118 | 0.4481 | 1.158 | 0.1433 | 0.1761 |
| credit | Baa-10y spread | 1.418 | 0.8171 | 2.461 | 0.8748 | 2.299 | 0.2143 | 0.1564 |
| dff_chg | Change in fed funds | 0.7328 | 0.5248 | 1.023 | 0.504 | 1.065 | 0.06814 | 0.1036 |
| mom12 | 12-month return | 0.7885 | 0.3946 | 1.575 | 0.3713 | 1.674 | 0.5009 | 0.5362 |
| dd | Drawdown from 1-yr high | 1.043 | 0.4821 | 2.258 | 0.5227 | 2.083 | 0.9142 | 0.9042 |

## Fit statistics

| model | k | loglik | AIC | BIC | AUC_in_sample |
|---|---|---|---|---|---|
| M0 intercept only | 0 | -131.8 | 265.6 | 269.7 | 0.5 |
| M1 log(VIX) | 1 | -121.2 | 246.3 | 254.5 | 0.7231 |
| M4 seven predictors | 7 | -116.6 | 249.1 | 281.9 | 0.7599 |

## M1 for comparison (OR per doubling of VIX)

| model | OR_doubling | lo | hi | p | OR_sd |
|---|---|---|---|---|---|
| M1 log(VIX) only | 4.599 | 2.384 | 8.874 | 5.354e-06 | 2.081 |

Likelihood-ratio test of M4 vs. M0: chi2 = 30.49 on 7 df, p = 7.7e-05.

## Diagnostics

* Max |coef / SE| = 2.49; max SE (excl. intercept) = 5.1; converged = True. No sign of separation.
* Binned residuals: 1 of 20 bins outside +/-2 SE.

| index | VIF |
|---|---|
| log_vix | 2.941 |
| dvix | 1.149 |
| slope | 1.51 |
| credit | 3.128 |
| dff_chg | 1.021 |
| mom12 | 3.429 |
| dd | 5.877 |

## Predicted P(<= -5% next month), other predictors at medians

| vix | p | lo | hi |
|---|---|---|---|
| 15 | 0.05542 | 0.03402 | 0.08904 |
| 25 | 0.088 | 0.04172 | 0.1762 |
| 40 | 0.1323 | 0.03023 | 0.4273 |
