"""Unit tests for aqi.py. Run them with:  python -m pytest"""

import math

from aqi import (PM10_BREAKPOINTS, PM25_BREAKPOINTS, category, indian_aqi,
                 is_bad_air, sub_index)


def test_band_edges_match_cpcb_table():
    # The top of each PM2.5 band should land exactly on the band's AQI limit.
    assert sub_index(30, PM25_BREAKPOINTS) == 50
    assert sub_index(60, PM25_BREAKPOINTS) == 100
    assert sub_index(90, PM25_BREAKPOINTS) == 200
    assert sub_index(120, PM25_BREAKPOINTS) == 300
    assert sub_index(250, PM25_BREAKPOINTS) == 400


def test_interpolation_inside_a_band():
    # 45 ug/m3 is halfway between 30 and 60, so halfway between 50 and 100.
    assert sub_index(45, PM25_BREAKPOINTS) == 75
    # PM10 of 175 is halfway between 100 and 250, so halfway between 100 and 200.
    assert sub_index(175, PM10_BREAKPOINTS) == 150


def test_values_above_scale_are_capped():
    assert sub_index(900, PM25_BREAKPOINTS) == 500


def test_missing_values_are_not_treated_as_clean_air():
    assert sub_index(None, PM25_BREAKPOINTS) is None
    assert sub_index(math.nan, PM25_BREAKPOINTS) is None
    assert indian_aqi(None, None) is None


def test_overall_aqi_is_the_worst_pollutant():
    # PM2.5 of 100 -> 233 (Poor); PM10 of 80 -> 80 (Satisfactory).
    assert indian_aqi(100, 80) == 233
    # Works when only one pollutant is available.
    assert indian_aqi(None, 80) == 80


def test_categories():
    assert category(40)["name"] == "Good"
    assert category(100)["name"] == "Satisfactory"
    assert category(150)["name"] == "Moderately Polluted"
    assert category(250)["name"] == "Poor"
    assert category(350)["name"] == "Very Poor"
    assert category(450)["name"] == "Severe"
    assert category(None)["name"] == "No data"


def test_bad_air_day_threshold():
    assert not is_bad_air(200)
    assert is_bad_air(201)
    assert not is_bad_air(None)
