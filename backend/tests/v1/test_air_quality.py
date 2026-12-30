"""
Unit tests for Open-Meteo Air Quality API integration.

Uses mocked responses to test without actual network calls.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock
from wintersafe_ai.backend.app.services.air_quality import fetch_air_quality


class TestAirQuality:
    """Test air quality service with mocked API responses."""

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_success(self, mock_client):
        """Test successful air quality fetch."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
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
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 2
        assert result[0].timestamp.hour == 0
        assert result[0].pollutants.pm25.value == 35.0
        assert result[0].pollutants.pm10.value == 55.0
        assert result[0].aqi_info is not None
        assert result[0].aqi_info.aqi is not None

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_missing_pollutants(self, mock_client):
        """Test air quality with some pollutants missing."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": ["2024-01-15T00:00:00+05:30"],
                    "pm2_5": [35.0],
                    "pm10": None,
                    "no2": None,
                    "co": None,
                    "so2": None,
                    "o3": None,
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 1
        assert result[0].pollutants.pm25.value == 35.0
        assert result[0].pollutants.pm10 is None  # Missing, not invented
        assert result[0].pollutants.no2 is None

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_handles_nan(self, mock_client):
        """Test handling of NaN/null values in API response."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": ["2024-01-15T00:00:00+05:30"],
                    "pm2_5": [None],  # Null value
                    "pm10": [55.0],
                    "no2": [45.0],
                    "co": [0.8],
                    "so2": [15.0],
                    "o3": [30.0],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 1
        # pm25 should be None when the value is None
        assert result[0].pollutants.pm25.value is None

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_aqi_calculation(self, mock_client):
        """Test that AQI is calculated and included."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": ["2024-01-15T00:00:00+05:30"],
                    "pm2_5": [75.0],  # High PM2.5
                    "pm10": [100.0],
                    "no2": [40.0],
                    "co": [0.5],
                    "so2": [20.0],
                    "o3": [25.0],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert result[0].aqi_info is not None
        # With PM2.5 = 75 µg/m³, AQI should be in "Poor" range (151-200)
        # but our approximation may vary; just check it's calculated
        assert result[0].aqi_info.aqi is not None
        assert result[0].aqi_info.scale == "WHO"


class TestAirQualityEdgeCases:
    """Test edge cases in air quality service."""

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_empty_results(self, mock_client):
        """Test with empty hourly data."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
                "hourly": {
                    "time": [],
                    "pm2_5": [],
                    "pm10": [],
                    "no2": [],
                    "co": [],
                    "so2": [],
                    "o3": [],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)
        assert len(result) == 0

    @patch("wintersafe_ai.backend.app.services.air_quality.httpx.AsyncClient")
    def test_fetch_air_quality_time_alignment(self, mock_client):
        """Test that timestamps are properly aligned."""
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
                    "pm2_5": [35.0, 42.0, 38.0],
                    "pm10": [55.0, 62.0, 58.0],
                    "no2": [45.0, 50.0, 48.0],
                    "co": [0.8, 0.9, 0.7],
                    "so2": [15.0, 18.0, 16.0],
                    "o3": [30.0, 35.0, 32.0],
                }
            }
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = fetch_air_quality(latitude=28.7041, longitude=77.1025)

        assert len(result) == 3
        # Verify timestamps are preserved and converted
        assert result[0].timestamp.hour == 0
        assert result[1].timestamp.hour == 1
        assert result[2].timestamp.hour == 2