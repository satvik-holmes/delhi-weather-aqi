"""
app.py - Air & Weather India: a live weather and air quality dashboard.

Run it with:   streamlit run app.py

The file is laid out top to bottom in the same order the page is drawn:
  1. Page setup and city list
  2. Sidebar (pick a city, demo mode, refresh)
  3. Load the data (live, with a fallback to sample data)
  4. Headline: AQI card, current weather and health advice
  5. Warnings for bad air days ahead
  6. Tabs with the charts and the raw data
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import demo_data
import weather_api
from aqi import CATEGORIES, category

# ---------------------------------------------------------------------------
# 1. Page setup
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Air & Weather India", page_icon="🌫️", layout="wide")

# A few big cities with fixed coordinates, so the app works even if the
# city search service is down. Delhi comes first because it's the default.
POPULAR_CITIES = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Kolkata": (22.5726, 88.3639),
    "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
    "Lucknow": (26.8467, 80.9462),
    "Jaipur": (26.9124, 75.7873),
    "Chandigarh": (30.7333, 76.7794),
    "Patna": (25.5941, 85.1376),
    "Noida": (28.5355, 77.3910),
    "Gurugram": (28.4595, 77.0266),
}

# Open-Meteo describes the sky with WMO weather codes. This turns a code
# into words and an icon.
WEATHER_CODES = {
    0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"), 45: ("Fog", "🌫️"), 48: ("Freezing fog", "🌫️"),
    51: ("Light drizzle", "🌦️"), 53: ("Drizzle", "🌦️"), 55: ("Heavy drizzle", "🌧️"),
    61: ("Light rain", "🌦️"), 63: ("Rain", "🌧️"), 65: ("Heavy rain", "🌧️"),
    71: ("Light snow", "🌨️"), 73: ("Snow", "🌨️"), 75: ("Heavy snow", "❄️"),
    80: ("Rain showers", "🌦️"), 81: ("Rain showers", "🌧️"), 82: ("Violent showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm with hail", "⛈️"),
    99: ("Thunderstorm with hail", "⛈️"),
}

# India's 24-hour safe limits (CPCB National Ambient Air Quality Standards).
SAFE_LIMITS = {"pm2_5": 60, "pm10": 100}


def describe_weather(code):
    return WEATHER_CODES.get(int(code), ("Unknown", "🌡️"))


# ---------------------------------------------------------------------------
# Cached data loaders. Streamlit keeps each result for 15 minutes (ttl=900),
# so moving around the page doesn't call the API again every time.
# Errors are never cached, so a failed call is retried on the next refresh.
# ---------------------------------------------------------------------------
@st.cache_data(ttl=900, show_spinner="Fetching live weather...")
def load_weather(lat, lon):
    return weather_api.get_weather(lat, lon)


@st.cache_data(ttl=900, show_spinner="Fetching live air quality...")
def load_air_quality(lat, lon):
    return weather_api.get_air_quality(lat, lon)


@st.cache_data(ttl=3600, show_spinner=False)
def find_cities(name):
    return weather_api.search_cities(name)


# ---------------------------------------------------------------------------
# 2. Sidebar
# ---------------------------------------------------------------------------
if "city" not in st.session_state:
    st.session_state.city = {"name": "Delhi", "state": "Delhi",
                             "lat": POPULAR_CITIES["Delhi"][0],
                             "lon": POPULAR_CITIES["Delhi"][1]}


def pick_popular_city():
    name = st.session_state.popular_city
    lat, lon = POPULAR_CITIES[name]
    st.session_state.city = {"name": name, "state": "", "lat": lat, "lon": lon}


with st.sidebar:
    st.header("📍 Choose a city")
    st.selectbox("Popular cities", list(POPULAR_CITIES), key="popular_city",
                 on_change=pick_popular_city)

    search = st.text_input("Or search any Indian city", placeholder="e.g. Dehradun")
    if search:
        try:
            results = find_cities(search)
        except weather_api.DataError as err:
            results = []
            st.error(str(err))
        if results:
            labels = [f"{c['name']}, {c['state']}" if c["state"] else c["name"]
                      for c in results]
            choice = st.selectbox("Matches", range(len(results)),
                                  format_func=lambda i: labels[i])
            if st.button("Show this city", type="primary"):
                st.session_state.city = results[choice]
        elif search.strip() and len(search.strip()) >= 2:
            st.caption("No Indian city found with that name.")

    st.divider()
    demo_mode = st.toggle("Use sample data (demo mode)",
                          help="Shows realistic made-up data, useful when you're offline.")
    if st.button("🔄 Refresh data"):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.caption("AQI colours follow India's CPCB scale.")
    lower = 0
    for upper, name, color, _ in CATEGORIES:
        st.markdown(f"<span style='color:{color}'>■</span> {name} ({lower}–{upper})",
                    unsafe_allow_html=True)
        lower = upper + 1

city = st.session_state.city

# ---------------------------------------------------------------------------
# 3. Load the data
# ---------------------------------------------------------------------------
using_sample = demo_mode
if not demo_mode:
    try:
        weather_now, weather_daily = load_weather(city["lat"], city["lon"])
        air_now, air_hourly = load_air_quality(city["lat"], city["lon"])
    except weather_api.DataError as err:
        st.warning(f"Live data couldn't be loaded, so you're seeing sample data. Reason: {err}")
        using_sample = True

if using_sample:
    weather_now, weather_daily = demo_data.demo_weather()
    air_now, air_hourly = demo_data.demo_air_quality()

now = pd.Timestamp(air_now["time"])
today = now.date()
aqi_now, pm25_24h, pm10_24h = weather_api.current_aqi(air_hourly, now)
aqi_info = category(aqi_now)
aqi_daily = weather_api.daily_aqi(air_hourly, today)

# ---------------------------------------------------------------------------
# 4. Headline
# ---------------------------------------------------------------------------
place = f"{city['name']}, {city['state']}" if city.get("state") and city["state"] != city["name"] else city["name"]
st.title(f"{place}: weather and air quality")
source = "sample data (demo mode)" if using_sample else "live data from Open-Meteo"
st.caption(f"Updated {now.strftime('%d %b %Y, %I:%M %p')} IST · {source}")

aqi_col, weather_col = st.columns([1, 2], gap="large")

with aqi_col:
    # A coloured card for the AQI. Light colours get dark text so it stays readable.
    dark_text = aqi_info["name"] in ("Satisfactory", "Moderately Polluted")
    text_color = "#1a1a1a" if dark_text else "#ffffff"
    aqi_text = aqi_now if aqi_now is not None else "–"
    st.markdown(
        f"""
        <div style="background:{aqi_info['color']};color:{text_color};
                    border-radius:16px;padding:20px 24px;">
            <div style="font-size:15px;opacity:0.9;">Air Quality Index (India)</div>
            <div style="font-size:64px;font-weight:700;line-height:1.1;">{aqi_text}</div>
            <div style="font-size:22px;font-weight:600;">{aqi_info['name']}</div>
            <div style="font-size:13px;opacity:0.9;margin-top:6px;">
                Based on 24-hour average PM2.5 and PM10
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with weather_col:
    sky, icon = describe_weather(weather_now["weather_code"])
    st.subheader(f"{icon} {sky}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Temperature", f"{weather_now['temperature_2m']:.0f} °C")
    c2.metric("Feels like", f"{weather_now['apparent_temperature']:.0f} °C")
    c3.metric("Humidity", f"{weather_now['relative_humidity_2m']:.0f} %")
    c4.metric("Wind", f"{weather_now['wind_speed_10m']:.0f} km/h")
    p1, p2 = st.columns(2)
    if pm25_24h is not None:
        p1.metric("PM2.5 (24-hour avg)", f"{pm25_24h:.0f} µg/m³",
                  delta=f"{pm25_24h / SAFE_LIMITS['pm2_5']:.1f}× safe limit",
                  delta_color="inverse")
        p2.metric("PM10 (24-hour avg)", f"{pm10_24h:.0f} µg/m³",
                  delta=f"{pm10_24h / SAFE_LIMITS['pm10']:.1f}× safe limit",
                  delta_color="inverse")

