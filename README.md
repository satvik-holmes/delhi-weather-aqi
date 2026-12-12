# 🌫️ Air & Weather India

A live dashboard that shows the **weather and air quality** for Delhi (or any Indian city), a **12-day air quality trend**, a **7-day weather forecast**, and **warnings for bad air days** with simple health tips.

Built with **Python, Streamlit, pandas and Plotly**, using the free **Open-Meteo** APIs (no API key needed).

> **Live demo:** _add your Streamlit link here after deploying_

---

## ✨ Features

- **Current conditions:** temperature, feels-like, humidity, wind and sky (fog, haze, rain and so on).
- **Indian AQI:** worked out on the official **CPCB scale** (Good → Severe) with the matching colour.
- **Health advice** that changes with the air quality level.
- **Bad air day alerts:** warns which of the next few days are expected to be *Poor* or worse, and which day looks worst.
- **Charts:**
  - Daily AQI for the last 7 days plus the forecast, on coloured category bands.
  - Hourly PM2.5 and PM10 against India's safe limits.
  - Temperature range, humidity and chance of rain.
- **Any Indian city:** quick picks for 14 big cities, plus search for any other town.
- **CSV download** of the daily data.
- **Reliable:** results are cached for 15 minutes, every request has a timeout, errors show a friendly message, and a **demo mode** with sample data keeps the app working offline.
- **Unit tests** for the AQI maths with `pytest`.

## 📸 Screenshots

![Dashboard](screenshots/dashboard.png)
![AQI trend](screenshots/aqi-trend.png)
![Weather trend](screenshots/weather.png)

_(Run the app, take screenshots, and save them in the `screenshots` folder with these names. See `screenshots/README.md`.)_

## 🧮 How the Indian AQI is calculated

India's AQI comes from the Central Pollution Control Board (CPCB). For each pollutant, the **24-hour average** concentration is converted to a **sub-index** (0 to 500) using a table of breakpoints, and the overall AQI is the **highest sub-index**.

| AQI | Category | PM2.5 (µg/m³) | PM10 (µg/m³) |
|---|---|---|---|
| 0–50 | 🟢 Good | 0–30 | 0–50 |
| 51–100 | 🟢 Satisfactory | 31–60 | 51–100 |
| 101–200 | 🟡 Moderately Polluted | 61–90 | 101–250 |
| 201–300 | 🟠 Poor | 91–120 | 251–350 |
| 301–400 | 🔴 Very Poor | 121–250 | 351–430 |
| 401–500 | 🟤 Severe | 250+ | 430+ |

Inside a band, the value is found by straight-line interpolation:

```
AQI = I_low + (C - C_low) × (I_high - I_low) / (C_high - C_low)
```

This app uses PM2.5 and PM10, which cause most of North India's bad air days. Official AQI can also include gases like NO₂ and O₃, so the number here is a close **estimate**, not the official station reading.

## 🛠️ Tech stack

| Part | Tool |
|---|---|
| Web app | [Streamlit](https://streamlit.io) |
| Data handling | [pandas](https://pandas.pydata.org) |
| Charts | [Plotly](https://plotly.com/python/) |
| API calls | [requests](https://requests.readthedocs.io) |
| Data | [Open-Meteo](https://open-meteo.com) weather, air quality and geocoding APIs |
| Tests | [pytest](https://pytest.org) |

## 📁 Project structure

```
delhi-weather-aqi/
├── app.py              # The Streamlit page: layout, charts, alerts
├── weather_api.py      # Calls the Open-Meteo APIs and shapes the data with pandas
├── aqi.py              # Indian AQI formula, categories, colours and health advice
├── demo_data.py        # Realistic sample data for offline demo mode
├── tests/
│   └── test_aqi.py     # Unit tests for the AQI maths
├── screenshots/        # Your screenshots for this README
├── .streamlit/
│   └── config.toml     # App theme
├── requirements.txt    # Packages the app needs
├── requirements-dev.txt# Extra packages for running tests
└── pytest.ini          # Test settings
```

How the data flows:

```
Open-Meteo APIs ──► weather_api.py ──► pandas DataFrames ──► app.py ──► charts and alerts
                         │                                     ▲
                         └──► aqi.py (24-hour average → AQI) ───┘
```

## 🚀 Run it on your computer

You need **Python 3.10 or newer**. Check with `python --version`.

1. **Download the project** (or clone it with Git) and open a terminal in the project folder.

2. **Create a virtual environment** (keeps this project's packages separate):

   Windows:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```
   Mac or Linux:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install the packages:**
   ```
   pip install -r requirements.txt
   ```

4. **Start the app:**
   ```
   streamlit run app.py
   ```
   Your browser opens at `http://localhost:8501`. Press `Ctrl + C` in the terminal to stop it.

5. **Run the tests** (optional):
   ```
   pip install -r requirements-dev.txt
   pytest
   ```

## 🐙 Put it on GitHub

**The easy way (no Git commands):**

1. Sign in at [github.com](https://github.com) and click **New repository**.
2. Name it `delhi-weather-aqi`, choose **Public**, and click **Create repository**.
3. Click **uploading an existing file**, then drag in **everything inside the project folder** (including the `tests`, `screenshots` and `.streamlit` folders). Don't upload the `.venv` folder.
   - Tip: hidden folders like `.streamlit` may not show in your file picker. Drag the folder from File Explorer, or create it on GitHub with **Add file → Create new file** and type `.streamlit/config.toml` as the name.
4. Write a message like "First version" and click **Commit changes**.

**With Git commands:**

```
git init
git add .
git commit -m "First version of Air & Weather India"
git branch -M main
git remote add origin https://github.com/satvik-holmes/delhi-weather-aqi.git
git push -u origin main
```

## ☁️ Deploy free on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with your GitHub account.
2. Click **Create app** and pick **Deploy a public app from GitHub**.
3. Choose your `delhi-weather-aqi` repository, branch `main`, and main file `app.py`.
4. Optional: pick a short address under **App URL**, such as `delhi-weather-aqi`.
5. Click **Deploy**. The first start takes a minute or two while it installs `requirements.txt`.
6. Copy your app's link and paste it at the top of this README and on your resume.

Every time you push a change to GitHub, the live app updates by itself.

> Free apps go to sleep after a while with no visitors. Anyone who opens the link can wake it up with one click, so open it yourself before an interview.

## ⚠️ Limitations

- AQI is estimated from **model data** (Copernicus CAMS via Open-Meteo), not from CPCB monitoring stations, so it can differ from official readings.
- Only PM2.5 and PM10 go into the AQI number.
- The air quality forecast covers about 5 days; the weather forecast covers 7.

## 💡 Ideas for later

- Compare two cities side by side.
- Pull official station readings from the government's open data portal.
- Send an email or Telegram alert the evening before a bad air day.
- Add a map of AQI across Delhi NCR.

## 🙏 Credits

- Weather, air quality and city search data: [Open-Meteo](https://open-meteo.com) (free for non-commercial use, data under CC BY 4.0).
- AQI breakpoints: Central Pollution Control Board (CPCB), India.

This app gives general information and is not medical advice.
