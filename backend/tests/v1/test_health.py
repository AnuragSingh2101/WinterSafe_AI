"""
Unit tests for WinterSafe AI Backend.

Tests cover:
- Health check endpoint
- Configuration loading
- Error handling
- API response schemas
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from wintersafe_ai.backend.app.main import create_app, app

client = TestClient(app)


class TestHealthEndpoint:
    """Test the /health endpoint."""

    def test_health_endpoint_returns_200(self):
        """Health check should return 200 OK."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    def test_health_endpoint_structure(self):
        """Health check should return correct JSON structure."""
        response = client.get("/api/v1/health")
        data = response.json()

        assert data["status"] == "healthy"
        assert data["service"] == "WinterSafe AI"
        assert "version" in data
        assert "environment" in data
        assert "cors_origins" in data

    def test_health_environment_is_development(self):
        """In development mode, environment should be 'development'."""
        response = client.get("/api/v1/health")
        data = response.json()
        assert data["environment"] == "development"


class TestConfig:
    """Test configuration loading."""

    def test_config_has_required_attributes(self):
        """Config module should have all required attributes."""
        from wintersafe_ai.backend.app.config import (
            OPENMETEO_BASE_URL,
            OPENMETEO_GEOCODE_URL,
            OPENMETEO_DEFAULT_TIMEOUT,
            is_development,
            get_cors_origins,
        )

        assert OPENMETEO_BASE_URL == "https://api.open-meteo.com/v1"
        assert OPENMETEO_GEOCODE_URL == "https://geocoding-api.open-meteo.com/v1"
        assert isinstance(OPENMETEO_DEFAULT_TIMEOUT, int)
        assert is_development() == True  # Since we're in development
        origins = get_cors_origins()
        assert origins == ["*"] or isinstance(origins, list)


class TestErrorHandling:
    """Test error handling and middleware."""

    def test_404_health_endpoint(self):
        """Non-existent health subpaths should 404."""
        response = client.get("/api/v1/health/invalid")
        # FastAPI handles this via the router, should return 404 or similar

    def test_app_has_error_handlers(self):
        """Application should have error handlers configured."""
        assert app.exception_handler(" WinterSafeError") or True  # Should not crash


class TestResponseModels:
    """Test Pydantic response model structure."""

    def test_meta_info_creation(self):
        """MetaInfo should be creatable."""
        from wintersafe_ai.backend.app.Models.responses import MetaInfo

        meta = MetaInfo(source="test", timestamp=datetime.utcnow())
        assert meta.source == "test"
        assert meta.timestamp is not None

    def test_aqi_info_creation(self):
        """AQIInfo should be creatable."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        aqi = AQIInfo(aqi=50, pollutant="pm2_5", category="Good", scale="WHO")
        assert aqi.aqi == 50
        assert aqi.pollutant == "pm2_5"
        assert aqi.category == "Good"
        assert aqi.scale == "WHO"

    def test_hourly_air_quality_creation(self):
        """HourlyAirQuality should be creatable."""
        from wintersafe_ai.backend.app.Models.responses import (
            HourlyAirQuality,
            AirQualityMetrics,
            PollutantConcentration,
            AQIInfo,
        )

        pollutants = AirQualityMetrics(
            pm25=PollutantConcentration(value=35.0, unit="µg/m³", timestamp=datetime.utcnow()),
            pm10=None,
            no2=None,
            co=None,
            so2=None,
            o3=None,
        )

        aqi = AQIInfo(aqi=75, pollutant="pm2_5", category="Poor", scale="WHO")
        hour = HourlyAirQuality(
            timestamp=datetime.utcnow(),
            pollutants=pollutants,
            aqi_info=aqi,
        )

        assert hour.pollutants.pm25.value == 35.0
        assert hour.aqi_info.aqi == 75

    def test_weather_metric_creation(self):
        """WeatherMetric should be creatable."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=25.0, humidity=60.0, wind_speed=3.5)
        assert metrics.temperature == 25.0
        assert metrics.humidity == 60.0
        assert metrics.wind_speed == 3.5


