"""
aqi.py - Indian Air Quality Index (AQI) helpers.

India's AQI is set by the Central Pollution Control Board (CPCB).
For each pollutant there is a table of "breakpoints". A pollutant's
concentration is turned into a sub-index from 0 to 500 by straight-line
interpolation inside its band, and the overall AQI is the highest sub-index.

This app uses only PM2.5 and PM10 (the two pollutants that drive most bad
air days in North India), averaged over 24 hours, so the number is a close
estimate of the official AQI rather than the official figure itself.
"""

# Each row is (low concentration, high concentration, low AQI, high AQI).
# Concentrations are 24-hour averages in micrograms per cubic metre (ug/m3).
PM25_BREAKPOINTS = [
    (0, 30, 0, 50),
    (30, 60, 50, 100),
    (60, 90, 100, 200),
    (90, 120, 200, 300),
    (120, 250, 300, 400),
    (250, 500, 400, 500),
]

PM10_BREAKPOINTS = [
    (0, 50, 0, 50),
    (50, 100, 50, 100),
    (100, 250, 100, 200),
    (250, 350, 200, 300),
    (350, 430, 300, 400),
    (430, 600, 400, 500),
]

# Each category: (highest AQI in the band, name, colour, health advice).
# The colours follow the CPCB colour scheme.
CATEGORIES = [
    (50, "Good", "#00B050",
     "Air quality is good. A great day to be outside."),
    (100, "Satisfactory", "#92D050",
     "Air is fine for most people. Very sensitive people may feel minor "
     "breathing discomfort."),
    (200, "Moderately Polluted", "#FFC000",
     "People with asthma, heart or lung problems, children and older adults "
     "should cut down on long or heavy outdoor exercise."),
    (300, "Poor", "#FF7C00",
     "Most people may feel breathing discomfort if outside for long. Wear a "
     "mask (N95) outdoors and keep windows closed during peak hours."),
    (400, "Very Poor", "#FF0000",
     "Avoid outdoor exercise. Wear an N95 mask if you must go out, and run an "
     "air purifier indoors if you have one."),
    (500, "Severe", "#A50021",
     "Health alert: this affects healthy people too. Stay indoors as much as "
     "possible and avoid all outdoor activity."),
]


def sub_index(concentration, breakpoints):
    """Turn one pollutant's concentration into a sub-index from 0 to 500.

    Returns None when the concentration is missing, so a gap in the data
    never turns into a fake "Good" reading.
    """
    if concentration is None or concentration != concentration:  # NaN check
        return None
    if concentration < 0:
        return None

    for c_low, c_high, i_low, i_high in breakpoints:
        if concentration <= c_high:
            # Straight-line interpolation inside this band.
            fraction = (concentration - c_low) / (c_high - c_low)
            return round(i_low + fraction * (i_high - i_low))

    # Anything above the last band is capped at the top of the scale.
    return 500


def indian_aqi(pm25, pm10):
    """Overall AQI = the higher of the PM2.5 and PM10 sub-indices."""
    indices = [
        sub_index(pm25, PM25_BREAKPOINTS),
        sub_index(pm10, PM10_BREAKPOINTS),
    ]
    indices = [i for i in indices if i is not None]
    if not indices:
        return None
    return max(indices)


def category(aqi):
    """Return a dict with the name, colour and advice for an AQI value."""
    if aqi is None:
        return {"name": "No data", "color": "#9E9E9E",
                "advice": "Air quality data isn't available right now."}
    for upper, name, color, advice in CATEGORIES:
        if aqi <= upper:
            return {"name": name, "color": color, "advice": advice}
    upper, name, color, advice = CATEGORIES[-1]
    return {"name": name, "color": color, "advice": advice}


def is_bad_air(aqi):
    """A 'bad air day' is Poor or worse, which means an AQI above 200."""
    return aqi is not None and aqi > 200
