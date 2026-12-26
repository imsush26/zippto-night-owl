
import json
from pathlib import Path

import pandas as pd
import streamlit as st


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

ROOT = Path(__file__).resolve().parent


# --------------------------------------------------
# 2. LOAD DATA FILES
# --------------------------------------------------

@st.cache_data
def load_data():
    orders = pd.read_csv(
        ROOT / "cleaned_delivered_orders.csv.gz",
        compression="gzip"
    )

    with open(ROOT / "metrics.json", "r") as file:
        metrics = json.load(file)

    city = pd.read_csv(ROOT / "net_gmv_by_city.csv")
    experiment = pd.read_csv(ROOT / "experiment_summary.csv")

    return orders, metrics, city, experiment


try:
    orders, metrics, city, experiment = load_data()

except Exception as e:
    st.error(f"Error loading project files: {e}")
    st.info(
        "Check that app.py, metrics.json, net_gmv_by_city.csv, "
        "experiment_summary.csv and cleaned_delivered_orders.csv.gz "
        "are all in the repository root."
    )
    st.stop()


# --------------------------------------------------
# 3. DASHBOARD TITLE
# --------------------------------------------------

st.title("🌙 Zippto Night Owl — Night Delivery Performance")

st.caption(
    "Cleaned delivered orders | Launch window: "
    "28 Sep–22 Nov 2026 | IST"
)


# --------------------------------------------------
# 4. FILTER LAUNCH PERIOD
# --------------------------------------------------

# Safely interpret the since_launch column as Boolean
flag = orders["since_launch"]

if flag.dtype != bool:
    flag = (
        flag.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

launch = orders.loc[flag].copy()

period = st.selectbox(
    "Select Order Period",
    ["All", "Night", "Day"]
)

if period == "All":
    view = launch
else:
    view = launch.loc[
        launch["period"].astype(str).str.lower() == period.lower()
    ]


# --------------------------------------------------
# 5. KEY PERFORMANCE INDICATORS
# --------------------------------------------------

st.subheader("Key Performance Indicators")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Clean Delivered Orders",
    f"{metrics['cleaned_delivered_orders_all_weeks']:,}"
)

c2.metric(
    "Launch Orders",
    f"{metrics['since_launch_orders']:,}"
)

c3.metric(
    "Night Order Share",
    f"{metrics['since_launch_night_share_pct']:.2f}%"
)

c4.metric(
    "Night Contribution / Order",
    f"₹{metrics['night_contribution_margin_per_order']:,.2f}"
)


# --------------------------------------------------
# 6. NIGHT VS DAY PERFORMANCE
# --------------------------------------------------

st.subheader("Night vs Day Operating Performance")

perf = pd.DataFrame({
    "Period": ["Night", "Day"],

    "Orders": [
        metrics["since_launch_night_orders"],
        metrics["since_launch_day_orders"]
    ],

    "AOV (₹)": [
        metrics["night_aov_gmv"],
        metrics["day_aov_gmv"]
    ],

    "On-time (%)": [
        metrics["night_on_time_pct"],
        metrics["day_on_time_pct"]
    ],

    "Refund Rate (%)": [
        metrics["night_refund_rate_pct"],
        metrics["day_refund_rate_pct"]
    ],

    "Contribution / Order (₹)": [
        metrics["night_contribution_margin_per_order"],
        metrics["day_contribution_margin_per_order"]
    ]
})

st.dataframe(
    perf,
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# 7. CITY-WISE NET GMV
# --------------------------------------------------

st.subheader("City-wise Net GMV Since Launch")

left, right = st.columns(2)

with left:

    st.bar_chart(
        city.set_index("city_clean")["net_gmv"]
    )

    st.dataframe(
        city[
            [
                "city_clean",
                "orders",
                "gmv",
                "refunded_gmv",
                "net_gmv"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )


# --------------------------------------------------
# 8. CITY-WISE NIGHT CONTRIBUTION MARGIN
# --------------------------------------------------

with right:

    st.subheader("City-level Night Contribution Margin")

    q7 = pd.DataFrame({
        "City": [
            "Hyderabad",
            "Gurugram",
            "Mumbai",
            "Bengaluru"
        ],

        "Contribution Margin / Night Order (₹)": [
            -52.143089,
            -50.654696,
            -9.408401,
            -1.769188
        ]
    }).sort_values(
        "Contribution Margin / Night Order (₹)"
    )

    st.bar_chart(
        q7.set_index("City")
    )

    st.caption(
        "City cost allocation includes every night-enabled "
        "store-night, including zero-order nights."
    )


# --------------------------------------------------
# 9. EXPERIMENT ANALYSIS
# --------------------------------------------------

st.subheader("Experiment: Night Orders per Assigned User")

st.dataframe(
    experiment,
    use_container_width=True,
    hide_index=True
)

st.metric(
    "Free-delivery vs Control Lift",
    f"{metrics['experiment_lift_pct']:.2f}%"
)


# --------------------------------------------------
# 10. EXPLORE CLEANED DELIVERED ORDERS
# --------------------------------------------------

st.subheader("Explore Cleaned Delivered Orders")

st.caption(
    f"Showing {len(view):,} rows for the selected period. "
    "Display is capped at 5,000 rows."
)

display_columns = [
    "order_id",
    "created_ist",
    "city_clean",
    "period",
    "gmv",
    "discount",
    "delivery_fee",
    "refund_gmv",
    "net_gmv",
    "delivered_minutes",
    "promised_minutes"
]

st.dataframe(
    view[display_columns].head(5000),
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# 11. FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl | Data Analytics Project | "
    "Night Delivery Performance Analysis"
)
