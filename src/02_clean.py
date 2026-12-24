"""Step 2: clean the data, run checks, write the data quality log."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))
con.execute((ROOT / "sql" / "02_cleaning.sql").read_text())

def one(sql):
    return con.execute(sql).fetchone()[0]

def count(table, where="true"):
    return one(f"SELECT count(*) FROM {table} WHERE {where}")

raw, dedup, valid = count("raw_orders"), count("dedup_orders"), count("valid_rows")
refunds = count("valid_rows", "status = 'REFUNDED'")
clean, delivered = count("orders_clean"), count("delivered_orders")
cancelled = count("orders_clean", "status = 'CANCELLED'")

# Checks: stop if something is wrong
assert count("stg_orders", "city IS NULL") == 0, "unmapped city spelling"
assert one("SELECT count(*) - count(DISTINCT order_id) FROM orders_clean") == 0
assert count("""(SELECT order_id FROM stg_orders GROUP BY order_id
    HAVING count(DISTINCT (created_ist, city, gmv, status, customer_id)) > 1)""") == 0, \
    "duplicate copies disagree"
assert count("orders_clean o JOIN raw_stores s USING (store_id)", "o.city <> s.city") == 0
assert count("refunds_clean r ANTI JOIN delivered_orders d USING (order_id)") == 0
assert count("delivered_orders", "refund_amount > gmv + 0.01") == 0

issues = [
    ("UTC timestamps (raw rows)", count("raw_orders", "created_at LIKE '%Z'"),
     "Added 5h30m"),
    ("City spelling not canonical (raw rows)",
     count("stg_orders", "city_raw <> city"), "Mapped to 4 cities"),
    ("Duplicate rows", raw - dedup, "Kept one row per order_id"),
    ("Test orders (after de-duplication)", dedup - valid, "Removed"),
    ("Refund rows (unique, non-test)", refunds,
     "Moved to refunds table, joined to parent order"),
    ("Cancelled orders", cancelled, "Kept, excluded from delivered_orders"),
    ("UTC rows whose night/day label was wrong before conversion",
     count("stg_orders", """created_at_raw LIKE '%Z' AND
        (hour(created_ist) < 4) <>
        (CAST(substr(created_at_raw, 12, 2) AS INT) < 4)"""), "Fixed by conversion"),
]
flow = [("Raw rows", raw), ("After de-duplication", dedup),
        ("After removing test orders", valid),
        ("After separating refunds", clean),
        ("Delivered orders", delivered)]

lines = ["# Data quality log", "", "## Issues", "",
         "| Issue | Rows affected | Fix |", "|---|---|---|"]
lines += [f"| {a} | {b:,} | {c} |" for a, b, c in issues]
lines += ["", "## Row counts, before and after", "",
          "| Stage | Rows |", "|---|---|"]
lines += [f"| {a} | {b:,} |" for a, b in flow]
report = "\n".join(lines) + "\n"
(ROOT / "reports" / "data_quality_log.md").write_text(report, encoding="utf-8")
print(report)

out = (ROOT / "data" / "processed").as_posix()
for t in ["orders_clean", "refunds_clean"]:
    con.execute(f"COPY {t} TO '{out}/{t}.parquet' (FORMAT parquet)")
print("All checks passed.")
con.close()