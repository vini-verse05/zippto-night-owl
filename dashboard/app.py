"""Step 6: Zippto night delivery dashboard."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

DATA = Path(__file__).resolve().parents[1] / "data" / "processed"
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    o = pd.read_parquet(DATA / "order_economics.parquet")
    s = pd.read_parquet(DATA / "store_nights.parquet")
    o["week_no"] = o.week_no.astype(int)
    # Share each city's weekly night store cost equally across its night orders
    s["week_no"] = (pd.to_datetime(s.order_date) - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    cost = s.groupby(["city", "week_no"]).store_cost.sum()
    night = o.is_night & o.since_launch
    per_order = cost / o[night].groupby(["city", "week_no"]).size()
    keys = pd.MultiIndex.from_frame(o[["city", "week_no"]])
    o["store_cost"] = per_order.reindex(keys).fillna(0).to_numpy() * night.to_numpy()
    o["margin"] = o.net_revenue - o.rider_cost - o.packaging_cost - o.store_cost
    return o

df = load()

st.sidebar.header("Filters")
def pick(label, col):
    options = sorted(df[col].dropna().unique())
    return st.sidebar.multiselect(label, options, default=options)

cities = pick("City", "city")
bands = pick("Hour band", "hour_band")
groups = pick("Experiment group", "experiment_group")
last = int(df.week_no.max())
weeks = st.sidebar.slider("Weeks (launch is week 9)", 1, last, (9, last))

f = df[df.city.isin(cities) & df.hour_band.isin(bands)
       & df.experiment_group.isin(groups) & df.week_no.between(*weeks)]

st.title("Zippto: midnight delivery")
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

per_customer = f.groupby("customer_id").size()
cards = [("Orders", f"{len(f):,}"),
         ("GMV", f"Rs {f.gmv.sum() / 1e7:.2f} cr"),
         ("AOV", f"Rs {f.gmv.mean():.2f}"),
         ("Margin / order", f"Rs {f.margin.mean():.2f}"),
         ("Repeat rate", f"{(per_customer >= 2).mean():.2%}"),
         ("On-time", f"{f.on_time.astype(float).mean():.2%}")]
for column, (label, value) in zip(st.columns(6), cards):
    column.metric(label, value)
st.caption("Repeat rate: share of customers with 2+ orders in the current selection. "
           "Margin follows the cost sheet; refunds are not deducted. Night store cost "
           "is shared across night orders by city and week.")

def summary(data, by):
    g = data.groupby(by)
    return g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                 margin_per_order=("margin", "mean"),
                 on_time_pct=("on_time", lambda x: 100 * x.astype(float).mean())
                 ).round(2).reset_index()

trend_tab, compare_tab, drill_tab = st.tabs(["Weekly trend", "Compare", "Drill down"])

with trend_tab:
    metric = st.selectbox("Metric", ["orders", "gmv", "aov", "margin_per_order", "on_time_pct"])
    weekly = summary(f, ["week_no", "experiment_group"])
    st.plotly_chart(px.line(weekly, x="week_no", y=metric, color="experiment_group",
                            markers=True), width="stretch")

with compare_tab:
    by = st.radio("Group by", ["city", "hour_band", "experiment_group"], horizontal=True)
    table = summary(f, by)
    st.plotly_chart(px.bar(table, x=by, y="margin_per_order", title="Margin per order (Rs)"),
                    width="stretch")
    st.dataframe(table, hide_index=True, width="stretch")

with drill_tab:
    city = st.selectbox("1. City", sorted(f.city.unique()))
    in_city = f[f.city == city]
    st.dataframe(summary(in_city, "store_id"), hide_index=True, width="stretch")
    store = st.selectbox("2. Store", sorted(in_city.store_id.unique()))
    in_store = in_city[in_city.store_id == store]
    st.dataframe(summary(in_store, "order_date"), hide_index=True, width="stretch")
    day = st.selectbox("3. Date", sorted(in_store.order_date.unique()),
                       format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y"))
    cols = ["order_id", "created_ist", "customer_id", "hour_band", "experiment_group",
            "gmv", "discount", "delivery_fee", "margin", "on_time"]
    st.dataframe(in_store[in_store.order_date == day][cols], hide_index=True,
                 width="stretch")