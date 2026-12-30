"""Regression tests for precipitation discomfort scoring in recommendation_engine."""

import pytest
from app.Models.responses import WeatherMetric
from app.services.recommendation_engine import normalise_weather_discomfort


@pytest.mark.parametrize(
    "precip,expected",
    [
        (0, 0.0),
        (49, 0.5),
        (50, 50.0),
        (51, 51.0),
        (75, 75.0),
        (100, 100.0),
    ],
)
def test_precipitation_probability_breakpoints(precip, expected):
    metrics = WeatherMetric(precipitation_probability=float(precip))
    discomfort = normalise_weather_discomfort(metrics)
    assert discomfort.precipitation_score == expected
    assert 0.0 <= discomfort.precipitation_score <= 100.0


def test_precipitation_probability_missing():
    metrics = WeatherMetric(precipitation_probability=None)
    discomfort = normalise_weather_discomfort(metrics)
    assert discomfort.precipitation_score is None


def test_precipitation_probability_negative():
    metrics = WeatherMetric(precipitation_probability=-10.0)
    discomfort = normalise_weather_discomfort(metrics)
    assert discomfort.precipitation_score == 0.0


def test_precipitation_probability_over_100_does_not_crash():
    metrics = WeatherMetric(precipitation_probability=120.0)
    discomfort = normalise_weather_discomfort(metrics)
    assert discomfort.precipitation_score is not None
    assert discomfort.precipitation_score >= 100.0
