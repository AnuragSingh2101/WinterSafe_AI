"""
Unit tests for Clear Air Window Recommendation Engine.

Tests the transparent, rule-based scoring algorithm.
"""

import pytest
from datetime import datetime
from wintersafe_ai.backend.app.services.recommendation_engine import (
    normalise_pollutant_risk,
    normalise_weather_discomfort,
    calculate_hourly_suitability_score,
    generate_recommendation_windows,
    _get_activity_adjustment,
    PollutantRiskScore,
    WeatherDiscomfort,
    AQIInfo,
)


class TestPollutantRiskNormalisation:
    """Test pollutant risk normalisation to 0-100 scale."""

    def test_pm25_at_guideline(self):
        """PM2.5 at WHO guideline (15 µg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=15.0, guideline=15.0, pollutant="pm25"
        )
        assert score == 50.0
        assert category == "moderate"

    def test_pm25_below_guideline(self):
        """PM2.5 below guideline = lower risk."""
        score, category = normalise_pollutant_risk(
            value=5.0, guideline=15.0, pollutant="pm25"
        )
        assert score < 50.0
        assert category == "low"

    def test_pm25_above_guideline(self):
        """PM2.5 above guideline = higher risk."""
        score, category = normalise_pollutant_risk(
            value=50.0, guideline=15.0, pollutant="pm25"
        )
        assert score > 50.0
        assert category in ("high", "very_high")

    def test_pm25_severe(self):
        """PM2.5 severely above guideline = very high risk."""
        score, category = normalise_pollutant_risk(
            value=250.0, guideline=15.0, pollutant="pm25"
        )
        assert score == 100.0  # Caps at 100
        assert category == "very_high"

    def test_pm25_none(self):
        """PM2.5 None value returns None score."""
        from wintersafe_ai.backend.app.Models.responses import PollutantRiskScore

        score, category = normalise_pollutant_risk(
            value=None, guideline=15.0, pollutant="pm25"
        )
        assert score is None
        assert category == "unknown"

    def test_pm10_at_guideline(self):
        """PM10 at WHO guideline (50 µg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=50.0, guideline=50.0, pollutant="pm10"
        )
        assert score == 50.0
        assert category == "moderate"

    def test_no2_at_guideline(self):
        """NO2 at WHO guideline (40 µg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=40.0, guideline=40.0, pollutant="no2"
        )
        assert score == 50.0
        assert category == "moderate"

    def test_co_at_guideline(self):
        """CO at WHO guideline (4.0 mg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=4.0, guideline=4.0, pollutant="co"
        )
        assert score == 50.0
        assert category == "moderate"

    def test_so2_at_guideline(self):
        """SO2 at WHO guideline (20 µg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=20.0, guideline=20.0, pollutant="so2"
        )
        assert score == 50.0
        assert category == "moderate"

    def test_o3_at_guideline(self):
        """O3 at WHO guideline (100 µg/m³) = 50 risk score."""
        score, category = normalise_pollutant_risk(
            value=100.0, guideline=100.0, pollutant="o3"
        )
        assert score == 50.0
        assert category == "moderate"


class TestWeatherDiscomfortNormalisation:
    """Test weather discomfort normalisation."""

    def test_weather_discomfort_all_none(self):
        """All weather metrics None → all scores None."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=None, humidity=None, wind_speed=None)
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.temperature_score is None
        assert discomfort.humidity_score is None
        assert discomfort.wind_score is None
        assert discomfort.precipitation_score is None

    def test_weather_discomfort_optimal(self):
        """Optimal weather → low discomfort scores."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=25, humidity=50, wind_speed=2, precipitation_probability=0)
        discomfort = normalise_weather_discomfort(metrics)

        # Temperature 25°C is optimal (10-30°C range)
        assert discomfort.temperature_score == 0.0

        # Humidity 50% is optimal
        assert discomfort.humidity_score == 0.0

        # Wind 2 m/s is optimal (< 5 m/s)
        assert discomfort.wind_score == 0.0

    def test_weather_discomfort_extreme_heat(self):
        """Extreme heat → high temperature score."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=45, humidity=50, wind_speed=2, precipitation_probability=0)
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.temperature_score > 50  # Well above optimal

    def test_weather_discomfort_high_humidity(self):
        """High humidity → high humidity score."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=25, humidity=90, wind_speed=2, precipitation_probability=0)
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.humidity_score > 50

    def test_weather_discomfort_high_wind(self):
        """High wind → high wind score."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(temperature=25, humidity=50, wind_speed=10, precipitation_probability=0)
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.wind_score > 50

    def test_weather_discomfort_high_precip_prob(self):
        """High precipitation probability → high score."""
        from wintersafe_ai.backend.app.Models.responses import WeatherMetric

        metrics = WeatherMetric(
            temperature=25, humidity=50, wind_speed=2, precipitation_probability=80
        )
        discomfort = normalise_weather_discomfort(metrics)

        assert discomfort.precipitation_score > 50


