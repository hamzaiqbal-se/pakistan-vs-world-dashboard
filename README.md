# 🌍 Pakistan vs World — Development Indicators

An interactive dashboard comparing Pakistan with any country worldwide using live World Bank data, with a K-Means Clustering model that groups countries by development pattern.

## 📊 Features

- Compare 190+ countries on key development indicators
- GDP per Capita, Population, Life Expectancy, Internet Users, Literacy Rate, Unemployment
- Historical trend charts (1960-present)
- Latest value comparison across selected countries
- Dynamic country search (not a fixed list)
- **Machine Learning country clustering** (K-Means) — groups countries by similar development profiles

## 🛠️ Tech Stack

- Python, Streamlit, Pandas, Numpy, Plotly, Requests, Scikit-learn

## 📁 Data Source

- World Bank Open Data API (free, live, no API key required)
- Covers 190+ countries with historical data back to 1960

## 🤖 Machine Learning

- Model: K-Means Clustering (unsupervised learning)
- Groups countries based on GDP per capita, life expectancy, internet usage, and unemployment
- Features scaled with StandardScaler before clustering
- Shows which countries share a similar development profile with Pakistan

## 🚀 How to Run

​```bash
pip install -r requirements.txt
streamlit run app.py
​```

## 💡 Key Insights

- Pakistan's GDP per capita is lower than India, Bangladesh, and significantly lower than China
- China's GDP per capita grew explosively after 2000
- Clustering reveals which countries share a similar overall development stage with Pakistan, beyond just GDP alone

## 👤 Author

Hamza Iqbal — Data Science Portfolio Project