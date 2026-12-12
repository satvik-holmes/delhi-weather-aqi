"""
demo_data.py - realistic sample data for "demo mode".

If the internet or the data service is down during an interview or a demo,
the app can still show every feature with this made-up (but realistic)
winter data for Delhi. The app always labels it clearly as sample data.
"""

import math
import random
from datetime import datetime, timedelta, timezone

import pandas as pd

from weather_api import AIR_FORECAST_DAYS, PAST_DAYS, WEATHER_FORECAST_DAYS


def _now_ist():
    # India Standard Time is 5 hours 30 minutes ahead of UTC.
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).replace(tzinfo=None)


def demo_air_quality():
    """Hourly PM2.5 and PM10 with a daily cycle: worst at night, better by afternoon."""
    rng = random.Random(42)  # fixed seed so the demo looks the same every time
    now = _now_ist().replace(minute=0, second=0, microsecond=0)
    start = (now - timedelta(days=PAST_DAYS)).replace(hour=0)
    hours = (PAST_DAYS + AIR_FORECAST_DAYS) * 24

    rows = []
    for h in range(hours):
        t = start + timedelta(hours=h)
        day_number = h // 24
        # Slow swing over the days, so some days are much worse than others.
        day_level = 150 + 90 * math.sin(day_number / 2.0) + rng.uniform(-20, 20)
        # Night-time peak around 2 AM, cleaner air around 3 PM.
        daily_cycle = 1 + 0.45 * math.cos((t.hour - 2) / 24 * 2 * math.pi)
        pm25 = max(20, day_level * daily_cycle + rng.uniform(-15, 15))
        rows.append({"time": pd.Timestamp(t), "pm2_5": round(pm25, 1),
                     "pm10": round(pm25 * rng.uniform(1.6, 1.9), 1)})
    hourly = pd.DataFrame(rows)

    latest = hourly[hourly["time"] <= pd.Timestamp(now)].iloc[-1]
    current = {
        "time": now.strftime("%Y-%m-%dT%H:%M"),
        "pm2_5": latest["pm2_5"], "pm10": latest["pm10"],
        "nitrogen_dioxide": 68.0, "ozone": 34.0,
        "carbon_monoxide": 1450.0, "sulphur_dioxide": 14.0,
    }
    return current, hourly


def demo_weather():
    """Cool, dry, hazy Delhi winter days."""
    rng = random.Random(7)
    today = _now_ist().date()
    first_day = today - timedelta(days=PAST_DAYS)

    rows = []
    for i in range(PAST_DAYS + WEATHER_FORECAST_DAYS):
        rows.append({
            "date": first_day + timedelta(days=i),
            "weather_code": rng.choice([0, 1, 2, 45, 45, 3]),
            "temperature_2m_max": round(rng.uniform(20, 25), 1),
            "temperature_2m_min": round(rng.uniform(6, 10), 1),
            "precipitation_probability_max": rng.choice([0, 0, 5, 10, 20]),
            "uv_index_max": round(rng.uniform(3.5, 4.8), 1),
            "humidity_mean": rng.randint(55, 85),
        })
    current = {
        "time": _now_ist().strftime("%Y-%m-%dT%H:%M"),
        "temperature_2m": 17.4, "apparent_temperature": 16.1,
        "relative_humidity_2m": 68, "wind_speed_10m": 5.8, "weather_code": 45,
    }
    return current, pd.DataFrame(rows)
