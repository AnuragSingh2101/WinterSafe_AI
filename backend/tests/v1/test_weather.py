"""
Unit tests for Open-Meteo Weather Forecast API integration.

Uses mocked responses to test without actual network calls.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock
from wintersafe_ai.backend.app.services.weather import fetch_weather_forecast


class TestWeather:
    """Test weather service with mocked API responses."""

    @patch("wintersafe_ai.backend.app.services.weather.httpx.AsyncClient")
    def test_fetch_weather_forecast_success(self, mock_client):
        """Test successful weather forecast fetch."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": [
                        "2024-01-15T00:00:00+05:30",
                        "2024-01-15T01:00:00+05:30",
                    ],
                    "temperature_2m": [25.0, 24.5],
                    "relative_humidity_2m": [60, 65],
                    "wind_speed_10m": [3.5, 4.2],
                    "precipitation_probability": [0, 10],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_weather_forecast(latitude=28.7041, longitude=77.1025)

        assert len(result) == 2
        assert result[0].metrics.temperature == 25.0
        assert result[0].metrics.humidity == 60
        assert result[0].metrics.wind_speed == 3.5
        assert result[0].metrics.precipitation_probability == 0

    @patch("wintersafe_ai.backend.app.services.weather.httpx.AsyncClient")
    def test_fetch_weather_forecast_missing_fields(self, mock_client):
        """Test weather forecast with some fields missing."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": ["2024-01-15T00:00:00+05:30"],
                    "temperature_2m": [25.0],
                    "relative_humidity_2m": None,
                    "wind_speed_10m": None,
                    "precipitation_probability": None,
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_weather_forecast(latitude=28.7041, longitude=77.1025)

        assert len(result) == 1
        assert result[0].metrics.temperature == 25.0
        assert result[0].metrics.humidity is None  # Missing, not invented as 0
        assert result[0].metrics.wind_speed is None

    @patch("wintersafe_ai.backend.app.services.weather.httpx.AsyncClient")
    def test_fetch_weather_forecast_time_alignment(self, mock_client):
        """Test that weather timestamps align with air quality."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": [
                        "2024-01-15T00:00:00+05:30",
                        "2024-01-15T01:00:00+05:30",
                        "2024-01-15T02:00:00+05:30",
                    ],
                    "temperature_2m": [25.0, 24.5, 23.0],
                    "relative_humidity_2m": [60, 65, 70],
                    "wind_speed_10m": [3.5, 4.2, 5.1],
                    "precipitation_probability": [0, 10, 20],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_weather_forecast(latitude=28.7041, longitude=77.1025)

        assert len(result) == 3
        # Verify timestamps are in Kolkata timezone
        assert result[0].timestamp.hour == 0
        assert result[1].timestamp.hour == 1
        assert result[2].timestamp.hour == 2

    @patch("wintersafe_ai.backend.app.services.weather.httpx.AsyncClient")
    def test_fetch_weather_forecast_empty(self, mock_client):
        """Test with empty hourly data."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": [],
                    "temperature_2m": [],
                    "relative_humidity_2m": [],
                    "wind_speed_10m": [],
                    "precipitation_probability": [],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_weather_forecast(latitude=28.7041, longitude=77.1025)
        assert len(result) == 0