# Health advice, styled by how bad the air is.
advice = f"**{aqi_info['name']}:** {aqi_info['advice']}"
if aqi_now is None:
    st.info(advice)
elif aqi_now <= 100:
    st.success(advice, icon="✅")
elif aqi_now <= 200:
    st.warning(advice, icon="⚠️")
else:
    st.error(advice, icon="🚨")

# ---------------------------------------------------------------------------
# 5. Bad air days ahead
# ---------------------------------------------------------------------------
st.subheader("Next few days")
upcoming = aqi_daily[aqi_daily["date"] >= today]
bad_days = upcoming[upcoming["bad_air_day"]]

if bad_days.empty:
    st.success("No bad air days (Poor or worse) in the forecast. 🎉")
else:
    day_names = ", ".join("today" if d == today else pd.Timestamp(d).strftime("%a %d %b")
                          for d in bad_days["date"])
    worst = bad_days.loc[bad_days["aqi"].idxmax()]
    st.error(
        f"**{len(bad_days)} bad air day(s) expected:** {day_names}. "
        f"The worst looks like **{'today' if worst['date'] == today else pd.Timestamp(worst['date']).strftime('%A')}** "
        f"with an AQI near **{worst['aqi']}** ({worst['category']})."
    )

# One small card per upcoming day.
day_cards = st.columns(len(upcoming)) if len(upcoming) else []
for col, (_, row) in zip(day_cards, upcoming.iterrows()):
    label = "Today" if row["date"] == today else pd.Timestamp(row["date"]).strftime("%a %d")
    col.markdown(
        f"""
        <div style="border:2px solid {row['color']};border-radius:12px;
                    padding:10px;text-align:center;">
            <div style="font-weight:600;">{label}</div>
            <div style="font-size:28px;font-weight:700;color:{row['color']};">{row['aqi']}</div>
            <div style="font-size:12px;">{row['category']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with st.expander("💡 How to protect yourself on bad air days"):
    st.markdown(
        """
        - **Check the AQI before going out.** Early morning and late night are often the worst hours in winter.
        - **Wear a well-fitted N95 or N99 mask** outdoors. Cloth and surgical masks don't filter PM2.5 well.
        - **Move exercise indoors** when the AQI is above 200.
        - **Keep windows shut** during peak pollution and use an air purifier if you have one.
        - **Drink plenty of water** and see a doctor if you have chest pain, wheezing or breathlessness.
        """
    )

# ---------------------------------------------------------------------------
# 6. Charts and data
# ---------------------------------------------------------------------------
tab_aqi, tab_pm, tab_weather, tab_data = st.tabs(
    ["📊 AQI trend", "🌫️ PM2.5 & PM10 hourly", "🌡️ Weather trend", "📄 Data"])

with tab_aqi:
    fig = go.Figure()
    # Faint colour bands in the background show each AQI category.
    lower = 0
    for upper, name, color, _ in CATEGORIES:
        fig.add_hrect(y0=lower, y1=upper, fillcolor=color, opacity=0.08, line_width=0)
        lower = upper
    for is_forecast, label, opacity in [(False, "Measured", 1.0), (True, "Forecast", 0.55)]:
        part = aqi_daily[aqi_daily["is_forecast"] == is_forecast]
        fig.add_bar(
            x=pd.to_datetime(part["date"]), y=part["aqi"], name=label,
            marker_color=part["color"], opacity=opacity,
            marker_pattern_shape="/" if is_forecast else "",
            customdata=part["category"],
            hovertemplate="%{x|%a %d %b}<br>AQI %{y}<br>%{customdata}<extra></extra>",
        )
    fig.add_hline(y=200, line_dash="dash", line_color="#FF7C00",
                  annotation_text="Above this line = bad air day",
                  annotation_position="top left")
    fig.update_layout(
        title="Daily AQI: last 7 days and forecast",
        yaxis_title="AQI", yaxis_range=[0, max(320, aqi_daily["aqi"].max() + 30)],
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
        margin=dict(t=70, b=20), height=420,
    )
    st.plotly_chart(fig, width="stretch")

with tab_pm:
    fig = go.Figure()
    fig.add_scatter(x=air_hourly["time"], y=air_hourly["pm2_5"], name="PM2.5",
                    line=dict(color="#8E44AD", width=2))
    fig.add_scatter(x=air_hourly["time"], y=air_hourly["pm10"], name="PM10",
                    line=dict(color="#E67E22", width=2))
    fig.add_hline(y=SAFE_LIMITS["pm2_5"], line_dash="dot", line_color="#8E44AD",
                  annotation_text="PM2.5 safe limit (60)", annotation_position="top left")
    fig.add_hline(y=SAFE_LIMITS["pm10"], line_dash="dot", line_color="#E67E22",
                  annotation_text="PM10 safe limit (100)", annotation_position="top left")
    # Shade the forecast part of the chart. (Shapes are used instead of
    # add_vline because they handle date axes reliably.)
    fig.add_shape(type="rect", xref="x", yref="paper", x0=now, x1=air_hourly["time"].max(),
                  y0=0, y1=1, fillcolor="gray", opacity=0.1, line_width=0)
    fig.add_annotation(x=now, y=1, xref="x", yref="paper", text="Now → forecast",
                       showarrow=False, xanchor="left", yanchor="bottom")
    fig.update_layout(
        title="Hourly particulate matter (µg/m³)", yaxis_title="µg/m³", height=420,
        hovermode="x unified", margin=dict(t=70, b=20),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
    )
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Other pollutants right now**")
    others = pd.DataFrame([
        {"Pollutant": "Nitrogen dioxide (NO₂)", "Now (µg/m³)": air_now.get("nitrogen_dioxide"), "Indian limit": "80 (24 h)"},
        {"Pollutant": "Ozone (O₃)", "Now (µg/m³)": air_now.get("ozone"), "Indian limit": "100 (8 h)"},
        {"Pollutant": "Carbon monoxide (CO)", "Now (µg/m³)": air_now.get("carbon_monoxide"), "Indian limit": "2000 (8 h)"},
        {"Pollutant": "Sulphur dioxide (SO₂)", "Now (µg/m³)": air_now.get("sulphur_dioxide"), "Indian limit": "80 (24 h)"},
    ])
    st.dataframe(others, hide_index=True, width="stretch")
    st.caption("Hourly readings compared with longer-period limits, so treat this as a rough guide.")

with tab_weather:
    days = pd.to_datetime(weather_daily["date"])
    fig = go.Figure()
    fig.add_scatter(x=days, y=weather_daily["temperature_2m_min"], name="Min °C",
                    line=dict(color="#3498DB"), mode="lines+markers")
    fig.add_scatter(x=days, y=weather_daily["temperature_2m_max"], name="Max °C",
                    line=dict(color="#E74C3C"), mode="lines+markers",
                    fill="tonexty", fillcolor="rgba(231,76,60,0.08)")
    fig.add_shape(type="line", xref="x", yref="paper", x0=pd.Timestamp(today),
                  x1=pd.Timestamp(today), y0=0, y1=1, line=dict(dash="dot", color="gray"))
    fig.add_annotation(x=pd.Timestamp(today), y=1, xref="x", yref="paper", text="Today",
                       showarrow=False, yanchor="bottom")
    fig.update_layout(title="Temperature range", yaxis_title="°C", height=380,
                      hovermode="x unified", margin=dict(t=70, b=20))
    st.plotly_chart(fig, width="stretch")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=days, y=weather_daily["precipitation_probability_max"],
                name="Chance of rain (%)", marker_color="#5DADE2", opacity=0.6)
    fig.add_scatter(x=days, y=weather_daily["humidity_mean"], name="Humidity (%)",
                    line=dict(color="#16A085", width=3), secondary_y=True)
    fig.update_layout(title="Humidity and chance of rain", height=360,
                      hovermode="x unified", margin=dict(t=70, b=20))
    fig.update_yaxes(title_text="Chance of rain (%)", range=[0, 100], secondary_y=False)
    fig.update_yaxes(title_text="Humidity (%)", range=[0, 100], secondary_y=True)
    st.plotly_chart(fig, width="stretch")

with tab_data:
    table = aqi_daily.merge(weather_daily, on="date", how="left")
    table = table.rename(columns={
        "date": "Date", "aqi": "AQI", "category": "Category",
        "pm2_5": "PM2.5 (µg/m³)", "pm10": "PM10 (µg/m³)",
        "temperature_2m_max": "Max temp (°C)", "temperature_2m_min": "Min temp (°C)",
        "humidity_mean": "Humidity (%)", "precipitation_probability_max": "Rain chance (%)",
        "is_forecast": "Forecast?",
    })
    columns = ["Date", "AQI", "Category", "PM2.5 (µg/m³)", "PM10 (µg/m³)",
               "Max temp (°C)", "Min temp (°C)", "Humidity (%)", "Rain chance (%)", "Forecast?"]
    table = table[columns].round(1)
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button("⬇️ Download as CSV", table.to_csv(index=False).encode("utf-8"),
                       file_name=f"{city['name'].lower()}_air_weather.csv", mime="text/csv")

st.divider()
st.caption(
    "Data: [Open-Meteo](https://open-meteo.com) weather and air quality APIs "
    "(air quality from the Copernicus CAMS model). The AQI is an estimate on "
    "India's CPCB scale from modelled PM2.5 and PM10, so it can differ from "
    "official monitoring stations. Not medical advice."
)
