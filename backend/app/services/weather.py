"""
Open-Meteo Weather Forecast API integration.

Fetches hourly weather forecast data including temperature, humidity,
wind speed, and precipitation probability for a given latitude and longitude.

Source: https://open-meteo.com/en/docs/forecast-weather-api
"""

import httpx
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from ..config import OPENMETEO_BASE_URL, OPENMETEO_DEFAULT_TIMEOUT
from ..middleware.error_handler import ExternalAPIError, TimeoutError
from ..Models.responses import (
    WeatherMetric,
    HourlyWeather,
    MetaInfo,
)


# Open-Meteo weather endpoint
WEATHER_ENDPOINT = "/forecast"

# Default forecast hours
DEFAULT_FORECAST_HOURS = 48


async def fetch_weather_forecast(
    latitude: float,
    longitude: float,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
    timezone: str = "Asia/Kolkata",
) -> List[HourlyWeather]:
    """
    Fetch hourly weather forecast from Open-Meteo for a given location.

    Args:
        latitude: Location latitude.
        longitude: Location longitude.
        forecast_hours: Number of hourly forecast hours to retrieve.
        timezone: IANA timezone string (e.g. "Asia/Kolkata").

    Returns:
        List of HourlyWeather objects aligned by timestamp.

    Raises:
        ExternalAPIError: If the weather request fails.
        TimeoutError: If the request times out.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation_probability",
        "timezone": timezone,
        "forecast_days": 7,
    }

    async with httpx.AsyncClient(timeout=OPENMETEO_DEFAULT_TIMEOUT) as client:
        try:
            response = await client.get(
                f"{OPENMETEO_BASE_URL}{WEATHER_ENDPOINT}",
                params=params,
            )
            response.raise_for_status()
            data = response.json()

            hourly_data = _parse_weather_response(data, timezone)

            return hourly_data

        except httpx.TimeoutException:
            raise TimeoutError("Open-Meteo Weather API", OPENMETEO_DEFAULT_TIMEOUT)
        except httpx.HTTPStatusError as e:
            raise ExternalAPIError("Open-Meteo Weather API", str(e))
        except Exception as e:
            raise ExternalAPIError("Open-Meteo Weather API", str(e))


def _parse_weather_response(
    data: dict, timezone_str: str
) -> List[HourlyWeather]:
    """Parse the Open-Meteo weather API response into structured objects."""
    hourly = data.get("hourly", {})

    times = hourly.get("time", [])
    temp_values = hourly.get("temperature_2m", [])
    humidity_values = hourly.get("relative_humidity_2m", [])
    wind_speed_values = hourly.get("wind_speed_10m", [])
    precip_prob_values = hourly.get("precipitation_probability", [])

    hourly_data = []

    for i, timestamp_str in enumerate(times):
        # Parse the timestamp and convert to the requested timezone
        try:
            parsed = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            ts = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
        except (ValueError, TypeError):
            continue

        # Build weather metrics — handle missing values gracefully
        temp = (
            float(temp_values[i]) if i < len(temp_values) and temp_values[i] is not None else None
        )
        humidity = (
            float(humidity_values[i]) if i < len(humidity_values) and humidity_values[i] is not None else None
        )
        wind_speed = (
            float(wind_speed_values[i]) if i < len(wind_speed_values) and wind_speed_values[i] is not None else None
        )
        precip_prob = (
            float(precip_prob_values[i]) if i < len(precip_prob_values) and precip_prob_values[i] is not None else None
        )

        metrics = WeatherMetric(
            temperature=temp,
            humidity=humidity,
            wind_speed=wind_speed,
            precipitation_probability=precip_prob,
        )

        hourly_data.append(
            HourlyWeather(
                timestamp=ts,
                metrics=metrics,
            )
        )

    return hourly_data