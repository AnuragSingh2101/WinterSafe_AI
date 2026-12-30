"""
Unit tests for WinterSafe AI Backend - Configuration and Error Handling.

Tests cover environment configuration, CORS, and error handling.
"""

import pytest
from app.config import (
    is_development,
    is_production,
    get_cors_origins,
    OPENMETEO_BASE_URL,
    OPENMETEO_GEOCODE_URL,
    OPENMETEO_DEFAULT_TIMEOUT,
    API_V1_PREFIX,
    CORS_ORIGINS_ENV_VAR,
)


class TestConfiguration:
    """Test configuration module attributes and behaviors."""

    def test_development_default(self):
        """Default environment should be development."""
        assert is_development() == True

    def test_production_when_set(self):
        """Production mode when ENVIRONMENT is set."""
        import os
        os.environ["ENVIRONMENT"] = "production"
        try:
            from app.config import is_production as ip
            assert ip() == True
        finally:
            del os.environ["ENVIRONMENT"]

    def test_get_cors_origins_default(self, monkeypatch):
        """CORS origins default to wildcard when env var is unset."""
        monkeypatch.delenv(CORS_ORIGINS_ENV_VAR, raising=False)
        origins = get_cors_origins()
        assert origins == ["*"]

    def test_get_cors_origins_custom(self):
        """CORS origins from environment variable."""
        import os
        os.environ[CORS_ORIGINS_ENV_VAR] = "http://localhost:3000,http://127.0.0.1:3000"
        try:
            from app.config import get_cors_origins as gco
            origins = gco()
            assert origins == ["http://localhost:3000", "http://127.0.0.1:3000"]
        finally:
            del os.environ[CORS_ORIGINS_ENV_VAR]

    def test_openmeteo_base_url(self):
        """Open-Meteo base URL is correct."""
        assert OPENMETEO_BASE_URL == "https://api.open-meteo.com/v1"

    def test_openmeteo_geocode_url(self):
        """Open-Meteo geocode URL is correct."""
        assert OPENMETEO_GEOCODE_URL == "https://geocoding-api.open-meteo.com/v1"

    def test_default_timeout(self):
        """Default timeout is reasonable."""
        assert OPENMETEO_DEFAULT_TIMEOUT == 30

    def test_api_v1_prefix(self):
        """API version prefix is correct."""
        assert API_V1_PREFIX == "/api/v1"


class TestAQIScaleIntegrity:
    """Ensure AQI scale is never misidentified as CPCB."""

    def test_never_label_as_cpcb(self):
        """Test that AQI scale is never CPCB."""
        # The config should never produce CPCB scale
        from app.config import AIR_QUALITY_VARIABLES

        # All variables should be WHO/open-meteo, not CPCB
        for var in AIR_QUALITY_VARIABLES:
            assert var in ["pm2_5", "pm10", "no2", "co", "so2", "o3"]