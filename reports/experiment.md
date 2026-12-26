# Experiment readout

## Randomisation

Control 20,902, free delivery 21,098. Sample ratio p = 0.339. City mix p = 0.492.

| covariate | control | free | smd | p_value |
|---|---|---|---|---|
| pre_orders | 3.414 | 3.408 | -0.002149 | 0.8257 |
| pre_gmv | 1973 | 1962 | -0.006074 | 0.5337 |
| signup_day | 13.43 | 16.38 | 0.02555 | 0.008847 |

## Effects (difference = free minus control, 95% CI)

| metric | control | free | diff | ci_low | ci_high | lift_pct | p_value |
|---|---|---|---|---|---|---|---|
| Night conversion (share of users) | 0.2118 | 0.2153 | 0.003531 | -0.004307 | 0.01137 | 1.668 | 0.3773 |
| Night orders per user | 0.6501 | 0.7467 | 0.09658 | 0.06696 | 0.1262 | 14.85 | 1.644e-10 |
| Night AOV (Rs) | 474.5 | 475.5 | 0.9932 | -4.207 | 6.193 | 0.2093 | 0.7081 |
| Night margin per order before store cost (Rs) | 61.99 | 37.26 | -24.73 | -25.87 | -23.59 | -39.89 | 0 |
| Night margin per user (Rs) [primary] | 40.3 | 27.82 | -12.48 | -14.16 | -10.8 | -30.96 | 4.114e-48 |
| Day orders per user | 3.421 | 3.454 | 0.03263 | -0.02598 | 0.09124 | 0.9537 | 0.2752 |
| Total margin per user (Rs) | 371.8 | 364.4 | -7.465 | -13.77 | -1.158 | -2.008 | 0.02035 |

## Adjusted for covariates

| metric | adjusted_diff | ci_low | ci_high | p_value |
|---|---|---|---|---|
| converted | 0.003559 | -0.004281 | 0.0114 | 0.3736 |
| night_orders | 0.09683 | 0.06721 | 0.1265 | 1.495e-10 |
| night_margin | -12.48 | -14.16 | -10.8 | 4.349e-48 |
| total_margin | -7.12 | -12.29 | -1.946 | 0.006992 |

## Week by week

| week | control | free | diff | ci_low | ci_high | lift_pct |
|---|---|---|---|---|---|---|
| 9 | 0.07937 | 0.1084 | 0.02903 | 0.02224 | 0.03582 | 36.57 |
| 10 | 0.07889 | 0.1003 | 0.02145 | 0.01491 | 0.02799 | 27.19 |
| 11 | 0.08511 | 0.09536 | 0.01025 | 0.003652 | 0.01685 | 12.05 |
| 12 | 0.07904 | 0.09044 | 0.0114 | 0.005114 | 0.01769 | 14.42 |
| 13 | 0.08014 | 0.0883 | 0.008166 | 0.001854 | 0.01448 | 10.19 |
| 14 | 0.08148 | 0.09167 | 0.01019 | 0.003811 | 0.01657 | 12.51 |
| 15 | 0.08186 | 0.08797 | 0.006112 | -0.0003056 | 0.01253 | 7.467 |
| 16 | 0.08425 | 0.08423 | -2.432e-05 | -0.006317 | 0.006268 | -0.02886 |

## Trend (novelty check)

| metric | control | free | diff | ci_low | ci_high | p_value |
|---|---|---|---|---|---|---|
| Weekly change in night orders per user | 0.0004665 | -0.002908 | -0.003375 | -0.004254 | -0.002495 | 5.37e-14 |
