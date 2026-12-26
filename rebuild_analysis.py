from pathlib import Path
import zipfile, json
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
assign = pd.read_csv(RAW / "experiment_assignment.csv")
stores = pd.read_csv(RAW / "stores.csv")
rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")
cost = json.loads((RAW / "cost_sheet.json").read_text())

raw_rows = len(orders)
utc_rows = int(orders.created_at.astype(str).str.endswith("Z").sum())
duplicate_rows = int(orders.order_id.duplicated().sum())
orders = orders.drop_duplicates("order_id", keep="first").copy()

utc = orders.created_at.astype(str).str.endswith("Z")
orders["created_ist"] = pd.NaT
orders.loc[utc, "created_ist"] = pd.to_datetime(
    orders.loc[utc, "created_at"], utc=True
).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
orders.loc[~utc, "created_ist"] = pd.to_datetime(orders.loc[~utc, "created_at"])

city_map = {
    "mumbai":"Mumbai", "bombay":"Mumbai",
    "bengaluru":"Bengaluru", "bangalore":"Bengaluru", "blr":"Bengaluru",
    "gurugram":"Gurugram", "gurgaon":"Gurugram",
    "hyderabad":"Hyderabad", "hyd":"Hyderabad"
}
orders["city_clean"] = orders.city.str.strip().str.lower().map(city_map)
orders = orders.loc[~orders.is_test.astype(bool)].copy()

refunds = orders.loc[orders.status.eq("REFUNDED")].copy()
refunds["base_order_id"] = refunds.order_id.str.replace(r"-R$", "", regex=True)
refund_by_order = refunds.groupby("base_order_id").gmv.sum().abs()

delivered = orders.loc[orders.status.eq("DELIVERED")].copy()
delivered["refund_gmv"] = delivered.order_id.map(refund_by_order).fillna(0)
delivered["net_gmv"] = delivered.gmv - delivered.refund_gmv
delivered["order_date"] = delivered.created_ist.dt.normalize()
delivered["hour"] = delivered.created_ist.dt.hour
delivered["period"] = np.where(delivered.hour < 4, "night", "day")
delivered["since_launch"] = delivered.created_ist >= pd.Timestamp("2026-09-28")
delivered = delivered.merge(rider_cost, on="hour", validate="many_to_one")
delivered["net_revenue"] = cost["gross_margin_on_goods"] * (
    delivered.gmv - delivered.discount
) + delivered.delivery_fee
delivered["rider_cost"] = delivered.rider_cost_per_order
delivered["packaging_cost"] = cost["packaging_cost_per_order"]
delivered["direct_contribution"] = (
    delivered.net_revenue - delivered.rider_cost - delivered.packaging_cost
)

launch = delivered.loc[delivered.since_launch].copy()
night = launch.loc[launch.period.eq("night")]
day = launch.loc[launch.period.eq("day")]

last_date = launch.created_ist.max().normalize()
night_dates = pd.date_range("2026-09-28", last_date, freq="D")
night_stores = stores.loc[stores.night_enabled.astype(bool)]
store_nights = night_stores.assign(key=1).merge(
    pd.DataFrame({"night_date": night_dates, "key": 1}), on="key"
).drop(columns="key")
store_nights["night_store_cost"] = cost["night_store_cost_per_store_per_night_inr"]
store_nights.to_csv(OUT / "night_store_nights.csv", index=False)

delivered["created_ist"] = delivered.created_ist.dt.strftime("%Y-%m-%d %H:%M:%S")
delivered["order_date"] = delivered.order_date.dt.strftime("%Y-%m-%d")
delivered.to_csv(OUT / "cleaned_delivered_orders.csv", index=False)

print("Raw rows:", raw_rows)
print("Duplicate rows removed:", duplicate_rows)
print("UTC-stamped raw rows:", utc_rows)
print("Clean delivered orders:", len(delivered))
print("Launch orders:", len(launch), "| night:", len(night), "| day:", len(day))
print("Night store cost:", store_nights.night_store_cost.sum())
