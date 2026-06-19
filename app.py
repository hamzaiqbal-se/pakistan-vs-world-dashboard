# Pakistan vs World - Development Indicators Dashboard
# Data: World Bank API (free, no API key needed)

import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import numpy as np

st.set_page_config(
    page_title="Pakistan vs World",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Pakistan vs World — Development Indicators")
st.markdown("Comparing Pakistan with any country worldwide using live World Bank data")

# indicators we want to compare
indicators = {
    "GDP per Capita (USD)": "NY.GDP.PCAP.CD",
    "Population": "SP.POP.TOTL",
    "Life Expectancy (Years)": "SP.DYN.LE00.IN",
    "Internet Users (% of Population)": "IT.NET.USER.ZS",
    "Literacy Rate (% Adult)": "SE.ADT.LITR.ZS",
    "Unemployment Rate (%)": "SL.UEM.TOTL.ZS"
}

# ── FETCH ALL COUNTRIES FROM WORLD BANK ────────────────
@st.cache_data
def get_all_countries():
    url = "https://api.worldbank.org/v2/country"
    params = {"format": "json", "per_page": 300}
    response = requests.get(url, params=params)
    data = response.json()

    country_list = {}
    for c in data[1]:
        # skip aggregates like "World", "Arab World" - keep only real countries
        if c["region"]["value"] != "Aggregates":
            country_list[c["name"]] = c["id"]

    return country_list

countries = get_all_countries()

# ── FETCH DATA FROM WORLD BANK API ─────────────────────
@st.cache_data
def get_world_bank_data(country_code, indicator_code):
    url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator_code}"
    params = {"format": "json", "per_page": 100}

    response = requests.get(url, params=params)
    data = response.json()

    if len(data) < 2 or data[1] is None:
        return pd.DataFrame()

    records = data[1]

    df = pd.DataFrame([
        {"year": r["date"], "value": r["value"], "country": r["country"]["value"]}
        for r in records if r["value"] is not None
    ])

    return df

# ── SIDEBAR FILTERS ────────────────────────────────────
st.sidebar.title("Filters")

selected_indicator = st.sidebar.selectbox("Select Indicator", list(indicators.keys()))

default_countries = ["Pakistan", "India", "Bangladesh", "China"]
available_defaults = [c for c in default_countries if c in countries]

selected_countries = st.sidebar.multiselect(
    "Select Countries (any country worldwide)",
    options=sorted(countries.keys()),
    default=available_defaults
)

if not selected_countries:
    st.warning("Please select at least one country")
    st.stop()

indicator_code = indicators[selected_indicator]

# ── FETCH DATA FOR ALL SELECTED COUNTRIES ──────────────
all_data = []

for country_name in selected_countries:
    country_code = countries[country_name]
    df = get_world_bank_data(country_code, indicator_code)
    if not df.empty:
        all_data.append(df)

if all_data:
    combined_df = pd.concat(all_data, ignore_index=True)
    combined_df["year"] = combined_df["year"].astype(int)
    combined_df = combined_df.sort_values("year")
else:
    st.error("No data available for selected countries")
    st.stop()

st.markdown("---")

# ── METRICS — LATEST VALUES ────────────────────────────
st.subheader(f"Latest {selected_indicator}")

latest_values = combined_df.sort_values("year").groupby("country").last().reset_index()

cols = st.columns(len(selected_countries))

for i, row in latest_values.iterrows():
    with cols[i % len(cols)]:
        st.metric(row["country"], f"{row['value']:,.1f}")

st.markdown("---")

# raw data
with st.expander("Show Raw Data"):
    st.dataframe(combined_df)
    st.write("Shape:", combined_df.shape)

st.markdown("---")

# ── TREND CHART ─────────────────────────────────────────
st.subheader(f"{selected_indicator} Over Time")

fig1 = px.line(
    combined_df,
    x="year",
    y="value",
    color="country",
    markers=True,
    title=f"{selected_indicator} — Trend Comparison"
)
fig1.update_layout(yaxis_title=selected_indicator)
st.plotly_chart(fig1, use_container_width=True)

st.markdown("---")

# ── LATEST COMPARISON BAR CHART ────────────────────────
st.subheader(f"Latest {selected_indicator} — Country Comparison")

fig2 = px.bar(
    latest_values.sort_values("value", ascending=True),
    x="value",
    y="country",
    orientation="h",
    title=f"{selected_indicator} — Latest Comparison",
    color="value",
    color_continuous_scale="Viridis",
    text="value"
)
fig2.update_traces(texttemplate='%{text:.1f}', textposition='outside')
st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ── KEY INSIGHTS ─────────────────────────────────────────
st.subheader("Key Insights")

col1, col2 = st.columns(2)

pak_data = latest_values[latest_values["country"] == "Pakistan"]

with col1:
    if not pak_data.empty:
        pak_value = pak_data["value"].values[0]
        st.info(f"📌 Pakistan's {selected_indicator}: **{pak_value:,.1f}**")

    highest = latest_values.loc[latest_values["value"].idxmax()]
    st.success(f"🏆 Highest: **{highest['country']}** at **{highest['value']:,.1f}**")

with col2:
    lowest = latest_values.loc[latest_values["value"].idxmin()]
    st.warning(f"📉 Lowest: **{lowest['country']}** at **{lowest['value']:,.1f}**")

    avg_value = np.mean(latest_values["value"])
    st.error(f"📊 Average across selected countries: **{avg_value:,.1f}**")

st.markdown("---")
st.markdown("**Data Source:** World Bank Open Data API (Free, Live, 190+ Countries)")
st.markdown("**Built with:** Python, Streamlit, Pandas, Numpy, Plotly, Requests")