"""
Recommendations API endpoint for WinterSafe AI.

GET /api/v1/recommendations?city=<city_name>&activity=<profile>

Returns top available clear air window recommendations with timestamps
and reasons explaining why certain hours score better than others.
"""

from datetime import datetime, timezone
from fastapi import APIRouter, Query, HTTPException, Request

from ...services.geocoding import search_city
from ...services.air_quality import fetch_air_quality
from ...services.weather import fetch_weather_forecast
from ...services.recommendation_engine import (
    calculate_hourly_suitability_score,
    generate_recommendation_windows,
    normalise_pollutant_risk,
    normalise_weather_discomfort,
    PM25_GUIDELINE_24h,
    PM10_GUIDELINE_24h,
    NO2_GUIDELINE_24h,
    CO_GUIDELINE_8h,
    SO2_GUIDELINE_24h,
    O3_GUIDELINE_8h,
)

router = APIRouter(tags=["recommendations"])


@router.get("/recommendations", tags=["recommendations"])
async def get_recommendations(
    request: Request,
    city: str = Query(..., description="City name to fetch recommendations for"),
    activity: str = Query(
        "general",
        description="Activity profile: walking, jogging, cycling, general",
    ),
) -> dict:
    """
    Return top available clear air window recommendations for a city and activity.
    """
    try:
        geocode_result = await search_city(city_name=city)

        if not geocode_result.results:
            raise HTTPException(
                status_code=404,
                detail=f"City '{city}' not found in Open-Meteo Geocoding API",
            )

        location = geocode_result.results[0]
        latitude = float(location.latitude)
        longitude = float(location.longitude)

        aqi_hours = await fetch_air_quality(latitude=latitude, longitude=longitude)
        weather_hours = await fetch_weather_forecast(latitude=latitude, longitude=longitude)

        weather_by_time = {
            h.timestamp.isoformat() if hasattr(h.timestamp, "isoformat") else str(h.timestamp): h
            for h in weather_hours
        }

        scored_hours = []
        for aq_hour in aqi_hours:
            ts_key = (
                aq_hour.timestamp.isoformat()
                if hasattr(aq_hour.timestamp, "isoformat")
                else str(aq_hour.timestamp)
            )
            wx_hour = weather_by_time.get(ts_key)

            pollutant_scores = []
            pollutants = getattr(aq_hour, "pollutants", None)
            if pollutants:
                for attr, guideline, label in [
                    ("pm25", PM25_GUIDELINE_24h, "pm25"),
                    ("pm10", PM10_GUIDELINE_24h, "pm10"),
                    ("no2", NO2_GUIDELINE_24h, "no2"),
                    ("co", CO_GUIDELINE_8h, "co"),
                    ("so2", SO2_GUIDELINE_24h, "so2"),
                    ("o3", O3_GUIDELINE_8h, "o3"),
                ]:
                    metric = getattr(pollutants, attr, None)
                    val = metric.value if metric is not None else None
                    score, category = normalise_pollutant_risk(val, guideline, label)
                    if score is not None:
                        from ...Models.responses import PollutantRiskScore
                        pollutant_scores.append(
                            PollutantRiskScore(
                                pollutant=label,
                                value=val,
                                unit=getattr(metric, "unit", "µg/m³"),
                                score=score,
                                threshold=guideline,
                                category=category,
                            )
                        )

            wx_discomfort = None
            if wx_hour is not None and getattr(wx_hour, "metrics", None) is not None:
                wx_discomfort = normalise_weather_discomfort(wx_hour.metrics)

            result = calculate_hourly_suitability_score(
                aqi_info=getattr(aq_hour, "aqi_info", None),
                pollutant_scores=pollutant_scores,
                weather_discomfort=wx_discomfort,
                activity=activity,
            )

            scored_hours.append(
                {
                    "timestamp": ts_key,
                    "suitability_score": result.get("suitability_score", 0.0),
                    "reasons": result.get("reasons", []),
                    "tier": result.get("tier", "unknown"),
                }
            )

        windows = generate_recommendation_windows(
            hourly_data=scored_hours,
            activity=activity,
            min_score=0.0,
        )

        serialized_windows = []
        for idx, w in enumerate(windows, start=1):
            if hasattr(w, "to_dict"):
                item = w.to_dict()
            elif hasattr(w, "model_dump"):
                item = w.model_dump()
            else:
                item = {
                    "rank": idx,
                    "start_time": getattr(w, "start_time", ""),
                    "end_time": getattr(w, "end_time", ""),
                    "score": getattr(w, "score", 0.0),
                    "reasons": getattr(w, "reasons", []),
                }
            serialized_windows.append(item)

        return {
            "meta": {
                "source": "Open-Meteo",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            "location": location.name,
            "activity": activity,
            "recommendation_windows": serialized_windows,
            "disclaimer": (
                "Scores are comparative planning aids, not health or medical safety guarantees."
            ),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate recommendations: {str(e)}",
        )
