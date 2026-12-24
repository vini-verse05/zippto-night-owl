"""Step 3: contribution margin by hour band and city (since launch)."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))
sheet = (ROOT / "data" / "raw" / "cost_sheet.json").as_posix()
con.execute(f"CREATE OR REPLACE TABLE raw_cost_sheet AS SELECT * FROM read_json_auto('{sheet}')")
con.execute((ROOT / "sql" / "03_unit_economics.sql").read_text())

def per_order(group):
    """group is a column list, so totals are summed first and divided once."""
    return f"""
    SELECT {group}, sum(orders) AS orders,
        round(sum(net_revenue) / sum(orders), 2) AS net_rev,
        round(sum(rider) / sum(orders), 2) AS rider,
        round(sum(packaging) / sum(orders), 2) AS packaging,
        round(sum(store_cost) / sum(orders), 2) AS store,
        round(sum(net_revenue - rider - packaging - store_cost) / sum(orders), 2) AS margin,
        round(sum(net_revenue - rider - packaging - store_cost - refunds)
              / sum(orders), 2) AS margin_after_refunds,
        round(sum(net_revenue - rider - packaging - store_cost)) AS total_margin
    FROM (SELECT *, CASE WHEN hour_band = '00-04 Night' THEN 'night' ELSE 'day' END
          AS period FROM margin_city_band)
    GROUP BY {group} ORDER BY {group}"""

sections = {
    "Night vs day": per_order("period"),
    "By hour band": per_order("hour_band"),
    "Night by city": f"SELECT * FROM ({per_order('city, period')}) WHERE period = 'night' ORDER BY margin",
    "City x hour band": per_order("city, hour_band"),
    "Store-nights": """
        SELECT count(*) AS store_nights,
            count(*) FILTER (WHERE night_orders = 0) AS empty_store_nights,
            round(avg(night_orders), 1) AS avg_orders,
            sum(store_cost) AS total_store_cost
        FROM store_nights""",
    "Break-even night orders per store-night": """
        SELECT round(any_value(store_cost) / (
            SELECT avg(net_revenue - rider_cost - packaging_cost)
            FROM order_economics WHERE is_night AND since_launch), 1) AS breakeven_orders,
            round(avg(night_orders), 1) AS actual_orders
        FROM store_nights""",
    "Night orders at stores not night-enabled": """
        SELECT count(*) AS n FROM order_economics o
        JOIN raw_stores s USING (store_id)
        WHERE o.is_night AND o.since_launch AND NOT s.night_enabled""",
}
lines = ["# Unit economics, since 28 September 2026 (Rs per delivered order)"]
for title, sql in sections.items():
    df = con.execute(sql).df()
    print(f"\n=== {title}\n{df.to_string(index=False)}")
    cols = list(df.columns)
    lines += ["", f"## {title}", "", "| " + " | ".join(cols) + " |",
              "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(map(str, row)) + " |"
              for row in df.astype(object).values.tolist()]
(ROOT / "reports" / "unit_economics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

# Reconciliation checks
assert con.execute("SELECT sum(store_cost) FROM margin_city_band").fetchone()[0] == \
       con.execute("SELECT sum(store_cost) FROM store_nights").fetchone()[0]
assert con.execute("SELECT sum(orders) FROM margin_city_band").fetchone()[0] == \
       con.execute("SELECT count(*) FROM delivered_orders WHERE since_launch").fetchone()[0]
out = (ROOT / "data" / "processed").as_posix()
con.execute(f"COPY store_nights TO '{out}/store_nights.parquet' (FORMAT parquet)")
con.execute(f"COPY order_economics TO '{out}/order_economics.parquet' (FORMAT parquet)")
con.close()