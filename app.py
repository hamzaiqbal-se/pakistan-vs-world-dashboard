# Pakistan vs World - Development Indicators Dashboard
# Data: World Bank API (free, no API key needed)

import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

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

# ── ML: COUNTRY CLUSTERING (K-MEANS) ────────────────────
st.subheader("🔮 Group Countries by Development Pattern")
st.markdown("Using K-Means Clustering (unsupervised ML) to group countries with similar development profiles")

@st.cache_data
def get_clustering_data(country_dict):
    # pull a fixed set of indicators for every country, for the most recent year available
    cluster_indicators = {
        "GDP per Capita": "NY.GDP.PCAP.CD",
        "Life Expectancy": "SP.DYN.LE00.IN",
        "Internet Users %": "IT.NET.USER.ZS",
        "Unemployment %": "SL.UEM.TOTL.ZS"
    }

    rows = []
    for country_name, code in country_dict.items():
        row = {"country": country_name}
        valid = True
        for label, ind_code in cluster_indicators.items():
            df = get_world_bank_data(code, ind_code)
            if df.empty:
                valid = False
                break
            row[label] = df.sort_values("year").iloc[-1]["value"]
        if valid:
            rows.append(row)
    return pd.DataFrame(rows)

# limit to selected countries + Pakistan (always include Pakistan as reference point)
cluster_countries = list(set(selected_countries + ["Pakistan"]))

if len(cluster_countries) < 3:
    st.info("Select at least 3 countries from the sidebar to see clustering (need enough points to form groups).")
else:
    cluster_dict = {name: countries[name] for name in cluster_countries}
    cluster_df = get_clustering_data(cluster_dict)

    if cluster_df.shape[0] < 3:
        st.warning("Not enough complete data for the selected countries to run clustering.")
    else:
        feature_cols = ["GDP per Capita", "Life Expectancy", "Internet Users %", "Unemployment %"]

        # scale features so GDP (in thousands) doesn't dominate life expectancy (in tens)
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(cluster_df[feature_cols])

        # choose number of clusters - can't have more clusters than data points
        n_clusters = min(3, cluster_df.shape[0])

        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        cluster_df["Cluster"] = kmeans.fit_predict(scaled_features).astype(str)

        fig3 = px.scatter(
            cluster_df,
            x="GDP per Capita",
            y="Life Expectancy",
            color="Cluster",
            size="Internet Users %",
            hover_name="country",
            title="Country Clusters by Development Profile",
            text="country"
        )
        fig3.update_traces(textposition="top center")
        st.plotly_chart(fig3, use_container_width=True)

        pak_cluster = cluster_df[cluster_df["country"] == "Pakistan"]["Cluster"].values
        if len(pak_cluster) > 0:
            same_group = cluster_df[cluster_df["Cluster"] == pak_cluster[0]]["country"].tolist()
            same_group = [c for c in same_group if c != "Pakistan"]
            if same_group:
                st.success(f"🇵🇰 Pakistan is grouped with: **{', '.join(same_group)}** — based on similar GDP, life expectancy, internet access, and unemployment patterns")
            else:
                st.info("🇵🇰 Pakistan forms its own distinct cluster among the selected countries")

        st.info("⚠️ Note: K-Means groups countries based on patterns in the data alone — it doesn't know what the groups 'mean'. With only 4 features and a small country sample, clusters are illustrative rather than definitive.")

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
st.markdown("**Built with:** Python, Streamlit, Pandas, Numpy, Plotly, Requests, Scikit-learn")