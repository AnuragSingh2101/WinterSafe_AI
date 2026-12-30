"""
Unit tests for Open-Meteo Weather Forecast API integration.

Uses mocked responses to test without actual network calls.
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.weather import fetch_weather_forecast


def _make_mock_client(payload: dict):
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json = MagicMock(return_value=payload)

    mock_instance = AsyncMock()
    mock_instance.get = AsyncMock(return_value=mock_response)
    return mock_instance


class TestWeather:
    """Test weather service with mocked API responses."""

    @pytest.mark.asyncio
    @patch("app.services.weather.httpx.AsyncClient")
    async def test_fetch_weather_forecast_success(self, mock_client):
        """Test successful weather forecast fetch."""
        payload = {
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
        mock_instance = _make_mock_client(payload)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await fetch_weather_forecast(latitude=28.7041, longitude=77.1025)

        assert len(result) == 2
        assert result[0].metrics.temperature == 25.0
        assert result[0].metrics.humidity == 60.0
        assert result[0].metrics.wind_speed == 3.5
        assert result[0].metrics.precipitation_probability == 0.0

    @pytest.mark.asyncio
    @patch("app.services.weather.httpx.AsyncClient")
    async def test_fetch_weather_forecast_missing_fields(self, mock_client):
        """Test weather forecast with missing fields remaining None."""
        payload = {
            "hourly": {
                "time": ["2024-01-15T00:00:00+05:30"],
                "temperature_2m": [25.0],
                "relative_humidity_2m": [None],
                "wind_speed_10m": [None],
                "precipitation_probability": [None],
            }
        }
        mock_instance = _make_mock_client(payload)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await fetch_weather_forecast(latitude=28.7041, longitude=77.1025)

        assert len(result) == 1
        assert result[0].metrics.temperature == 25.0
        assert result[0].metrics.humidity is None
        assert result[0].metrics.wind_speed is None
