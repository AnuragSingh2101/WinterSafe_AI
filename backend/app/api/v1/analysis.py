"""
Analysis API endpoint for WinterSafe AI.

GET /api/v1/analysis?city=<city_name>

Combines air quality and weather data, calculates hourly suitability scores,
and generates clear air window recommendations.

Query parameters:
- city: City name (required)
- activity: Activity profile (walking, jogging, cycling, general) — default: general
"""

from fastapi import APIRouter, Query, HTTPException, Request
from ...services.geocoding import search_city
from ...services.air_quality import fetch_air_quality, _calculate_aqi_info
from ...services.weather import fetch_weather_forecast
from ...services.recommendation_engine import (
    calculate_hourly_suitability_score,
    generate_recommendation_windows,
    normalise_pollutant_risk,
    normalise_weather_discomfort,
    PollutantRiskScore,
    WeatherDiscomfort,
    AQIInfo,
)
from ...Models.responses import (
    AnalysisResponse,
    HourlyAirQuality,
    HourlyWeather,
    MetaInfo,
    RecommendationWindow,
    PollutantRiskScore as PRS,
    WeatherDiscomfort as WD,
    AQIInfo as AI,
)
from typing import List, Dict, Any, Optional
from datetime import datetime

router = APIRouter(tags=["analysis"])


