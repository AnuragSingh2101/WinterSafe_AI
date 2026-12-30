"""
Unit tests for Open-Meteo Geocoding API integration.

Uses mocked responses to test without actual network calls.
"""

import httpx
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.geocoding import search_city
from app.middleware.error_handler import TimeoutError as GeoTimeout


def _make_mock_client(payload: dict):
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json = MagicMock(return_value=payload)

    mock_instance = AsyncMock()
    mock_instance.get = AsyncMock(return_value=mock_response)
    return mock_instance


class TestGeocoding:
    """Test geocoding service with mocked API responses."""

    @pytest.mark.asyncio
    @patch("app.services.geocoding.httpx.AsyncClient")
    async def test_search_city_success(self, mock_client):
        """Test successful city search."""
        payload = {
            "results": [
                {
                    "name": "Delhi",
                    "latitude": 28.7041,
                    "longitude": 77.1025,
                    "country": "India",
                }
            ],
            "count": 1,
        }
        mock_instance = _make_mock_client(payload)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await search_city(city_name="Delhi", country="India")

        assert result.count == 1
        assert len(result.results) == 1
        assert result.results[0].name == "Delhi"
        assert result.results[0].latitude == 28.7041
        assert result.results[0].longitude == 77.1025

    @pytest.mark.asyncio
    @patch("app.services.geocoding.httpx.AsyncClient")
    async def test_search_city_no_results(self, mock_client):
        """Test city search with no results."""
        mock_instance = _make_mock_client({"results": [], "count": 0})
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = await search_city(city_name="NonexistentCity123")

        assert result.count == 0
        assert len(result.results) == 0

    @pytest.mark.asyncio
    @patch("app.services.geocoding.httpx.AsyncClient")
    async def test_search_city_timeout(self, mock_client):
        """Test geocoding API timeout raises TimeoutError."""
        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(side_effect=httpx.TimeoutException("timed out"))
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        with pytest.raises(GeoTimeout):
            await search_city(city_name="Delhi")
