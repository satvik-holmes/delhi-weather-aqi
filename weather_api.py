"""
weather_api.py - fetches live data from the free Open-Meteo APIs.

Open-Meteo needs no API key or sign-up, which keeps the project easy to run.
  * Weather:      https://open-meteo.com/en/docs
  * Air quality:  https://open-meteo.com/en/docs/air-quality-api
  * City search:  https://open-meteo.com/en/docs/geocoding-api

Every function returns plain Python data or pandas DataFrames and knows
nothing about Streamlit, so it is easy to test and reuse.
"""

import pandas as pd
import requests

from aqi import category, indian_aqi, is_bad_air

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

TIMEZONE = "Asia/Kolkata"
PAST_DAYS = 7          # how many days of history to show in the trend
WEATHER_FORECAST_DAYS = 7
AIR_FORECAST_DAYS = 5  # the air quality forecast covers fewer days than weather
REQUEST_TIMEOUT = 10   # seconds; never let a slow server freeze the app


class DataError(Exception):
    """Raised with a friendly message when data can't be loaded."""


def _get_json(url, params):
    """Call an API and return its JSON, turning any failure into DataError."""
    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        raise DataError("The data service took too long to answer. Please try again.")
    except requests.exceptions.ConnectionError:
        raise DataError("Couldn't reach the data service. Check your internet connection.")
    except (requests.exceptions.RequestException, ValueError) as err:
        raise DataError(f"The data service returned an error: {err}")

    # Open-Meteo reports bad requests as {"error": true, "reason": "..."}.
    if isinstance(data, dict) and data.get("error"):
        raise DataError(f"The data service said: {data.get('reason', 'unknown error')}")
    return data


def search_cities(name):
    """Search Indian cities by name. Returns a list of dicts."""
    if not name or len(name.strip()) < 2:
        return []
    data = _get_json(GEOCODING_URL, {
        "name": name.strip(),
        "count": 10,
        "language": "en",
        "format": "json",
        "countryCode": "IN",
    })
    cities = []
    for place in data.get("results", []):
        cities.append({
            "name": place["name"],
            "state": place.get("admin1", ""),
            "lat": place["latitude"],
            "lon": place["longitude"],
        })
    return cities


def get_weather(lat, lon):
    """Current weather, plus daily data for the past week and next week."""
    data = _get_json(WEATHER_URL, {
        "latitude": lat,
        "longitude": lon,
        "timezone": TIMEZONE,
        "past_days": PAST_DAYS,
        "forecast_days": WEATHER_FORECAST_DAYS,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,"
                   "weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "precipitation_probability_max,uv_index_max",
        "hourly": "relative_humidity_2m",
    })

    current = data["current"]

    daily = pd.DataFrame(data["daily"])
    daily["date"] = pd.to_datetime(daily.pop("time")).dt.date

    # Humidity only comes hourly, so average it into one value per day.
    hourly = pd.DataFrame(data["hourly"])
    hourly["date"] = pd.to_datetime(hourly["time"]).dt.date
    humidity = hourly.groupby("date")["relative_humidity_2m"].mean().round()
    daily = daily.merge(humidity.rename("humidity_mean"), on="date", how="left")

    return current, daily


def get_air_quality(lat, lon):
    """Current pollutant levels and an hourly table for the past week and forecast."""
    pollutants = "pm2_5,pm10,nitrogen_dioxide,ozone,carbon_monoxide,sulphur_dioxide"
    data = _get_json(AIR_QUALITY_URL, {
        "latitude": lat,
        "longitude": lon,
        "timezone": TIMEZONE,
        "past_days": PAST_DAYS,
        "forecast_days": AIR_FORECAST_DAYS,
        "current": pollutants,
        "hourly": "pm2_5,pm10",
    })
    current = data["current"]
    hourly = pd.DataFrame(data["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"])
    return current, hourly


def current_aqi(hourly_air, now):
    """AQI for right now, from the 24-hour average up to `now`.

    CPCB works out AQI from 24-hour averages, not single hourly readings,
    so we do the same here.
    """
    now = pd.Timestamp(now)
    last_day = hourly_air[(hourly_air["time"] <= now) &
                          (hourly_air["time"] > now - pd.Timedelta(hours=24))]
    if last_day.empty:
        return None, None, None
    pm25 = last_day["pm2_5"].mean()
    pm10 = last_day["pm10"].mean()
    return indian_aqi(pm25, pm10), pm25, pm10


def daily_aqi(hourly_air, today):
    """One row per day: average PM2.5 and PM10, the AQI and its category."""
    df = hourly_air.copy()
    df["date"] = df["time"].dt.date
    daily = df.groupby("date")[["pm2_5", "pm10"]].mean().reset_index()

    daily["aqi"] = [indian_aqi(p25, p10) for p25, p10 in zip(daily["pm2_5"], daily["pm10"])]
    daily = daily.dropna(subset=["aqi"])
    daily["aqi"] = daily["aqi"].astype(int)
    daily["category"] = daily["aqi"].apply(lambda a: category(a)["name"])
    daily["color"] = daily["aqi"].apply(lambda a: category(a)["color"])
    daily["bad_air_day"] = daily["aqi"].apply(is_bad_air)
    daily["is_forecast"] = daily["date"] > today
    return daily