@router.get("/analysis", tags=["analysis"])
async def get_analysis(
    request: Request,
    city: str = Query(..., description="City name to analyze"),
    activity: str = Query("general", description="Activity profile: walking, jogging, cycling, general"),
) -> dict:
    """
    Get combined analysis with air quality, weather, and recommendations.

    Fetches both air quality and weather data from Open-Meteo, aligns them
    by timestamp, calculates hourly suitability scores, and returns
    ranked clear air window recommendations.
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

        # Step 2: Fetch air quality and weather data concurrently
        aqi_task = fetch_air_quality(latitude=float(latitude), longitude=float(longitude))
        weather_task = fetch_weather_forecast(latitude=float(latitude), longitude=float(longitude))

        aqi_hours = await aqi_task
        weather_hours = await weather_task

        # Step 3: Align data by timestamp
        # Build lookup maps from both datasets
        aqi_by_timestamp = {}
        for hour in aqi_hours:
            ts_key = hour.timestamp.isoformat()
            aqi_by_timestamp[ts_key] = hour

        weather_by_timestamp = {}
        for hour in weather_hours:
            ts_key = hour.timestamp.isoformat()
            weather_by_timestamp[ts_key] = hour

        # Find common timestamps (intersection)
        common_timestamps = sorted(
            set(aqi_by_timestamp.keys()) & set(weather_by_timestamp.keys())
        )

        if not common_timestamps:
            raise HTTPException(
                status_code=500,
                detail="No overlapping timestamps between air quality and weather data",
            )

        # Step 4: Calculate hourly suitability scores
        hourly_scores = []
        recommendation_entries = []

        for ts in common_timestamps:
            aqi_hour = aqi_by_timestamp[ts]
            weather_hour = weather_by_timestamp[ts]

            # Build pollutant risk scores
            pollutants = aqi_hour.pollutants
            pollutant_scores = []

            if pollutants.pm25 is not None and pollutants.pm25.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.pm25.value,
                    guideline=15.0,
                    pollutant="pm25",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="pm2_5",
                        value=pollutants.pm25.value,
                        unit="µg/m³",
                        score=score,
                        category=category,
                    )
                )

            if pollutants.pm10 is not None and pollutants.pm10.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.pm10.value,
                    guideline=50.0,
                    pollutant="pm10",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="pm10",
                        value=pollutants.pm10.value,
                        unit="µg/m³",
                        score=score,
                        category=category,
                    )
                )

            if pollutants.no2 is not None and pollutants.no2.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.no2.value,
                    guideline=40.0,
                    pollutant="no2",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="no2",
                        value=pollutants.no2.value,
                        unit="µg/m³",
                        score=score,
                        category=category,
                    )
                )

            if pollutants.co is not None and pollutants.co.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.co.value,
                    guideline=4.0,
                    pollutant="co",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="co",
                        value=pollutants.co.value,
                        unit="mg/m³",
                        score=score,
                        category=category,
                    )
                )

            if pollutants.so2 is not None and pollutants.so2.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.so2.value,
                    guideline=20.0,
                    pollutant="so2",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="so2",
                        value=pollutants.so2.value,
                        unit="µg/m³",
                        score=score,
                        category=category,
                    )
                )

            if pollutants.o3 is not None and pollutants.o3.value is not None:
                score, category = normalise_pollutant_risk(
                    value=pollutants.o3.value,
                    guideline=100.0,
                    pollutant="o3",
                )
                pollutant_scores.append(
                    PRS(
                        pollutant="o3",
                        value=pollutants.o3.value,
                        unit="µg/m³",
                        score=score,
                        category=category,
                    )
                )

            # Normalise weather discomfort
            weather_metrics = weather_hour.metrics
            weather_discomfort = normalise_weather_discomfort(weather_metrics)

            # Calculate AQI info
            aqi_info = _build_aqi_info_from_pollutants(
                pm25=pollutants.pm25.value if pollutants.pm25 and pollutants.pm25.value else None,
                pm10=pollutants.pm10.value if pollutants.pm10 and pollutants.pm10.value else None,
                no2=pollutants.no2.value if pollutants.no2 and pollutants.no2.value else None,
                co=pollutants.co.value if pollutants.co and pollutants.co.value else None,
                so2=pollutants.so2.value if pollutants.so2 and pollutants.so2.value else None,
                o3=pollutants.o3.value if pollutants.o3 and pollutants.o3.value else None,
            )

            # Calculate suitability score
            suitability = calculate_hourly_suitability_score(
                aqi_info=aqi_info,
                pollutant_scores=pollutant_scores,
                weather_discomfort=weather_discomfort,
                activity=activity,
            )

            hourly_scores.append(
                {
                    "timestamp": ts,
                    "suitability_score": suitability.get("suitability_score", 0),
                    "dominant_pollutant_risk": suitability.get("dominant_pollutant_risk"),
                    "pollutant_count": suitability.get("pollutant_count", 0),
                    "max_weather_discomfort": suitability.get("max_weather_discomfort"),
                    "precipitation_penalty": suitability.get("precipitation_penalty", 0),
                    "activity": activity,
                }
            )

            # Build recommendation entry
            reasons = suitability.get("reasons", [])
            recommendation_entries.append(
                {
                    "timestamp": ts,
                    "suitability_score": suitability.get("suitability_score", 0),
                    "reasons": reasons,
                    "tier": suitability.get("tier", "unknown"),
                }
            )

        # Step 5: Generate ranked recommendation windows
        windows = generate_recommendation_windows(
            hourly_data=recommendation_entries,
            activity=activity,
        )

        meta = MetaInfo(
            source="WinterSafe AI Analysis Engine",
            timestamp=datetime.utcnow(),
        )

        return {
            "location_name": location_name,
            "latitude": latitude,
            "longitude": longitude,
            "hourly_scores": hourly_scores,
            "recommendation_windows": [
                {
                    "rank": window.rank,
                    "score": window.score,
                    "start_time": window.start_time.isoformat(),
                    "end_time": window.end_time.isoformat(),
                    "reasons": window.reasons,
                }
                for window in windows
            ],
            "meta": {
                "source": meta.source,
                "timestamp": meta.timestamp.isoformat(),
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate analysis: {str(e)}",
        )


def _build_aqi_info_from_pollutants(
    pm25: Optional[float],
    pm10: Optional[float],
    no2: Optional[float],
    co: Optional[float],
    so2: Optional[float],
    o3: Optional[float],
) -> Optional[AQIInfo]:
    """Delegate AQI calculation to the shared air_quality service implementation."""
    return _calculate_aqi_info(
        pm25_value=pm25,
        pm10_value=pm10,
        no2_value=no2,
        co_value=co,
        so2_value=so2,
        o3_value=o3,
    )