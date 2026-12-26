import json
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
orders = pd.read_csv(
    DATA / "cleaned_delivered_orders.csv.gz",
    compression="gzip"
)
metrics = json.loads((DATA / "metrics.json").read_text())
city = pd.read_csv(DATA / "net_gmv_by_city.csv")
experiment = pd.read_csv(DATA / "experiment_summary.csv")

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
st.title("🌙 Zippto Night Owl — Night Delivery Performance")
st.caption("Cleaned delivered orders | Launch window: 28 Sep–22 Nov 2026 | IST")
launch = orders.loc[orders.since_launch.astype(bool)].copy()
period = st.selectbox("Order period", ["All", "Night", "Day"])
view = launch if period == "All" else launch.loc[launch.period.eq(period.lower())]
c1,c2,c3,c4 = st.columns(4)
c1.metric("Clean delivered orders", f"{metrics['cleaned_delivered_orders_all_weeks']:,}")
c2.metric("Launch orders", f"{metrics['since_launch_orders']:,}")
c3.metric("Night order share", f"{metrics['since_launch_night_share_pct']:.2f}%")
c4.metric("Night contribution / order", f"₹{metrics['night_contribution_margin_per_order']:,.2f}")
st.subheader("Night vs day operating performance")
perf = pd.DataFrame({
 "Period":["Night","Day"], "Orders":[metrics["since_launch_night_orders"],metrics["since_launch_day_orders"]],
 "AOV (₹)":[metrics["night_aov_gmv"],metrics["day_aov_gmv"]],
 "On-time (%)":[metrics["night_on_time_pct"],metrics["day_on_time_pct"]],
 "Refund rate (%)":[metrics["night_refund_rate_pct"],metrics["day_refund_rate_pct"]],
 "Contribution / order (₹)":[metrics["night_contribution_margin_per_order"],metrics["day_contribution_margin_per_order"]]})
st.dataframe(perf,use_container_width=True,hide_index=True)
left,right=st.columns(2)
with left:
 st.subheader("Net GMV by city since launch")
 st.bar_chart(city.set_index("city_clean")["net_gmv"])
 st.dataframe(city[["city_clean","orders","gmv","refunded_gmv","net_gmv"]],use_container_width=True,hide_index=True)
with right:
 st.subheader("City-level night contribution margin")
 q7=pd.DataFrame({"City":["Hyderabad","Gurugram","Mumbai","Bengaluru"],"Contribution margin / night order (₹)":[-52.143089,-50.654696,-9.408401,-1.769188]}).sort_values("Contribution margin / night order (₹)")
 st.bar_chart(q7.set_index("City"))
 st.caption("City cost allocation includes every night-enabled store-night in the city, including zero-order nights.")
st.subheader("Experiment: night orders per assigned user")
st.dataframe(experiment,use_container_width=True,hide_index=True)
st.metric("Free-delivery vs control lift",f"{metrics['experiment_lift_pct']:.2f}%")
st.subheader("Explore cleaned delivered orders")
st.caption(f"Showing {len(view):,} rows for the selected period. Display is capped at 5,000 rows.")
st.dataframe(view[["order_id","created_ist","city_clean","period","gmv","discount","delivery_fee","refund_gmv","net_gmv","delivered_minutes","promised_minutes"]].head(5000),use_container_width=True,hide_index=True)
