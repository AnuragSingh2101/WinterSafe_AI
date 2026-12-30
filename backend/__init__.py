# WinterSafe AI Backend Package
"""WinterSafe AI - Environmental Intelligence Platform Backend."""

from .config import is_development, is_production, get_cors_origins, OPENMETEO_BASE_URL, OPENMETEO_GEOCODE_URL, OPENMETEO_DEFAULT_TIMEOUT
from .main import create_app, app
from .api.v1.health import router as health_router
from .api.v1.air_quality import router as air_quality_router
from .api.v1.weather import router as weather_router
from .api.v1.analysis import router as analysis_router
from .api.v1.recommendations import router as recommendations_router
from .api.v1.assistant import router as assistant_router
from .services.geocoding import search_city
from .services.air_quality import fetch_air_quality
from .services.weather import fetch_weather_forecast
from .services.recommendation_engine import (
    calculate_hourly_suitability_score,
    generate_recommendation_windows,
    normalise_pollutant_risk,
    normalise_weather_discomfort,
    _get_activity_adjustment,
    PollutantRiskScore,
    WeatherDiscomfort,
    AQIInfo,
)
from .Models.responses import (
    AirQualityResponse,
    HourlyAirQuality,
    WeatherResponse,
    HourlyWeather,
    AnalysisResponse,
    MetaInfo,
    RecommendationWindow,
    PollutantRiskScore as PRS,
    WeatherDiscomfort as WD,
    AQIInfo as AI,
    GeocodeResult,
    GeocodeResponse,
    PollutantConcentration,
    WeatherMetric,
    AirQualityMetrics,
)

__all__ = [
    "is_development",
    "is_production", 
    "get_cors_origins",
    "OPENMETEO_BASE_URL",
    "OPENMETEO_GEOCODE_URL",
    "OPENMETEO_DEFAULT_TIMEOUT",
    "create_app",
    "app",
    "health_router",
    "air_quality_router",
    "weather_router",
    "analysis_router",
    "recommendations_router",
    "assistant_router",
    "search_city",
    "fetch_air_quality",
    "fetch_weather_forecast",
    "calculate_hourly_suitability_score",
    "generate_recommendation_windows",
    "normalise_pollutant_risk",
    "normalise_weather_discomfort",
    "_get_activity_adjustment",
    "PollutantRiskScore",
    "WeatherDiscomfort",
    "AQIInfo",
    "AirQualityResponse",
    "HourlyAirQuality",
    "WeatherResponse",
    "HourlyWeather",
    "AnalysisResponse",
    "MetaInfo",
    "RecommendationWindow",
    "PRS",
    "WD",
    "AI",
    "GeocodeResult",
    "GeocodeResponse",
    "PollutantConcentration",
    "WeatherMetric",
    "AirQualityMetrics",
]