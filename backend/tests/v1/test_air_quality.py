"""
Unit tests for Open-Meteo Air Quality API integration.

Uses mocked responses to test without actual network calls.
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.air_quality import fetch_air_quality


def _make_mock_client(payload: dict):
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json = MagicMock(return_value=payload)

    mock_instance = AsyncMock()
    mock_instance.get = AsyncMock(return_value=mock_response)
    return mock_instance


class TestAirQuality:
    """Test air quality service with mocked API responses."""

    @pytest.mark.asyncio
    @patch("app.services.air_quality.httpx.AsyncClient")
    async def test_fetch_air_quality_success(self, mock_client):
        """Test successful air quality fetch with provider US AQI."""
        payload = {
            "hourly": {
                "time": [
                    "2024-01-15T00:00:00+05:30",
                    "2024-01-15T01:00:00+05:30",
                ],
                "pm2_5": [35.0, 42.0],
                "pm10": [55.0, 62.0],
                "no2": [45.0, 50.0],
                "co": [0.8, 0.9],
                "so2": [15.0, 18.0],
                "o3": [30.0, 35.0],
                "us_aqi": [95, 118],
            }
        }
        mock_instance = _make_mock_client(payload)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 2
        assert result[0].timestamp.hour == 0
        assert result[0].pollutants.pm25.value == 35.0
        assert result[0].pollutants.pm10.value == 55.0
        assert result[0].aqi_info is not None
        assert result[0].aqi_info.aqi == 95
        assert result[0].aqi_info.scale == "US AQI"

    @pytest.mark.asyncio
    @patch("app.services.air_quality.httpx.AsyncClient")
    async def test_fetch_air_quality_missing_pollutants(self, mock_client):
        """Test air quality with some pollutants missing (never invented)."""
        payload = {
            "hourly": {
                "time": ["2024-01-15T00:00:00+05:30"],
                "pm2_5": [35.0],
                "pm10": [None],
                "no2": [None],
                "co": [None],
                "so2": [None],
                "o3": [None],
                "us_aqi": [None],
            }
        }
        mock_instance = _make_mock_client(payload)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 1
        assert result[0].pollutants.pm25.value == 35.0
        assert result[0].pollutants.pm10.value is None
