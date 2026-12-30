"""
Air Quality API endpoint for WinterSafe AI.

GET /api/v1/air-quality?city=<city_name>

Fetches hourly air quality data from Open-Meteo for a given location.
Aligns air-quality and weather responses by timestamp.

Query parameters:
- city: City name (required)
- activity: Activity profile (walking, jogging, cycling, general) — default: general
"""

from fastapi import APIRouter, Query, HTTPException, Request
from ...services.geocoding import search_city
from ...services.air_quality import fetch_air_quality
from ...Models.responses import (
    AirQualityResponse,
    HourlyAirQuality,
    AQIInfo,
    MetaInfo,
)
from typing import Optional

router = APIRouter(tags=["air-quality"])


@router.get("/air-quality", tags=["air-quality"])
async def get_air_quality(
    request: Request,
    city: str = Query(..., description="City name to fetch air quality for"),
    activity: str = Query("general", description="Activity profile: walking, jogging, cycling, general"),
) -> dict:
    """
    Fetch hourly air quality data for a city.

    Uses Open-Meteo Geocoding API to resolve the city to coordinates,
    then fetches hourly PM2.5, PM10, NO2, CO, SO2, O3 and AQI data.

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

        # Step 2: Fetch air quality data
        aqi_hours = await fetch_air_quality(
            latitude=float(latitude),
            longitude=float(longitude),
        )

        # Build response
        from ...Models.responses import AirQualityMetrics, PollutantConcentration, AQIInfo
        from datetime import datetime, timezone

        # Get first hour's data
        first_hour = aqi_hours[0]
        pollutants = first_hour.pollutants

        # Build AQI info
        aqi_info = AQIInfo(
            aqi=first_hour.aqi_info.aqi,
            pollutant=first_hour.aqi_info.pollutant,
            category=first_hour.aqi_info.category,
            scale=first_hour.aqi_info.scale,
        )

        # Serialize hourly data safely for JSON response
        serialized_hours = []
        for h in aqi_hours:
            p = getattr(h, "pollutants", None)
            def _metric(attr):
                m = getattr(p, attr, None) if p else None
                if m is None:
                    return None
                return {"value": m.value, "unit": m.unit}
            ai = getattr(h, "aqi_info", None)
            serialized_hours.append({
                "timestamp": h.timestamp.isoformat() if hasattr(h.timestamp, "isoformat") else str(h.timestamp),
                "pm25": _metric("pm25"),
                "pm10": _metric("pm10"),
                "no2": _metric("no2"),
                "co": _metric("co"),
                "so2": _metric("so2"),
                "o3": _metric("o3"),
                "aqi_info": {
                    "aqi": ai.aqi if ai else None,
                    "pollutant": ai.pollutant if ai else None,
                    "category": ai.category if ai else "Unknown",
                    "scale": ai.scale if ai else "WHO",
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
            "aqi_info": {
                "aqi": aqi_info.aqi,
                "pollutant": aqi_info.pollutant,
                "category": aqi_info.category,
                "scale": aqi_info.scale,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch air quality data: {str(e)}",
        )