class TestSuitabilityScoring:
    """Test hourly suitability score calculation."""

    def test_suitability_score_range(self):
        """Suitability score should be between 0 and 100."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=AQIInfo(aqi=50, pollutant="pm2_5", category="Good", scale="WHO"),
            pollutant_scores=[
                PollutantRiskScore(
                    pollutant="pm2_5", value=15.0, unit="µg/m³", score=50.0, category="moderate"
                )
            ],
            weather_discomfort=None,  # type: ignore
            activity="general",
        )

        assert 0 <= result["suitability_score"] <= 100

    def test_suitability_with_good_data(self):
        """Suitability with good air quality and good weather."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=AQIInfo(aqi=30, pollutant="pm2_5", category="Good", scale="WHO"),
            pollutant_scores=[
                PollutantRiskScore(
                    pollutant="pm2_5", value=15.0, unit="µg/m³", score=50.0, category="moderate"
                )
            ],
            weather_discomfort=None,  # type: ignore
            activity="walking",
        )

        assert "suitability_score" in result
        assert "reasons" in result
        assert result["tier"] in ("excellent", "good", "moderate")

    def test_suitability_dominant_pollutant(self):
        """Test that dominant pollutant risk is reported."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=AQIInfo(aqi=150, pollutant="pm2_5", category="Poor", scale="WHO"),
            pollutant_scores=[
                PollutantRiskScore(
                    pollutant="pm2_5", value=75.0, unit="µg/m³", score=100.0, category="very_high"
                ),
                PollutantRiskScore(
                    pollutant="pm10", value=50.0, unit="µg/m³", score=50.0, category="moderate"
                ),
            ],
            weather_discomfort=None,  # type: ignore
            activity="jogging",
        )

        assert result["dominant_pollutant_risk"] == 100.0
        assert result["pollutant_count"] == 2

    def test_suitability_no_pollutant_data(self):
        """Suitability score when no pollutant data available."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=None,
            pollutant_scores=[],
            weather_discomfort=None,  # type: ignore
            activity="general",
        )

        assert 0 <= result["suitability_score"] <= 100
        # With no data, score should be neutral (~50) or based only on weather


