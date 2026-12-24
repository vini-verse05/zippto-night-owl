"""Step 1: load the raw CSVs into DuckDB and profile them. Changes no data."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))

TABLES = ["orders", "customers", "stores", "riders",
          "experiment_assignment", "cost_rider_by_hour"]
for t in TABLES:
    path = (ROOT / "data" / "raw" / f"{t}.csv").as_posix()
    # orders: keep created_at as text so the two formats stay visible
    opts = ", types={'created_at': 'VARCHAR'}" if t == "orders" else ""
    con.execute(f"CREATE OR REPLACE TABLE raw_{t} AS "
                f"SELECT * FROM read_csv('{path}', header=true{opts})")

def show(title, sql):
    print(f"\n=== {title}")
    print(con.execute(sql).df().to_string(index=False))

for t in TABLES:
    show(f"{t}: columns", f"SELECT column_name, column_type FROM (DESCRIBE raw_{t})")
    show(f"{t}: rows", f"SELECT count(*) AS n FROM raw_{t}")

show("Missing values in orders", """
    SELECT count(*) - count(promo_code) AS promo_code_null,
           count(*) - count(delivered_minutes) AS delivered_minutes_null
    FROM raw_orders""")

for col in ["city", "source_system", "status", "is_test"]:
    show(f"orders by {col}",
         f"SELECT '[' || {col} || ']' AS value, count(*) AS n "
         "FROM raw_orders GROUP BY 1 ORDER BY 2 DESC")

show("Timestamp format by source", """
    SELECT source_system, created_at LIKE '%Z' AS is_utc, count(*) AS n
    FROM raw_orders GROUP BY ALL ORDER BY ALL""")

show("Duplicates: naive exact match vs same order_id", """
    SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT * FROM raw_orders)) AS exact_copies,
           count(*) - count(DISTINCT order_id) AS repeated_order_id
    FROM raw_orders""")

show("Test orders", """
    SELECT customer_id, is_test, count(*) AS n, min(gmv) AS min_gmv, max(gmv) AS max_gmv
    FROM raw_orders WHERE is_test OR customer_id = 'C_TEST_QA' GROUP BY ALL""")

show("Refund rows", """
    SELECT count(*) AS n_rows,
           count(DISTINCT order_id) AS n_unique,
           count(*) FILTER (WHERE gmv < 0) AS negative_gmv,
           count(*) FILTER (WHERE order_id LIKE '%-R') AS with_R_suffix
    FROM raw_orders WHERE status = 'REFUNDED'""")

show("Refunds without a parent order", """
    SELECT count(*) AS orphans FROM raw_orders r
    WHERE r.status = 'REFUNDED' AND NOT EXISTS (
        SELECT 1 FROM raw_orders o
        WHERE o.order_id = replace(r.order_id, '-R', '') AND o.status = 'DELIVERED')""")

show("Experiment groups", """
    SELECT experiment_group, count(*) AS users, count(DISTINCT customer_id) AS unique_users
    FROM raw_experiment_assignment GROUP BY 1""")
con.close()