"""Step 5: free night delivery vs control. One row per assigned user."""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))

u = con.execute("""
WITH o AS (
  SELECT customer_id,
    count(*) FILTER (WHERE since_launch AND is_night) AS night_orders,
    count(*) FILTER (WHERE since_launch AND NOT is_night) AS day_orders,
    count(*) FILTER (WHERE NOT since_launch) AS pre_orders,
    sum(gmv) FILTER (WHERE NOT since_launch) AS pre_gmv,
    sum(gmv) FILTER (WHERE since_launch AND is_night) AS night_gmv,
    sum(net_revenue - rider_cost - packaging_cost)
        FILTER (WHERE since_launch AND is_night) AS night_margin,
    sum(net_revenue - rider_cost - packaging_cost)
        FILTER (WHERE since_launch) AS total_margin
  FROM order_economics GROUP BY customer_id)
SELECT e.customer_id, e.experiment_group AS grp, c.city, c.signup_date,
  coalesce(night_orders, 0) AS night_orders, coalesce(day_orders, 0) AS day_orders,
  coalesce(pre_orders, 0) AS pre_orders, coalesce(pre_gmv, 0) AS pre_gmv,
  coalesce(night_gmv, 0) AS night_gmv, coalesce(night_margin, 0) AS night_margin,
  coalesce(total_margin, 0) AS total_margin
FROM raw_experiment_assignment e
JOIN raw_customers c USING (customer_id)
LEFT JOIN o USING (customer_id)
""").df()
u["converted"] = (u.night_orders > 0).astype(float)
u["signup_day"] = (pd.to_datetime(u.signup_date) - pd.Timestamp("2026-01-01")).dt.days
T, C = u[u.grp == "free_delivery"], u[u.grp == "control"]

# 1. Randomisation checks
n = np.array([len(C), len(T)])
srm_p = stats.chisquare(n).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.city, u.grp))[1]
balance = []
for col in ["pre_orders", "pre_gmv", "signup_day"]:
    smd = (T[col].mean() - C[col].mean()) / np.sqrt((T[col].var() + C[col].var()) / 2)
    balance.append((col, C[col].mean(), T[col].mean(), smd,
                    stats.ttest_ind(T[col], C[col], equal_var=False).pvalue))
balance = pd.DataFrame(balance, columns=["covariate", "control", "free", "smd", "p_value"])

# 2. Effects
def row(name, c, t, diff, se):
    return dict(metric=name, control=c, free=t, diff=diff,
                ci_low=diff - 1.96 * se, ci_high=diff + 1.96 * se,
                lift_pct=100 * diff / abs(c),
                p_value=2 * stats.norm.sf(abs(diff / se)))

def mean_effect(name, col):
    c, t = C[col], T[col]
    se = np.sqrt(c.var() / len(c) + t.var() / len(t))
    return row(name, c.mean(), t.mean(), t.mean() - c.mean(), se)

def ratio_effect(name, num, den):
    """Per-order metric with users as the unit (delta method)."""
    def est(g):
        r = g[num].sum() / g[den].sum()
        resid = g[num] - r * g[den]
        return r, resid.var() / (len(g) * g[den].mean() ** 2)
    (rc, vc), (rt, vt) = est(C), est(T)
    return row(name, rc, rt, rt - rc, np.sqrt(vc + vt))

effects = pd.DataFrame([
    mean_effect("Night conversion (share of users)", "converted"),
    mean_effect("Night orders per user", "night_orders"),
    ratio_effect("Night AOV (Rs)", "night_gmv", "night_orders"),
    ratio_effect("Night margin per order before store cost (Rs)", "night_margin", "night_orders"),
    mean_effect("Night margin per user (Rs) [primary]", "night_margin"),
    mean_effect("Day orders per user", "day_orders"),
    mean_effect("Total margin per user (Rs)", "total_margin"),
])

# Robustness: same effects, adjusted for pre-experiment differences
adj = []
u["treated"] = (u.grp == "free_delivery").astype(int)
for col in ["converted", "night_orders", "night_margin", "total_margin"]:
    fit = smf.ols(f"{col} ~ treated + pre_orders + signup_day + city",
                  data=u).fit(cov_type="HC1")
    lo, hi = fit.conf_int().loc["treated"]
    adj.append(dict(metric=col, adjusted_diff=fit.params["treated"],
                    ci_low=lo, ci_high=hi, p_value=fit.pvalues["treated"]))
adj = pd.DataFrame(adj)

# 3. Novelty: weekly night orders per assigned user
w = con.execute("""
SELECT customer_id, week_no, count(*) AS n FROM delivered_orders
WHERE since_launch AND is_night GROUP BY ALL""").df()
wide = (w.pivot(index="customer_id", columns="week_no", values="n")
         .reindex(u.customer_id).fillna(0))
weekly = []
for wk in wide.columns:
    x = wide[wk].to_numpy()
    c, t = x[(u.grp == "control").to_numpy()], x[(u.grp != "control").to_numpy()]
    se = np.sqrt(c.var(ddof=1) / len(c) + t.var(ddof=1) / len(t))
    d = t.mean() - c.mean()
    weekly.append(dict(week=int(wk), control=c.mean(), free=t.mean(), diff=d,
                       ci_low=d - 1.96 * se, ci_high=d + 1.96 * se,
                       lift_pct=100 * d / c.mean()))
weekly = pd.DataFrame(weekly)

# Does the gap shrink over time? Fit one slope per user, then compare groups.
k = wide.columns.to_numpy(float)
k -= k.mean()
u["slope"] = wide.to_numpy() @ k / (k @ k)
T, C = u[u.grp == "free_delivery"], u[u.grp == "control"]
trend = pd.DataFrame([mean_effect("Weekly change in night orders per user", "slope")])
trend = trend.drop(columns="lift_pct")

# Report
def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.astype(object).values.tolist():
        out.append("| " + " | ".join(
            f"{v:.4g}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)

parts = ["# Experiment readout",
         "## Randomisation",
         f"Control {n[0]:,}, free delivery {n[1]:,}. Sample ratio p = {srm_p:.3f}. "
         f"City mix p = {city_p:.3f}.",
         md(balance), "## Effects (difference = free minus control, 95% CI)", md(effects),
         "## Adjusted for covariates", md(adj),
         "## Week by week", md(weekly), "## Trend (novelty check)", md(trend)]
report = "\n\n".join(parts) + "\n"
print(report)
(ROOT / "reports" / "experiment.md").write_text(report, encoding="utf-8")
weekly.to_csv(ROOT / "data" / "processed" / "experiment_weekly.csv", index=False)
effects.to_csv(ROOT / "data" / "processed" / "experiment_effects.csv", index=False)
con.close()