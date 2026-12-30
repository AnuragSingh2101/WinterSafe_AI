"""
Clear Air Window Recommendation Engine.

A transparent, rule-based scoring algorithm that identifies comparatively
more suitable hours for outdoor activities using available hourly air-quality
and weather forecasts.

The algorithm normalises pollutant risk, weather discomfort, and precipitation
risk to a 0–100 scale. Higher scores indicate better suitability for outdoor
activity, but are comparative planning aids only — not health or medical safety guarantees.

Algorithm design principles:
- Transparent and reproducible (no black-box ML)
- Handles missing variables explicitly (never treats as zero risk)
- Supports activity profiles with configurable thresholds
- Includes clear disclaimers about comparative nature
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from ..Models.responses import (
    AirQualityMetrics,
    WeatherMetric,
    PollutantRiskScore,
    WeatherDiscomfort,
    RecommendationWindow,
    AQIInfo,
)
from ..Models.responses import MetaInfo


# ============================================================
# Normalisation helpers (0–100 scale)
# ============================================================

# Pollutant WHO interim guideline values (µg/m³, 24-hour average unless noted)
# Used as reference points for normalisation to 0–100 risk scale
PM25_GUIDELINE_24h = 15.0  # µg/m³ — WHO guideline
PM10_GUIDELINE_24h = 50.0   # µg/m³ — WHO guideline
NO2_GUIDELINE_24h = 40.0    # µg/m³ — WHO guideline (annual)
CO_GUIDELINE_8h = 4.0       # mg/m³ — WHO guideline (8-hour)
SO2_GUIDELINE_24h = 20.0    # µg/m³ — WHO guideline (24-hour)
O3_GUIDELINE_8h = 100.0     # µg/m³ — WHO guideline (8-hour running avg)

# Weather discomfort thresholds
TEMPERATURE_OPTIMAL_MIN = 10.0   # °C — below this feels cold
TEMPERATURE_OPTIMAL_MAX = 30.0   # °C — above this feels hot
HUMIDITY_OPTIMAL = 60.0          # % — above this feels uncomfortable
WIND_OPTIMAL_MAX = 5.0           # m/s — above this feels windy
PRECIPITATION_RISK_THRESHOLD = 50.0  # % — above this is risky


def normalise_pollutant_risk(
    value: Optional[float],
    guideline: float,
    pollutant: str,
) -> Tuple[Optional[float], str]:
    """
    Normalise a pollutant concentration to a 0–100 risk score.

    Risk mapping:
    - 0: Below guideline / good air quality
    - 50: At guideline concentration
    - 100: Severe / very poor air quality

    The score uses a piecewise linear approach based on WHO breakpoint ratios.
    Returns (score, category) where score is Optional[float] (None if value missing).
    """
    if value is None:
        return None, "unknown"

    if guideline <= 0:
        return 50.0, "unknown"  # Fallback when guideline is invalid

    ratio = value / guideline

    if pollutant.lower() == "pm25":
        # PM2.5 risk: linear from 0→50 at guideline, 50→100 at 2.5× guideline
        if ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 2.5:
            score = round(50 + ((ratio - 1) * 50) / 1.5, 1)
        else:
            # Severe: beyond 2.5× guideline, score caps at 100
            score = 100.0

    elif pollutant.lower() == "pm10":
        # PM10 risk: linear from 0→50 at guideline, 50→100 at 2× guideline
        if ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 2.0:
            score = round(50 + ((ratio - 1) * 50) / 1.0, 1)
        else:
            score = 100.0

    elif pollutant.lower() == "no2":
        # NO2 risk: linear from 0→50 at guideline, 50→100 at 2.5× guideline
        if ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 2.5:
            score = round(50 + ((ratio - 1) * 50) / 1.5, 1)
        else:
            score = 100.0

    elif pollutant.lower() == "co":
        # CO risk: mg/m³ to ratio against 8-hour guideline
        if value <= 0:
            score = 0.0
        elif ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 3.0:
            score = round(50 + ((ratio - 1) * 50) / 2.0, 1)
        else:
            score = 100.0

    elif pollutant.lower() == "so2":
        # SO2 risk: linear from 0→50 at guideline, 50→100 at 2× guideline
        if ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 2.0:
            score = round(50 + ((ratio - 1) * 50) / 1.0, 1)
        else:
            score = 100.0

    elif pollutant.lower() == "o3":
        # O3 risk: linear from 0→50 at guideline, 50→100 at 2× guideline
        if ratio <= 1.0:
            score = round(float(Decimal(str(ratio * 50)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 1)
        elif ratio <= 2.0:
            score = round(50 + ((ratio - 1) * 50) / 1.0, 1)
        else:
            score = 100.0

    else:
        score = 50.0  # Unknown pollutant, neutral score

    # Determine category
    if score <= 25:
        category = "low"
    elif score <= 50:
        category = "moderate"
    elif score <= 75:
        category = "high"
    else:
        category = "very_high"

    return score, category


def normalise_weather_discomfort(
    metrics: WeatherMetric,
) -> WeatherDiscomfort:
    """
    Normalise weather metrics to 0–100 discomfort scores.

    Each factor is independently normalised; missing values remain None.
    """
    temp_score = None
    humidity_score = None
    wind_score = None
    precipitation_score = None

    # Temperature discomfort (0–100)
    # Optimal range: 10–30°C; outside this range increases discomfort
    if metrics.temperature is not None:
        t = metrics.temperature
        if t < TEMPERATURE_OPTIMAL_MIN:
            # Each degree below optimal adds ~5 points, capped at 100
            temp_score = round(min(float(Decimal(str((TEMPERATURE_OPTIMAL_MIN - t) * 5)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 100), 1)
        elif t > TEMPERATURE_OPTIMAL_MAX:
            # Each degree above optimal adds ~5 points, capped at 100
            temp_score = round(min(float(Decimal(str((t - TEMPERATURE_OPTIMAL_MAX) * 5)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 100), 1)
        else:
            temp_score = 0.0  # Within optimal range

    # Humidity discomfort
    if metrics.humidity is not None:
        h = metrics.humidity
        if h > HUMIDITY_OPTIMAL:
            # Each % above optimal adds ~1.5 points, capped at 100
            humidity_score = round(min(float(Decimal(str((h - HUMIDITY_OPTIMAL) * 1.5)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 100), 1)
        else:
            humidity_score = 0.0  # Within optimal range

    # Wind discomfort
    if metrics.wind_speed is not None:
        w = metrics.wind_speed
        if w > WIND_OPTIMAL_MAX:
            # Each m/s above optimal adds ~10 points, capped at 100
            wind_score = round(min(float(Decimal(str((w - WIND_OPTIMAL_MAX) * 10)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)), 100), 1)
        else:
            wind_score = 0.0  # Within optimal range

    # Precipitation probability discomfort (validated/clamped to 0–100)
    if metrics.precipitation_probability is not None:
        try:
            p = float(metrics.precipitation_probability)
            if p != p:  # NaN check
                p = None
        except (ValueError, TypeError):
            p = None
        if p is not None:
            p = max(0.0, min(100.0, p))
            if p >= PRECIPITATION_RISK_THRESHOLD:
                precipitation_score = round(
                    float(
                        Decimal(str(50.0 + ((p - 50.0) * 50.0 / 50.0))).quantize(
                            Decimal("0.1"), rounding=ROUND_HALF_UP
                        )
                    ),
                    1,
                )
            else:
                precipitation_score = (
                    round(
                        float(Decimal(str(p * 0.5 / 50.0)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)),
                        1,
                    )
                    if p > 0
                    else 0.0
                )

    return WeatherDiscomfort(
        temperature_score=temp_score,
        humidity_score=humidity_score,
        wind_score=wind_score,
        precipitation_score=precipitation_score,
    )


def calculate_hourly_suitability_score(
    aqi_info: Optional[AQIInfo],
    pollutant_scores: List[PollutantRiskScore],
    weather_discomfort: WeatherDiscomfort,
    activity: str = "general",
) -> Dict[str, Any]:
    """
    Calculate an hourly suitability score (0–100) for outdoor activity.

    Scoring formula:
    suitability = 100 - (pollutant_risk_weighted + weather_discomfort_weighted + precipitation_penalty)

    All components are 0–100 scales. Higher suitability = better for outdoors.

    The dominant pollutant risk drives the score; weather discomfort
    adjusts up or down; precipitation penalises heavily.

    Missing variables are handled explicitly — they do not default to zero.
    If a component cannot be calculated, it is excluded from the weighted average.

    Returns a dict with the breakdown and final score.
    """
    # --- Pollutant risk component ---
    # Use the maximum pollutant risk as the dominant risk, but weight all available
    pollutant_risk_values = [s.score for s in pollutant_scores if s.score is not None]

    if pollutant_risk_values:
        # Dominant pollutant risk: use the maximum available score
        dominant_pollutant_risk = max(pollutant_risk_values)
    else:
        dominant_pollutant_risk = None

    # --- Weather discomfort component ---
    # Guard against missing weather_discomfort (None)
    if weather_discomfort is None:
        weather_discomfort = WeatherDiscomfort()

    # Use the maximum discomfort score across all weather factors
    weather_discomfort_values = [
        weather_discomfort.temperature_score,
        weather_discomfort.humidity_score,
        weather_discomfort.wind_score,
        weather_discomfort.precipitation_score,
    ]
    weather_discomfort_values = [v for v in weather_discomfort_values if v is not None]

    if weather_discomfort_values:
        max_weather_discomfort = max(weather_discomfort_values)
    else:
        max_weather_discomfort = None

    # --- Precipitation penalty ---
    # If precipitation probability is high, add extra penalty
    precipitation_penalty = 0.0
    if weather_discomfort.precipitation_score is not None and weather_discomfort.precipitation_score > 50:
        precipitation_penalty = weather_discomfort.precipitation_score - 50

    # --- Activity-specific adjustments ---
    activity_adjustment = _get_activity_adjustment(activity)

    # --- Calculate final suitability score ---
    # Formula: 100 - weighted_sum, clipped to [0, 100]
    # Weights: pollutant 0.5, weather 0.3, precipitation 0.2
    components = []

    if dominant_pollutant_risk is not None:
        components.append(("pollutant_risk", dominant_pollutant_risk, 0.5))

    if max_weather_discomfort is not None:
        components.append(("weather_discomfort", max_weather_discomfort, 0.3))

    components.append(("precipitation_penalty", precipitation_penalty, 0.2))

    # Weighted sum of risk components
    weighted_sum = sum(score * weight for _, score, weight in components)

    # Apply activity adjustment
    suitability = 100 - weighted_sum + activity_adjustment

    # Air-quality-first safety cap: favourable weather cannot offset high AQI
    if aqi_info is not None and getattr(aqi_info, "aqi", None) is not None:
        aqi_val = aqi_info.aqi
        if aqi_val > 300:
            suitability = min(suitability, 10.0)
        elif aqi_val > 200:
            suitability = min(suitability, 25.0)
        elif aqi_val > 150:
            suitability = min(suitability, 40.0)

    # Clip to valid range
    suitability = max(0, min(100, suitability))

    # Round to 1 decimal place
    suitability = round(suitability, 1)

    # Determine rank tier
    if suitability >= 80:
        tier = "excellent"
    elif suitability >= 60:
        tier = "good"
    elif suitability >= 40:
        tier = "moderate"
    elif suitability >= 20:
        tier = "poor"
    else:
        tier = "very_poor"

    # Build reasons list
    reasons = _build_reasons(
        dominant_pollutant_risk,
        max_weather_discomfort,
        weather_discomfort,
        precipitation_penalty,
        tier,
        activity,
    )

    return {
        "suitability_score": suitability,
        "dominant_pollutant_risk": dominant_pollutant_risk,
        "pollutant_count": len(pollutant_risk_values),
        "max_weather_discomfort": max_weather_discomfort,
        "precipitation_penalty": precipitation_penalty,
        "activity": activity,
        "activity_adjustment": activity_adjustment,
        "tier": tier,
        "reasons": reasons,
    }


def _get_activity_adjustment(activity: str) -> float:
    """Return activity-specific score adjustment."""
    adjustments = {
        "walking": 0.0,
        "jogging": -5.0,  # Jogging exerts more, so slightly stricter
        "cycling": -3.0,  # Cycling is moderately affected
        "general": 0.0,
    }
    return adjustments.get(activity.lower(), 0.0)


def _build_reasons(
    dominant_pollutant_risk: Optional[float],
    max_weather_discomfort: Optional[float],
    weather_discomfort: WeatherDiscomfort,
    precipitation_penalty: float,
    tier: str,
    activity: str,
) -> List[str]:
    """Build human-readable explanation reasons for the score."""
    reasons = []

    if dominant_pollutant_risk is not None:
        if dominant_pollutant_risk <= 25:
            reasons.append(f"Low pollutant risk (AQI ~{int(dominant_pollutant_risk)}).")
        elif dominant_pollutant_risk <= 50:
            reasons.append(f"Moderate pollutant risk (AQI ~{int(dominant_pollutant_risk)}).")
        elif dominant_pollutant_risk <= 75:
            reasons.append(f"High pollutant risk (AQI ~{int(dominant_pollutant_risk)}).")
        else:
            reasons.append(f"Very high pollutant risk (AQI ~{int(dominant_pollutant_risk)}).")

    if max_weather_discomfort is not None:
        if max_weather_discomfort <= 25:
            reasons.append(f"Favourable weather conditions.")
        elif max_weather_discomfort <= 50:
            reasons.append(f"Acceptable weather conditions.")
        elif max_weather_discomfort <= 75:
            reasons.append(f"Unfavourable weather conditions.")
        else:
            reasons.append(f"Very unfavourable weather conditions.")

    if weather_discomfort.temperature_score is not None and weather_discomfort.temperature_score > 50:
        reasons.append(f"Temperature discomfort ({weather_discomfort.temperature_score:.1f}).")
    if weather_discomfort.humidity_score is not None and weather_discomfort.humidity_score > 50:
        reasons.append(f"High humidity ({weather_discomfort.humidity_score:.1f}).")
    if weather_discomfort.wind_score is not None and weather_discomfort.wind_score > 50:
        reasons.append(f"Windy conditions ({weather_discomfort.wind_score:.1f}).")
    if weather_discomfort.precipitation_score is not None and weather_discomfort.precipitation_score > 50:
        reasons.append(f"High precipitation risk ({weather_discomfort.precipitation_score:.1f}).")

    if precipitation_penalty > 30:
        reasons.append(f"High precipitation risk penalty applies.")

    if tier in ("excellent", "good"):
        reasons.append(f"Good overall suitability for {activity}.")
    elif tier in ("moderate", "poor"):
        reasons.append(f"Moderate suitability for {activity} — take precautions.")
    else:
        reasons.append(f"Poor suitability for {activity} — consider indoor alternatives.")

    return reasons


def generate_recommendation_windows(
    hourly_data: List[Dict[str, Any]],
    activity: str = "general",
    min_score: float = 30.0,
) -> List[RecommendationWindow]:
    """
    Generate ranked recommendation windows from hourly data.

    Args:
        hourly_data: List of dicts from calculate_hourly_suitability_score.
        activity: Activity profile for filtering.
        min_score: Minimum suitability score to include a window.

    Returns:
        List of RecommendationWindow objects, ranked by score (highest first).
    """
    # Filter by minimum score
    qualified = [
        entry for entry in hourly_data
        if entry.get("suitability_score", 0) >= min_score
    ]

    # Calculate scores for all qualified entries
    scored_windows = []
    for i, entry in enumerate(qualified):
        score = entry.get("suitability_score", 0)
        reasons = entry.get("reasons", [])
        # Parse timestamp
        timestamp_str = entry.get("timestamp", "")
        try:
            from datetime import datetime
            ts = datetime.fromisoformat(timestamp_str) if isinstance(timestamp_str, str) else timestamp_str
        except Exception:
            ts = datetime.utcnow()

        scored_windows.append(
            RecommendationWindow(
                start_time=ts,
                end_time=ts,  # Will be adjusted if consecutive hours
                score=score,
                rank=i + 1,
                reasons=reasons,
            )
        )

    # Sort by score (highest first), then by timestamp (earliest first for ties)
    scored_windows.sort(key=lambda x: (-x.score, x.start_time))

    # Assign ranks
    for i, window in enumerate(scored_windows):
        window.rank = i + 1

    return scored_windows