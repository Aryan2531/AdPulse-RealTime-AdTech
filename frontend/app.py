
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="AdPulse",
    page_icon="📊",
    layout="wide",
)

# Refresh the displayed data every 2 seconds.
st_autorefresh(interval=2000, key="adpulse_refresh")

st.title("📊 AdPulse – Advertising Intelligence")
st.caption("Live campaign performance and operations monitoring")

page = st.sidebar.radio(
    "Navigate",
    ["Advertiser Dashboard", "Operations Dashboard", "Create Campaign"],
)


def api_get(path):
    try:
        response = requests.get(f"{API_URL}{path}", timeout=3)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"Backend connection failed: {error}")
        return None


if page == "Create Campaign":
    st.header("Create a campaign")

    with st.form("campaign_form"):
        name = st.text_input("Campaign name")
        budget = st.number_input(
            "Daily budget (₹)", min_value=1.0, value=10000.0
        )
        bid_cap = st.number_input(
            "Maximum bid (₹)", min_value=0.1, value=10.0
        )
        city = st.selectbox(
            "Target city",
            ["Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad"],
        )
        segment = st.selectbox(
            "Target audience",
            ["all", "cricket_fans", "sports", "technology", "travel"],
        )

        submitted = st.form_submit_button("Create campaign")

    if submitted:
        if not name.strip():
            st.warning("Enter a campaign name.")
        else:
            payload = {
                "name": name,
                "daily_budget": budget,
                "bid_cap": bid_cap,
                "target_city": city,
                "target_segment": segment,
            }

            try:
                response = requests.post(
                    f"{API_URL}/api/campaigns",
                    json=payload,
                    timeout=5,
                )
                response.raise_for_status()
                st.success("Campaign created successfully!")
                st.json(response.json())
            except requests.RequestException as error:
                st.error(f"Could not create campaign: {error}")


elif page == "Advertiser Dashboard":
    st.header("Advertiser performance")

    data = api_get("/api/metrics")

    if data is not None:
        df = pd.DataFrame(data)

        if df.empty:
            st.info("No campaigns found yet. Create a campaign to get started.")
        else:
            total_spend = df["spend"].sum()
            total_impressions = df["impressions"].sum()
            total_clicks = df["clicks"].sum()
            total_installs = df["installs"].sum()

            ctr = (
                total_clicks / total_impressions * 100
                if total_impressions else 0
            )

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total spend", f"₹{total_spend:,.2f}")
            col2.metric("Impressions", f"{total_impressions:,}")
            col3.metric("Clicks", f"{total_clicks:,}")
            col4.metric("Overall CTR", f"{ctr:.2f}%")

            st.subheader("Campaign performance")
            st.dataframe(df, use_container_width=True)

            chart = px.bar(
                df,
                x="name",
                y="spend",
                color="status",
                title="Spend by campaign",
                labels={"name": "Campaign", "spend": "Spend (₹)"},
            )
            st.plotly_chart(chart, use_container_width=True)

            budget_chart = px.bar(
                df,
                x="name",
                y=["spend", "daily_budget"],
                title="Spend versus daily budget",
                barmode="group",
            )
            st.plotly_chart(budget_chart, use_container_width=True)


elif page == "Operations Dashboard":
    st.header("Live operations monitoring")

    ops = api_get("/api/ops")
    cities = api_get("/api/cities")

    if ops is not None:
        def number(key):
            try:
                return float(ops.get(key, 0))
            except (ValueError, TypeError):
                return 0.0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Bids / second", f"{number('bids_per_second'):,.0f}")
        col2.metric("Win rate", f"{number('win_rate'):.2f}%")
        col3.metric("Consumer lag", f"{number('consumer_lag'):,.0f}")
        col4.metric("Latency", f"{number('latency_ms'):.1f} ms")

    if cities is not None:
        st.subheader("Spend by city")

        if cities:
            city_df = pd.DataFrame(
                [{"city": city, "spend": float(spend)}
                 for city, spend in cities.items()]
            )

            city_chart = px.bar(
                city_df,
                x="city",
                y="spend",
                title="Live spend by city",
                labels={"spend": "Spend (₹)", "city": "City"},
            )
            st.plotly_chart(city_chart, use_container_width=True)

            # Approximate city coordinates for visualization.
            coordinates = {
                "Mumbai": (19.0760, 72.8777),
                "Delhi": (28.6139, 77.2090),
                "Bengaluru": (12.9716, 77.5946),
                "Chennai": (13.0827, 80.2707),
                "Hyderabad": (17.3850, 78.4867),
                "Kolkata": (22.5726, 88.3639),
                "Pune": (18.5204, 73.8567),
            }

            city_df["lat"] = city_df["city"].map(
                lambda city: coordinates.get(city, (None, None))[0]
            )
            city_df["lon"] = city_df["city"].map(
                lambda city: coordinates.get(city, (None, None))[1]
            )
            map_df = city_df.dropna(subset=["lat", "lon"])

            if not map_df.empty:
                map_chart = px.scatter_map(
                    map_df,
                    lat="lat",
                    lon="lon",
                    size="spend",
                    color="spend",
                    hover_name="city",
                    hover_data={"spend": ":.2f"},
                    zoom=3,
                    center={"lat": 21.0, "lon": 79.0},
                    title="Campaign spend across India",
                )
                st.plotly_chart(map_chart, use_container_width=True)
        else:
            st.info("Waiting for city metrics from the streaming pipeline.")
