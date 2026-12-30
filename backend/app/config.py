"""
Environment configuration for WinterSafe AI.

Uses python-dotenv style loading via os.getenv.
All secrets must be set via environment variables — never hardcode credentials.
"""

import os
from typing import List

# Open-Meteo configuration
OPENMETEO_BASE_URL = "https://api.open-meteo.com/v1"
OPENMETEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1"

# Default timeout for HTTP requests to Open-Meteo (seconds)
OPENMETEO_DEFAULT_TIMEOUT = 30

# Default forecast days
OPENMETEO_DEFAULT_FORECAST_DAYS = 7

# Indian Standard Time / Asia/Kolkata timezone offset in seconds (UTC+5:30)
ISK_OFFSET_SECONDS = 19800

# API versioning
API_V1_PREFIX = "/api/v1"

# CORS configuration
CORS_ORIGINS_ENV_VAR = "CORS_ORIGINS"
CORS_ORIGINS_DEFAULT = "*"

# Allowed pollutants and their Open-Meteo variable names
AIR_QUALITY_VARIABLES = ["pm2_5", "pm10", "no2", "co", "so2", "o3"]

# AQI scaling reference (WHO and approximate mappings)
AQI_SCALE_REFERENCE = {
    "pm2_5": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 30,
            "moderate": 60,
            "poor": 90,
            "very_poor": 120,
            "severe": 250,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
    "pm10": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 50,
            "moderate": 100,
            "poor": 200,
            "very_poor": 300,
            "severe": 400,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
    "no2": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 40,
            "moderate": 80,
            "poor": 180,
            "very_poor": 280,
            "severe": 400,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
    "co": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 500,
            "moderate": 1500,
            "poor": 2500,
            "very_poor": 3500,
            "severe": 9000,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
    "so2": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 20,
            "moderate": 40,
            "poor": 80,
            "very_poor": 160,
            "severe": 360,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
    "o3": {
        "breakpoints_µg_m3": {
            "good": 0,
            "satisfactory": 50,
            "moderate": 100,
            "poor": 160,
            "very_poor": 240,
            "severe": 400,
        },
        "aqi_breakpoints": {
            "good": 50,
            "satisfactory": 100,
            "moderate": 200,
            "poor": 300,
            "very_poor": 400,
            "severe": 500,
        },
    },
}


def get_cors_origins() -> List[str]:
    """Parse CORS origins from environment variable."""
    raw = os.getenv(CORS_ORIGINS_ENV_VAR, CORS_ORIGINS_DEFAULT)
    if raw == "*":
        return ["*"]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def is_development() -> bool:
    """Check if the application is running in development mode."""
    return os.getenv("ENVIRONMENT", "development").lower() == "development"


def is_production() -> bool:
    """Check if the application is running in production mode."""
    return not is_development()