class TestRecommendationWindows:
    """Test recommendation window generation."""

    def test_generate_windows_with_data(self):
        """Generate windows from hourly data."""
        hourly_data = [
            {
                "timestamp": "2024-01-15T06:00:00+05:30",
                "suitability_score": 92.5,
                "reasons": ["Low pollutant risk", "Good weather"],
                "tier": "excellent",
            },
            {
                "timestamp": "2024-01-15T14:00:00+05:30",
                "suitability_score": 35.0,
                "reasons": ["High PM2.5", "Hot temperature"],
                "tier": "poor",
            },
            {
                "timestamp": "2024-01-15T20:00:00+05:30",
                "suitability_score": 78.3,
                "reasons": ["Moderate pollutants", "Cool temperature"],
                "tier": "good",
            },
        ]

        windows = generate_recommendation_windows(
            hourly_data=hourly_data,
            activity="walking",
            min_score=50.0,
        )

        assert len(windows) == 2  # Only windows >= 50.0
        assert windows[0].score >= windows[1].score  # Sorted descending
        assert windows[0].rank == 1
        assert windows[1].rank == 2

    def test_generate_windows_empty(self):
        """Generate windows from empty data."""
        windows = generate_recommendation_windows(
            hourly_data=[],
            activity="general",
        )
        assert windows == []

    def test_generate_windows_min_score_filter(self):
        """Min score filter works correctly."""
        hourly_data = [
            {"timestamp": "01:00", "suitability_score": 95.0, "reasons": ["Great"], "tier": "excellent"},
            {"timestamp": "02:00", "suitability_score": 30.0, "reasons": ["Bad"], "tier": "very_poor"},
            {"timestamp": "03:00", "suitability_score": 70.0, "reasons": ["Good"], "tier": "good"},
        ]

        windows = generate_recommendation_windows(
            hourly_data=hourly_data,
            activity="cycling",
            min_score=50.0,
        )

        assert len(windows) == 2  # 95 and 70 only
        assert windows[0].score == 95.0
        assert windows[1].score == 70.0

    def test_activity_adjustment_values(self):
        """Test activity-specific adjustments."""
        assert _get_activity_adjustment("walking") == 0.0
        assert _get_activity_adjustment("jogging") == -5.0
        assert _get_activity_adjustment("cycling") == -3.0
        assert _get_activity_adjustment("general") == 0.0

    def test_reasons_built_for_high_pollutant(self):
        """Reasons include pollutant risk info."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=AQIInfo(aqi=180, pollutant="pm2_5", category="Poor", scale="WHO"),
            pollutant_scores=[
                PollutantRiskScore(
                    pollutant="pm2_5", value=75.0, unit="µg/m³", score=100.0, category="very_high"
                )
            ],
            weather_discomfort=None,  # type: ignore
            activity="general",
        )

        assert len(result["reasons"]) > 0
        # Should mention the high pollutant risk
        reason_text = " ".join(result["reasons"])
        assert "pollutant" in reason_text.lower() or "100" in reason_text


class TestEqualScores:
    """Test handling of equal scores."""

    def test_equal_scores_sorted_by_timestamp(self):
        """Equal scores should be sorted by timestamp (earliest first)."""
        from wintersafe_ai.backend.app.services.recommendation_engine import (
            generate_recommendation_windows,
        )

        hourly_data = [
            {
                "timestamp": "2024-01-15T06:00:00+05:30",
                "suitability_score": 80.0,
                "reasons": ["Equal score earlier"],
                "tier": "good",
            },
            {
                "timestamp": "2024-01-15T12:00:00+05:30",
                "suitability_score": 80.0,
                "reasons": ["Equal score later"],
                "tier": "good",
            },
            {
                "timestamp": "2024-01-15T18:00:00+05:30",
                "suitability_score": 40.0,
                "reasons": ["Lower score"],
                "tier": "moderate",
            },
        ]

        windows = generate_recommendation_windows(
            hourly_data=hourly_data,
            activity="general",
            min_score=50.0,
        )

        assert len(windows) == 2
        # Earlier timestamp should have rank 1 when scores are equal
        assert windows[0].rank == 1
        assert windows[1].rank == 2
        # Both should have the same score
        assert windows[0].score == windows[1].score


class TestMissingVariables:
    """Test handling of missing variables."""

    def test_missing_pollutant_readings(self):
        """Test scoring when pollutants are missing."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        result = calculate_hourly_suitability_score(
            aqi_info=None,
            pollutant_scores=[],  # No pollutants available
            weather_discomfort=None,  # type: ignore
            activity="general",
        )

        # Should not crash; score should be based on available data
        assert 0 <= result["suitability_score"] <= 100

    def test_missing_weather_readings(self):
        """Test scoring when weather data is missing."""
        from wintersafe_ai.backend.app.Models.responses import AQIInfo

        # Only AQI data, no weather
        result = calculate_hourly_suitability_score(
            aqi_info=AQIInfo(aqi=30, pollutant="pm2_5", category="Good", scale="WHO"),
            pollutant_scores=[
                PollutantRiskScore(
                    pollutant="pm2_5", value=15.0, unit="µg/m³", score=50.0, category="moderate"
                )
            ],
            weather_discomfort=None,  # type: ignore
            activity="walking",
        )

        assert 0 <= result["suitability_score"] <= 100
        assert "reasons" in result