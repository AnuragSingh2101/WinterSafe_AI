"""
Open-Meteo Air Quality API integration.

Fetches hourly air quality data including PM2.5, PM10, NO2, CO, SO2, O3
and available AQI variables for a given latitude and longitude.

Source: https://open-meteo.com/en/docs/air-quality-api
"""

import httpx
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from ..config import OPENMETEO_BASE_URL, OPENMETEO_DEFAULT_TIMEOUT, AIR_QUALITY_VARIABLES
from ..middleware.error_handler import ExternalAPIError, TimeoutError
from ..Models.responses import (
    PollutantConcentration,
    AirQualityMetrics,
    HourlyAirQuality,
    AQIInfo,
    MetaInfo,
)


# Open-Meteo air quality endpoint
AQ_ENDPOINT = "/forecast"

# Default forecast hours
DEFAULT_FORECAST_HOURS = 48


async def fetch_air_quality(
    latitude: float,
    longitude: float,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
    timezone: str = "Asia/Kolkata",
) -> List[HourlyAirQuality]:
    """
    Fetch hourly air quality data from Open-Meteo for a given location.

    Args:
        latitude: Location latitude.
        longitude: Location longitude.
        forecast_hours: Number of hourly forecast hours to retrieve.
        timezone: IANA timezone string (e.g. "Asia/Kolkata").

    Returns:
        List of HourlyAirQuality objects aligned by timestamp.

    Raises:
        ExternalAPIError: If the air quality request fails.
        TimeoutError: If the request times out.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,us_aqi",
        "timezone": timezone,
        "forecast_days": 5,
    }

    async with httpx.AsyncClient(timeout=OPENMETEO_DEFAULT_TIMEOUT) as client:
        try:
            response = await client.get(
                "https://air-quality-api.open-meteo.com/v1/air-quality",
                params=params,
            )
            response.raise_for_status()
            data = response.json()

            hourly_data = _parse_air_quality_response(data, timezone)

            return hourly_data

        except httpx.TimeoutException:
            raise TimeoutError("Open-Meteo Air Quality API", OPENMETEO_DEFAULT_TIMEOUT)
        except httpx.HTTPStatusError as e:
            raise ExternalAPIError("Open-Meteo Air Quality API", str(e))
        except Exception as e:
            raise ExternalAPIError("Open-Meteo Air Quality API", str(e))


def _parse_air_quality_response(
    data: dict, timezone_str: str
) -> List[HourlyAirQuality]:
    """Parse the Open-Meteo air quality API response into structured objects."""
    hourly = data.get("hourly", {})

    times = hourly.get("time", [])
    pm25_values = hourly.get("pm2_5", [])
    pm10_values = hourly.get("pm10", [])
    no2_values = hourly.get("nitrogen_dioxide", [])
    co_values = hourly.get("carbon_monoxide", [])
    so2_values = hourly.get("sulphur_dioxide", [])
    o3_values = hourly.get("ozone", [])
    us_aqi_values = hourly.get("us_aqi", [])

    # Remove NaN/missing values and align by index
    hourly_data = []

    for i, timestamp_str in enumerate(times):
        # Parse the timestamp and convert to datetime
        # Open-Meteo returns ISO format timestamps
        try:
            parsed = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            ts = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
        except (ValueError, TypeError):
            continue

        # Build pollutant concentrations — never invent missing values
        pm25 = (
            PollutantConcentration(
                value=float(pm25_values[i]) if i < len(pm25_values) and pm25_values[i] is not None else None,
                unit="µg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(pm25_values)
            else None
        )

        pm10 = (
            PollutantConcentration(
                value=float(pm10_values[i]) if i < len(pm10_values) and pm10_values[i] is not None else None,
                unit="µg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(pm10_values)
            else None
        )

        no2 = (
            PollutantConcentration(
                value=float(no2_values[i]) if i < len(no2_values) and no2_values[i] is not None else None,
                unit="µg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(no2_values)
            else None
        )

        co = (
            PollutantConcentration(
                value=float(co_values[i]) if i < len(co_values) and co_values[i] is not None else None,
                unit="mg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(co_values)
            else None
        )

        so2 = (
            PollutantConcentration(
                value=float(so2_values[i]) if i < len(so2_values) and so2_values[i] is not None else None,
                unit="µg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(so2_values)
            else None
        )

        o3 = (
            PollutantConcentration(
                value=float(o3_values[i]) if i < len(o3_values) and o3_values[i] is not None else None,
                unit="µg/m³",
                timestamp=ts,
                description="forecast",
            )
            if i < len(o3_values)
            else None
        )

        # Prefer provider-supplied Open-Meteo US AQI when available (never fabricate missing values)
        provider_us_aqi = None
        if i < len(us_aqi_values) and us_aqi_values[i] is not None:
            try:
                provider_us_aqi = int(round(float(us_aqi_values[i])))
            except (ValueError, TypeError):
                provider_us_aqi = None

        if provider_us_aqi is not None:
            category, subcategory = _us_aqi_category(provider_us_aqi)
            aqi_info = AQIInfo(
                aqi=provider_us_aqi,
                pollutant="us_aqi",
                category=category,
                subcategory=subcategory,
                scale="US AQI",
            )
        else:
            aqi_info = _calculate_aqi_info(
                pm25_value=pm25.value if pm25 else None,
                pm10_value=pm10.value if pm10 else None,
                no2_value=no2.value if no2 else None,
                co_value=co.value if co else None,
                so2_value=so2.value if so2 else None,
                o3_value=o3.value if o3 else None,
            )

        # Build metrics object — only include pollutants with actual values
        pollutants = AirQualityMetrics(
            pm25=pm25,
            pm10=pm10,
            no2=no2,
            co=co,
            so2=so2,
            o3=o3,
        )

        hourly_data.append(
            HourlyAirQuality(
                timestamp=ts,
                pollutants=pollutants,
                aqi_info=aqi_info,
            )
        )

    return hourly_data


def _calculate_aqi_info(
    pm25_value: Optional[float],
    pm10_value: Optional[float],
    no2_value: Optional[float],
    co_value: Optional[float],
    so2_value: Optional[float],
    o3_value: Optional[float],
) -> Optional[AQIInfo]:
    """
    Calculate approximate AQI information from pollutant concentrations.

    Uses WHO approximate breakpoints. Never inverts to produce an official
    Indian CPCB AQI — the scale is identified as "WHO" or "open-meteo".
    """
    # Only calculate AQI if we have at least one pollutant value
    has_data = any(v is not None for v in [pm25_value, pm10_value, no2_value, co_value, so2_value, o3_value])

    if not has_data:
        return None

    # Find the pollutant with the highest relative contribution to AQI
    # Use a simple approach: calculate approximate AQI for each available pollutant
    best_aqi = 0
    best_pollutant = ""
    best_scale = "WHO"

    # PM2.5 AQI calculation (WHO approximate)
    if pm25_value is not None:
        aqi = _pm25_to_aqi(pm25_value)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "pm2_5"

    # PM10 AQI calculation
    if pm10_value is not None:
        aqi = _pm10_to_aqi(pm10_value)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "pm10"

    # NO2 AQI calculation
    if no2_value is not None:
        aqi = _no2_to_aqi(no2_value)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "no2"

    # CO AQI calculation (µg/m³ → ppb conversion for comparison)
    if co_value is not None:
        # CO in mg/m³ → ppb: 1 mg/m³ CO ≈ 1.146 ppb at STP
        co_ppb = co_value * 1146  # co_value is in mg/m³
        aqi = _co_ppb_to_aqi(co_ppb)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "co"

    # SO2 AQI calculation
    if so2_value is not None:
        aqi = _so2_to_aqi(so2_value)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "so2"

    # O3 AQI calculation
    if o3_value is not None:
        aqi = _o3_to_aqi(o3_value)
        if aqi > best_aqi:
            best_aqi = aqi
            best_pollutant = "o3"

    # Determine category
    category, subcategory = _aqi_category(best_aqi)

    return AQIInfo(
        aqi=best_aqi if best_aqi > 0 else None,
        pollutant=best_pollutant,
        category=category,
        subcategory=subcategory,
        scale="WHO",
    )


def _pm25_to_aqi(µg_m3: float) -> int:
    """Convert PM2.5 concentration (µg/m³) to approximate AQI (WHO)."""
    if µg_m3 <= 12.0:
        return int(round(µg_m3 * 50 / 12.0))
    elif µg_m3 <= 35.4:
        return int(round(100 + (µg_m3 - 12.0) * 50 / 23.4))
    elif µg_m3 <= 55.4:
        return int(round(200 + (µg_m3 - 35.4) * 100 / 20.0))
    elif µg_m3 <= 150.4:
        return int(round(300 + (µg_m3 - 55.4) * 100 / 95.0))
    elif µg_m3 <= 250.4:
        return int(round(400 + (µg_m3 - 150.4) * 100 / 100.0))
    else:
        return int(round(500 + (µg_m3 - 250.4) * 100 / 150.0))


def _pm10_to_aqi(µg_m3: float) -> int:
    """Convert PM10 concentration (µg/m³) to approximate AQI (WHO)."""
    if µg_m3 <= 54.0:
        return int(round(µg_m3 * 50 / 54.0))
    elif µg_m3 <= 154.0:
        return int(round(100 + (µg_m3 - 54.0) * 50 / 100.0))
    elif µg_m3 <= 254.0:
        return int(round(200 + (µg_m3 - 154.0) * 100 / 100.0))
    elif µg_m3 <= 354.0:
        return int(round(300 + (µg_m3 - 254.0) * 100 / 100.0))
    elif µg_m3 <= 424.0:
        return int(round(400 + (µg_m3 - 354.0) * 100 / 70.0))
    else:
        return int(round(500 + (µg_m3 - 424.0) * 100 / 120.0))


def _no2_to_aqi(µg_m3: float) -> int:
    """Convert NO2 concentration (µg/m³) to approximate AQI (WHO)."""
    if µg_m3 <= 40.0:
        return int(round(µg_m3 * 50 / 40.0))
    elif µg_m3 <= 80.0:
        return int(round(100 + (µg_m3 - 40.0) * 50 / 40.0))
    elif µg_m3 <= 180.0:
        return int(round(200 + (µg_m3 - 80.0) * 100 / 100.0))
    elif µg_m3 <= 280.0:
        return int(round(300 + (µg_m3 - 180.0) * 100 / 100.0))
    elif µg_m3 <= 400.0:
        return int(round(400 + (µg_m3 - 280.0) * 100 / 120.0))
    else:
        return int(round(500 + (µg_m3 - 400.0) * 100 / 150.0))


def _co_ppb_to_aqi(ppb: float) -> int:
    """Convert CO concentration (ppb) to approximate AQI (WHO)."""
    if ppb <= 4.4:
        return int(round(ppb * 50 / 4.4))
    elif ppb <= 9.4:
        return int(round(100 + (ppb - 4.4) * 50 / 5.0))
    elif ppb <= 12.4:
        return int(round(200 + (ppb - 9.4) * 100 / 3.0))
    elif ppb <= 15.4:
        return int(round(300 + (ppb - 12.4) * 100 / 3.0))
    elif ppb <= 30.4:
        return int(round(400 + (ppb - 15.4) * 100 / 15.0))
    else:
        return int(round(500 + (ppb - 30.4) * 100 / 20.0))


def _so2_to_aqi(µg_m3: float) -> int:
    """Convert SO2 concentration (µg/m³) to approximate AQI (WHO)."""
    if µg_m3 <= 40.0:
        return int(round(µg_m3 * 50 / 40.0))
    elif µg_m3 <= 80.0:
        return int(round(100 + (µg_m3 - 40.0) * 50 / 40.0))
    elif µg_m3 <= 160.0:
        return int(round(200 + (µg_m3 - 80.0) * 100 / 80.0))
    elif µg_m3 <= 360.0:
        return int(round(300 + (µg_m3 - 160.0) * 100 / 200.0))
    elif µg_m3 <= 648.0:
        return int(round(400 + (µg_m3 - 360.0) * 100 / 288.0))
    else:
        return int(round(500 + (µg_m3 - 648.0) * 100 / 312.0))


def _o3_to_aqi(µg_m3: float) -> int:
    """Convert O3 concentration (µg/m³) to approximate AQI (WHO)."""
    if µg_m3 <= 50.0:
        return int(round(µg_m3 * 50 / 50.0))
    elif µg_m3 <= 100.0:
        return int(round(100 + (µg_m3 - 50.0) * 50 / 50.0))
    elif µg_m3 <= 160.0:
        return int(round(200 + (µg_m3 - 100.0) * 100 / 60.0))
    elif µg_m3 <= 240.0:
        return int(round(300 + (µg_m3 - 160.0) * 100 / 80.0))
    elif µg_m3 <= 320.0:
        return int(round(400 + (µg_m3 - 240.0) * 100 / 80.0))
    else:
        return int(round(500 + (µg_m3 - 320.0) * 100 / 80.0))


def _us_aqi_category(aqi: int) -> tuple:
    """Return (category, subcategory) for an Open-Meteo US AQI value."""
    if aqi <= 50:
        return "Good", "Air quality is satisfactory."
    elif aqi <= 100:
        return "Moderate", "Air quality is acceptable."
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups", "Sensitive groups may experience effects."
    elif aqi <= 200:
        return "Unhealthy", "Everyone may begin to experience health effects."
    elif aqi <= 300:
        return "Very Unhealthy", "Health alert: elevated risk for everyone."
    else:
        return "Hazardous", "Emergency conditions: avoid outdoor exertion."


def _aqi_category(aqi: int) -> tuple:
    """Return (category, subcategory) for an AQI value using WHO breakpoints."""
    if aqi <= 50:
        return "Good", "Air quality is satisfactory."
    elif aqi <= 100:
        return "Satisfactory", "Air quality is acceptable."
    elif aqi <= 200:
        return "Moderate", "Breathing discomfort to sensitive people."
    elif aqi <= 300:
        return "Poor", "Breathing discomfort to most people."
    elif aqi <= 400:
        return "Very Poor", "Respiratory illness on prolonged exposure."
    else:
        return "Severe", "Serious risk of health effects. Stay indoors."