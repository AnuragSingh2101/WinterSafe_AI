"""
Open-Meteo Geocoding API integration.

Converts city names to latitude/longitude coordinates.
Supports Indian location search with proper timezone handling.

Source: https://open-meteo.com/en/docs/geocoding-api
"""

import httpx
from datetime import datetime, timezone
from ..config import OPENMETEO_GEOCODE_URL, OPENMETEO_DEFAULT_TIMEOUT
from ..middleware.error_handler import ExternalAPIError, TimeoutError
from ..Models.responses import GeocodeResult, GeocodeResponse, MetaInfo


async def search_city(city_name: str, country: str = "India") -> GeocodeResponse:
    """
    Search for a city using the Open-Meteo Geocoding API.

    Args:
        city_name: Name of the city to search.
        country: Country name or code (default: "India").

    Returns:
        GeocodeResponse with matching locations.

    Raises:
        ExternalAPIError: If the geocoding request fails.
        TimeoutError: If the request times out.
    """
    params = {
        "name": city_name,
        "count": 10,
        "language": "en",
        "format": "json",
    }

    if country:
        params["countryCode"] = "IN" if country.lower() == "india" else country

    async with httpx.AsyncClient(timeout=OPENMETEO_DEFAULT_TIMEOUT) as client:
        try:
            response = await client.get(
                f"{OPENMETEO_GEOCODE_URL}/search",
                params=params,
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for result in data.get("results", []):
                results.append(
                    GeocodeResult(
                        name=result.get("name", ""),
                        latitude=float(result.get("latitude", 0)),
                        longitude=float(result.get("longitude", 0)),
                        elevation=float(result.get("elevation", 0)) if result.get(
                            "elevation") else None,
                        country=result.get("country"),
                        city=result.get("name"),
                    )
                )

            meta = MetaInfo(
                source="Open-Meteo Geocoding API",
                timestamp=datetime.utcnow(),
            )

            return GeocodeResponse(
                results=results,
                count=data.get("count", len(results)),
                meta=meta,
            )

        except httpx.TimeoutException:
            raise TimeoutError("Open-Meteo Geocoding API", OPENMETEO_DEFAULT_TIMEOUT)
        except httpx.HTTPStatusError as e:
            raise ExternalAPIError("Open-Meteo Geocoding API", str(e))
        except Exception as e:
            raise ExternalAPIError("Open-Meteo Geocoding API", str(e))