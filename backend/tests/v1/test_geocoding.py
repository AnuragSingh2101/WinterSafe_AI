"""
Unit tests for Open-Meteo Geocoding API integration.

Uses mocked responses to test without actual network calls.
"""

import pytest
from unittest.mock import patch, AsyncMock
from wintersafe_ai.backend.app.services.geocoding import search_city


class TestGeocoding:
    """Test geocoding service with mocked API responses."""

    @patch("wintersafe_ai.backend.app.services.geocoding.httpx.AsyncClient")
    def test_search_city_success(self, mock_client):
        """Test successful city search."""
        # Mock the API response
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value={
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
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = search_city(city_name="Delhi", country="India")

        assert result.count == 1
        assert len(result.results) == 1
        assert result.results[0].name == "Delhi"
        assert result.results[0].latitude == 28.7041
        assert result.results[0].longitude == 77.1025

    @patch("wintersafe_ai.backend.app.services.geocoding.httpx.AsyncClient")
    def test_search_city_no_results(self, mock_client):
        """Test city search with no results."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(return_value={"results": [], "count": 0})

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = search_city(city_name="NonexistentCity123")

        assert result.count == 0
        assert len(result.results) == 0

    @patch("wintersafe_ai.backend.app.services.geocoding.httpx.AsyncClient")
    def test_search_city_timeout(self, mock_client):
        """Test geocoding API timeout."""
        import httpx

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(
            side_effect=httpx.TimeoutException()
        )
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        from wintersafe_ai.backend.app.services.geocoding import TimeoutError as GeoTimeout

        with pytest.raises(GeoTimeout) as exc_info:
            search_city(city_name="Delhi", timeout=5)

        assert "Geocoding API" in str(exci_info.value)


class TestGeocodingEdgeCases:
    """Test edge cases in geocoding."""

    @patch("wintersafe_ai.backend.app.services.geocoding.httpx.AsyncClient")
    def test_search_city_malformed_response(self, mock_client):
        """Test handling of malformed API response."""
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(
            return_value="not_json"  # Invalid JSON
        )

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        from wintersafe_ai.backend.app.services.geocoding import ExternalAPIError

        with pytest.raises(ExternalAPIError):
            search_city(city_name="Delhi")

    @patch("wintersafe_ai.backend.app.services.geocoding.httpx.AsyncClient")
    def test_search_city_empty_name(self, mock_client):
        """Test search with empty city name."""
        # This should still make the API call; validation may vary
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_response.json = AsyncMock(return_value={"results": [], "count": 0})

        mock_instance = AsyncMock()
        mock_instance.get = AsyncMock(return_value=mock_response)
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=None)

        result = search_city(city_name="")
        assert result.count == 0