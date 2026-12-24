# Data quality log

## Issues

| Issue | Rows affected | Fix |
|---|---|---|
| UTC timestamps (raw rows) | 102,224 | Added 5h30m |
| City spelling not canonical (raw rows) | 102,359 | Mapped to 4 cities |
| Duplicate rows | 3,702 | Kept one row per order_id |
| Test orders (after de-duplication) | 900 | Removed |
| Refund rows (unique, non-test) | 10,005 | Moved to refunds table, joined to parent order |
| Cancelled orders | 8,661 | Kept, excluded from delivered_orders |
| UTC rows whose night/day label was wrong before conversion | 17,710 | Fixed by conversion |

## Row counts, before and after

| Stage | Rows |
|---|---|
| Raw rows | 340,249 |
| After de-duplication | 336,547 |
| After removing test orders | 335,647 |
| After separating refunds | 325,642 |
| Delivered orders | 316,981 |
