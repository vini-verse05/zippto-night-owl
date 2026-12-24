"""Step 4: run the 12 questions and write the answer table with queries."""
import re
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))
text = (ROOT / "sql" / "04_questions.sql").read_text()
blocks = re.findall(r"^-- (Q\d+): (.*?)\n(.*?;)", text, re.M | re.S)
assert len(blocks) == 12

summary = ["| Q | Question | Answer |", "|---|---|---|"]
details = []
for q, title, sql in blocks:
    df = con.execute(sql).df()
    rows = df.astype(object).values.tolist()
    answer = "<br>".join(", ".join(f"{c}: {v}" for c, v in zip(df.columns, r)) for r in rows)
    print(f"\n=== {q}: {title}\n{df.to_string(index=False)}")
    summary.append(f"| {q} | {title} | {answer} |")
    details += [f"### {q}: {title}", "", "```sql", sql.strip(), "```", ""]

(ROOT / "reports" / "answers.md").write_text(
    "\n".join(["# Answer table", ""] + summary + ["", "## Queries", ""] + details),
    encoding="utf-8")
con.close()