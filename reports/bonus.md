# Bonus analyses

## Day orders per user, before and after launch

| segment | users | day_orders_before | day_orders_after | change |
|---|---|---|---|---|
| night user | 8968 | 3.454 | 3.439 | -0.015 |
| no night order | 33032 | 3.399 | 3.437 | 0.038 |

Night users chose themselves, so a difference here is not proof that night delivery caused it.

## Night order forecast, 4 weeks after 22 Nov 2026

| week | Bengaluru | Gurugram | Hyderabad | Mumbai |
|---|---|---|---|---|
| 1 | 1148 | 633 | 580 | 1075 |
| 2 | 1123 | 628 | 568 | 1065 |
| 3 | 1098 | 623 | 556 | 1055 |
| 4 | 1073 | 619 | 544 | 1045 |

## Backtest on the last 14 days (weighted absolute error)

| city | model_error_pct | naive_error_pct |
|---|---|---|
| Bengaluru | 7.6 | 6.1 |
| Gurugram | 7.0 | 7.4 |
| Hyderabad | 6.9 | 9.1 |
| Mumbai | 11.0 | 8.5 |
