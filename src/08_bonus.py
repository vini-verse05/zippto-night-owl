"""Step 8: day ordering by night users, and a 4-week night demand forecast."""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))

def md(df):
    rows = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(map(str, r)) + " |" for r in df.astype(object).values.tolist()]
    return "\n".join(rows)

# 1. Day orders per user, 8 weeks before and after launch
day = con.execute("""
WITH u AS (
    SELECT customer_id,
        count(*) FILTER (WHERE since_launch AND is_night) AS night_orders,
        count(*) FILTER (WHERE NOT since_launch AND NOT is_night) AS pre_day,
        count(*) FILTER (WHERE since_launch AND NOT is_night) AS post_day
    FROM delivered_orders GROUP BY customer_id)
SELECT CASE WHEN coalesce(night_orders, 0) > 0 THEN 'night user' ELSE 'no night order' END AS segment,
    count(*) AS users,
    round(avg(coalesce(pre_day, 0)), 3) AS day_orders_before,
    round(avg(coalesce(post_day, 0)), 3) AS day_orders_after,
    round(avg(coalesce(post_day, 0) - coalesce(pre_day, 0)), 3) AS change
FROM raw_customers LEFT JOIN u USING (customer_id)
GROUP BY 1 ORDER BY 1""").df()

# 2. Forecast: daily night orders per city = trend + day of week
d = con.execute("""
SELECT city, order_date, count(*) AS orders FROM delivered_orders
WHERE is_night AND since_launch GROUP BY ALL ORDER BY ALL""").df()
d["order_date"] = pd.to_datetime(d.order_date)
start, end = d.order_date.min(), d.order_date.max()

def features(x):
    return x.assign(t=(x.order_date - start).dt.days, dow=x.order_date.dt.dayofweek)

backtest, forecast = [], []
for city, g in d.groupby("city"):
    g = features(g)
    train = g[g.order_date <= end - pd.Timedelta(days=14)]
    test = g[g.order_date > end - pd.Timedelta(days=14)]
    fit = smf.ols("orders ~ t + C(dow)", train).fit()
    naive = test.order_date.dt.dayofweek.map(train.tail(7).set_index("dow").orders)
    backtest.append(dict(city=city,
        model_error_pct=round(100 * np.abs(fit.predict(test) - test.orders).sum() / test.orders.sum(), 1),
        naive_error_pct=round(100 * np.abs(naive - test.orders).sum() / test.orders.sum(), 1)))
    future = features(pd.DataFrame({"city": city,
        "order_date": pd.date_range(end + pd.Timedelta(days=1), periods=28)}))
    future["orders"] = smf.ols("orders ~ t + C(dow)", g).fit().predict(future)
    forecast.append(future)

forecast = pd.concat(forecast)
forecast["week"] = (forecast.order_date - end).dt.days.sub(1) // 7 + 1
weekly = forecast.pivot_table(index="week", columns="city", values="orders",
                              aggfunc="sum").round().astype(int).reset_index()
backtest = pd.DataFrame(backtest)

report = "\n\n".join(["# Bonus analyses",
    "## Day orders per user, before and after launch", md(day),
    "Night users chose themselves, so a difference here is not proof that night delivery caused it.",
    f"## Night order forecast, 4 weeks after {end:%d %b %Y}", md(weekly),
    "## Backtest on the last 14 days (weighted absolute error)", md(backtest)]) + "\n"
print(report)
(ROOT / "reports" / "bonus.md").write_text(report, encoding="utf-8")
forecast[["city", "order_date", "orders"]].to_csv(
    ROOT / "data" / "processed" / "night_forecast.csv", index=False)
con.close()