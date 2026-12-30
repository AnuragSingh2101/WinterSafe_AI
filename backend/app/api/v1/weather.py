"""
Weather Forecast API endpoint for WinterSafe AI.

GET /api/v1/weather?city=<city_name>

Fetches hourly weather forecast from Open-Meteo for a given location.
Aligns weather responses with air-quality timestamps.

Query parameters:
- city: City name (required)
- activity: Activity profile (walking, jogging, cycling, general) — default: general
"""

from fastapi import APIRouter, Query, HTTPException, Request
from ...services.geocoding import search_city
from ...services.weather import fetch_weather_forecast
from ...Models.responses import (
    WeatherResponse,
    HourlyWeather,
    WeatherMetric,
    MetaInfo,
)
from typing import Optional
from datetime import datetime

router = APIRouter(tags=["weather"])


@router.get("/weather", tags=["weather"])
async def get_weather(
    request: Request,
    city: str = Query(..., description="City name to fetch weather for"),
    activity: str = Query("general", description="Activity profile: walking, jogging, cycling, general"),
) -> dict:
    """
    Fetch hourly weather forecast for a city.

    Uses Open-Meteo Geocoding API to resolve the city to coordinates,
    then fetches hourly temperature, humidity, wind speed,
    and precipitation probability.

    Returns structured hourly data with source attribution and timestamps.
    """
    try:
        # Step 1: Geocode the city to get latitude/longitude
        geocode_result = await search_city(city_name=city)

        if not geocode_result.results:
            raise HTTPException(
                status_code=404,
                detail=f"City '{city}' not found in Open-Meteo Geocoding API",
            )

        # Use the first result
        location = geocode_result.results[0]
        latitude = location.latitude
        longitude = location.longitude
        location_name = location.name

        # Step 2: Fetch weather forecast
        weather_hours = await fetch_weather_forecast(
            latitude=float(latitude),
            longitude=float(longitude),
        )

        # Build response
        from ...Models.responses import WeatherMetric
        from datetime import datetime, timezone

        # Get first hour's data
        first_hour = weather_hours[0]
        metrics = first_hour.metrics

        serialized_hours = []
        for h in weather_hours:
            m = h.metrics
            serialized_hours.append({
                "timestamp": h.timestamp.isoformat() if hasattr(h.timestamp, "isoformat") else str(h.timestamp),
                "metrics": {
                    "temperature": m.temperature,
                    "humidity": m.humidity,
                    "wind_speed": m.wind_speed,
                    "precipitation_probability": m.precipitation_probability,
                },
            })

        return {
            "meta": {
                "source": "Open-Meteo",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            "location": location_name,
            "coordinates": {
                "latitude": float(latitude),
                "longitude": float(longitude),
            },
            "hourly_data": serialized_hours,
            "metrics": {
                "temperature": metrics.temperature,
                "humidity": metrics.humidity,
                "wind_speed": metrics.wind_speed,
                "precipitation_probability": metrics.precipitation_probability,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch weather data: {str(e)}",
        )