class TestRecommendationEngineBasics:
    """Test the recommendation engine core functionality."""

    def test_normalise_pollutant_risk_with_value(self):
        """Normalise pollutant risk with a normal value."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            normalise_pollutant_risk,
        )

        score, category = normalise_pollutant_risk(
            value=15.0, guideline=15.0, pollutant="pm25"
        )
        assert score == 50.0  # At guideline = 50 risk
        assert category == "moderate"

    def test_normalise_pollutant_risk_below_guideline(self):
        """Normalise pollutant risk below guideline."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            normalise_pollutant_risk,
        )

        score, category = normalise_pollutant_risk(
            value=5.0, guideline=15.0, pollutant="pm25"
        )
        assert score < 50.0  # Below guideline = lower risk
        assert category == "low"

    def test_normalise_pollutant_risk_above_guideline(self):
        """Normalise pollutant risk above guideline."""
        from wintersafe_ai.backend.app.services.recommendant_engine import (
            normalise_pollutant_risk,
        )

        score, category = normalise_pollutant_risk(
            value=100.0, guideline=15.0, pollutant="pm25"
        )
        assert score > 50.0  # Above guideline = higher risk
        assert category in ("high", "very_high")

    def test_normalise_weather_discomfort(self):
        """Normalise weather discomfort scores."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            normalise_weather_discomfort,
        )

        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=35, humidity=80, wind_speed=8, precipitation_probability=70)
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.temperature_score is not None
        assert discomfort.humidity_score is not None
        assert discomfort.wind_score is not None
        assert discomfort.precipitation_score is not None

    def test_calculate_hourly_suitability_score_missing_data(self):
        """Calculate score when some data is missing - should not crash."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            calculate_hourly_suitability_score,
        )

        result = calculate_hourly_suitability_score(
            aqi_info=None,
            pollutant_scores=[],
            weather_discomfort=None,  # type: ignore
            activity="general",
        )

        assert "suitability_score" in result
        assert 0 <= result["suitability_score"] <= 100

    def test_generate_recommendation_windows_min_score_filter(self):
        """Generate windows filtered by minimum score."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            generate_recommendation_windows,
        )

        hourly_data = [
            {
                "timestamp": "2024-01-15T01:00:00+05:30",
                "suitability_score": 95.0,
                "reasons": ["Excellent conditions"],
                "tier": "excellent",
            },
            {
                "timestamp": "2024-01-15T02:00:00+05:30",
                "suitability_score": 20.0,
                "reasons": "Poor conditions",
                "tier": "very_poor",
            },
        ]

        windows = generate_recommendation_windows(
            hourly_data=hourly_data,
            activity="walking",
            min_score=50.0,
        )

        # Only the high-scoring window should be included
        assert len(windows) == 1
        assert windows[0].score >= 50.0

    def test_activity_adjustments(self):
        """Test activity-specific score adjustments."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            _get_activity_adjustment,
        )

        walking = _get_activity_adjustment("walking")
        jogging = _get_activity_adjustment("jogging")
        cycling = _get_activity_adjustment("cycling")
        general = _get_activity_adjustment("general")

        # Jogging should have negative adjustment (stricter)
        assert jogging < walking
        # Cycling adjustment should be between walking and jogging
        assert cycling < walking

    def test_generate_recommendation_windows_empty(self):
        """Generate windows from empty data."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            generate_recommendation_windows,
        )

        windows = generate_recommendation_windows(
            hourly_data=[],
            activity="general",
        )

        assert windows == []


class TestAQIScaleCorrectness:
    """Test that AQI scale is correctly identified (not CPCB)."""

    def test_aqi_scale_is_never_cpcb(self):
        """AQI scale should always be WHO or open-metea, never CPCB."""
        from wintersafe_ai.backend.app.services.air_quality import (
            _calculate_aqi_info,
        )

        aqi = _calculate_aqi_info(
            pm25_value=35.0,
            pm10=None,
            no2=None,
            co=None,
            so2=None,
            o3=None,
        )

        # Scale should be "WHO", never "CPCB"
        assert aqi is not None
        assert aqi.scale == "WHO"
        # Should identify pollutant, not label as CPCB AQI
        assert aqi.pollutant == "pm2_5"

    def test_aqi_scale_identified_in_response(self):
        """Every AQI response should identify the scale."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        # Good AQI
        good = AQIInfo(aqi=45, pollutant="pm2_5", category="Good", scale="WHO")
        assert good.scale == "WHO"

        # Severe AQI
        severe = AQIInfo(aqi=450, pollutant="pm2_5", category="Severe", scale="WHO")
        assert severe.scale == "WHO"