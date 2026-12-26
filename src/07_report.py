"""Step 7: paid-fee night scenario, then build the PDF report and CFO memo."""
from pathlib import Path
import duckdb
from markdown_pdf import MarkdownPdf, Section

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))

# Night margin per store-night if every user behaved like the paid-fee (control) group
df = con.execute("""
WITH night AS (
    SELECT * FROM order_economics WHERE is_night AND since_launch),
users AS (
    SELECT count(*) AS all_users,
           count(*) FILTER (WHERE experiment_group = 'control') AS control_users
    FROM raw_experiment_assignment),
paid AS (
    SELECT avg(net_revenue - rider_cost - packaging_cost)
               FILTER (WHERE experiment_group = 'control') AS margin,
           (count(*) FILTER (WHERE experiment_group = 'control') / any_value(control_users))
               / (count(*) / any_value(all_users)) AS volume_factor
    FROM night CROSS JOIN users)
SELECT store_id, city,
       round(avg(night_orders), 1) AS orders_now,
       round(avg(night_orders) * any_value(volume_factor), 1) AS orders_paid,
       round(any_value(store_cost) / any_value(margin), 1) AS breakeven,
       round(avg(night_orders) * any_value(volume_factor) * any_value(margin)
             - any_value(store_cost)) AS margin_per_night
FROM store_nights CROSS JOIN paid
GROUP BY store_id, city ORDER BY margin_per_night DESC""").df()
con.close()

rows = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
rows += ["| " + " | ".join(map(str, r)) + " |" for r in df.astype(object).values.tolist()]
(REPORTS / "night_scenario.md").write_text(
    "# Night margin by store with the delivery fee charged (Rs, excludes refunds)\n\n"
    + "\n".join(rows) + "\n", encoding="utf-8")

CSS = """body {font-family: sans-serif; font-size: 10pt;}
table {border-collapse: collapse;} td, th {border: 1px solid #999; padding: 2px 5px;}
pre {font-size: 8pt;}"""

def build(out, files):
    pdf = MarkdownPdf(toc_level=0)
    for f in files:
        pdf.add_section(Section((REPORTS / f).read_text(encoding="utf-8"), toc=False),
                        user_css=CSS)
    pdf.save(REPORTS / out)
    print("Wrote", out)

build("cfo_memo.pdf", ["cfo_memo.md"])
build("report.pdf", ["cfo_memo.md", "data_quality_log.md", "unit_economics.md",
                     "night_scenario.md", "experiment.md", "answers.md",
                     "bonus.md", "ai_judgment.md"])