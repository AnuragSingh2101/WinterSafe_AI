"""
Pydantic models for WinterSafe AI API responses.

All response schemas follow a consistent envelope format with source attribution
and timestamps. No fake data is modeled here — only the structure of real API
responses from Open-Meteo.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime


# ============================================================
# Base response envelope
# ============================================================

class MetaInfo:
    """Metadata included in every API response."""

    def __init__(
        self,
        source: str = "Open-Meteo",
        timestamp: Optional[datetime] = None,
        forecast_lead_hours: Optional[int] = None,
    ):
        self.source = source
        self.timestamp = timestamp or datetime.utcnow()
        self.forecast_lead_hours = forecast_lead_hours


class APIResponseBase:
    """Base class for all API responses."""

    def __init__(self, meta: MetaInfo):
        self.meta = meta


# ============================================================
# Geocoding response models
# ============================================================

class GeocodeResult:
    """Result from Open-Meteo Geocoding API."""

    def __init__(
        self,
        name: str,
        latitude: float,
        longitude: float,
        elevation: Optional[float] = None,
        country: Optional[str] = None,
        city: Optional[str] = None,
    ):
        self.name = name
        self.latitude = latitude
        self.longitude = longitude
        self.elevation = elevation
        self.country = country
        self.city = city


class GeocodeResponse(APIResponseBase):
    """Response from Open-Meteo Geocoding API."""

    def __init__(self, results: List[GeocodeResult], count: int, meta: MetaInfo):
        super().__init__(meta)
        self.results = results
        self.count = count


# ============================================================
# Air Quality response models
# ============================================================

class PollutantConcentration:
    """Concentration of a single pollutant."""

    def __init__(
        self,
        value: Optional[float],
        unit: str,
        timestamp: datetime,
        description: str = "measured",
    ):
        self.value = value
        self.unit = unit
        self.timestamp = timestamp
        self.description = description  # "measured" or "forecast"


class AirQualityMetrics:
    """Aggregated air quality metrics for an hour."""

    def __init__(
        self,
        pm25: Optional[PollutantConcentration] = None,
        pm10: Optional[PollutantConcentration] = None,
        no2: Optional[PollutantConcentration] = None,
        co: Optional[PollutantConcentration] = None,
        so2: Optional[PollutantConcentration] = None,
        o3: Optional[PollutantConcentration] = None,
    ):
        self.pm25 = pm25
        self.pm10 = pm10
        self.no2 = no2
        self.co = co
        self.so2 = so2
        self.o3 = o3

    @property
    def has_any_pollutant(self) -> bool:
        """Check if any pollutant has a measured value."""
        for p in [self.pm25, self.pm10, self.no2, self.co, self.so2, self.o3]:
            if p is not None and p.value is not None:
                return True
        return False

    @property
    def has_all_pollutants(self) -> bool:
        """Check if all pollutants have measured values."""
        return all(
            p is not None and p.value is not None
            for p in [self.pm25, self.pm10, self.no2, self.co, self.so2, self.o3]
        )


class AQIInfo:
    """AQI index information for a pollutant."""

    def __init__(
        self,
        aqi: Optional[int] = None,
        pollutant: str = "",
        category: str = "unknown",
        subcategory: str = "",
        scale: str = "WHO",
    ):
        self.aqi = aqi
        self.pollutant = pollutant
        self.category = category
        self.subcategory = subcategory
        self.scale = scale  # "WHO", "open-meteo", never "CPCB" for non-CPCB data


class HourlyAirQuality:
    """Hourly air quality data point."""

    def __init__(
        self,
        timestamp: datetime,
        pollutants: AirQualityMetrics,
        aqi_info: Optional[AQIInfo] = None,
    ):
        self.timestamp = timestamp
        self.pollutants = pollutants
        self.aqi_info = aqi_info


class AirQualityResponse(APIResponseBase):
    """Response for /api/v1/air-quality endpoint."""

    def __init__(
        self,
        location_name: str,
        latitude: float,
        longitude: float,
        hourly_data: List[HourlyAirQuality],
        meta: MetaInfo,
    ):
        super().__init__(meta)
        self.location_name = location_name
        self.latitude = latitude
        self.longitude = longitude
        self.hourly_data = hourly_data


# ============================================================
# Weather response models
# ============================================================

class WeatherMetric:
    """Single weather metric for an hour."""

    def __init__(
        self,
        temperature: Optional[float] = None,  # °C
        humidity: Optional[float] = None,  # %
        wind_speed: Optional[float] = None,  # m/s
        precipitation_probability: Optional[float] = None,  # %
    ):
        self.temperature = temperature
        self.humidity = humidity
        self.wind_speed = wind_speed
        self.precipitation_probability = precipitation_probability


class HourlyWeather:
    """Hourly weather data point."""

    def __init__(
        self,
        timestamp: datetime,
        metrics: WeatherMetric,
    ):
        self.timestamp = timestamp
        self.metrics = metrics


class WeatherResponse(APIResponseBase):
    """Response for /api/v1/weather endpoint."""

    def __init__(
        self,
        location_name: str,
        latitude: float,
        longitude: float,
        hourly_data: List[HourlyWeather],
        meta: MetaInfo,
    ):
        super().__init__(meta)
        self.location_name = location_name
        self.latitude = latitude
        self.longitude = longitude
        self.hourly_data = hourly_data


# ============================================================
# Analysis response models
# ============================================================

class PollutantRiskScore:
    """Risk score for a single pollutant (0-100 scale)."""

    def __init__(
        self,
        pollutant: str,
        value: Optional[float],
        unit: str,
        score: Optional[float] = None,
        threshold: Optional[float] = None,
        category: str = "unknown",
    ):
        self.pollutant = pollutant
        self.value = value
        self.unit = unit
        self.score = score
        self.threshold = threshold
        self.category = category


class WeatherDiscomfort:
    """Weather discomfort factors (0-100 scale)."""

    def __init__(
        self,
        temperature_score: Optional[float] = None,
        humidity_score: Optional[float] = None,
        wind_score: Optional[float] = None,
        precipitation_score: Optional[float] = None,
    ):
        self.temperature_score = temperature_score
        self.humidity_score = humidity_score
        self.wind_score = wind_score
        self.precipitation_score = precipitation_score


class RecommendationWindow:
    """A recommended time window for outdoor activity."""

    def __init__(
        self,
        start_time: datetime,
        end_time: datetime,
        score: float,
        rank: int,
        reasons: List[str],
    ):
        self.start_time = start_time
        self.end_time = end_time
        self.score = score
        self.rank = rank
        self.reasons = reasons


class AnalysisResponse(APIResponseBase):
    """Response for /api/v1/analysis endpoint."""

    def __init__(
        self,
        location_name: str,
        latitude: float,
        longitude: float,
        hourly_scores: List[Dict[str, Any]],
        recommendation_windows: List[RecommendationWindow],
        meta: MetaInfo,
    ):
        super().__init__(meta)
        self.location_name = location_name
        self.latitude = latitude
        self.longitude = longitude
        self.hourly_scores = hourly_scores
        self.recommendation_windows = recommendation_windows


# ============================================================
# Assistant response models
# ============================================================

class AssistantQuery:
    """User query for the assistant."""

    def __init__(
        self,
        question: str,
        intent: str = "general",
        requested_data: Optional[List[str]] = None,
    ):
        self.question = question
        self.intent = intent
        self.requested_data = requested_data or []


class AssistantAnswer:
    """Answer from the WinterSafe AI assistant."""

    def __init__(
        self,
        question: str,
        intent: str,
        answer: str,
        data_snapshot: Dict[str, Any],
        disclaimer: str,
    ):
        self.question = question
        self.intent = intent
        self.answer = answer
        self.data_snapshot = data_snapshot
        self.disclaimer = disclaimer


class AssistantResponse(APIResponseBase):
    """Response for /api/v1/assistant endpoint."""

    def __init__(self, query: AssistantQuery, answer: AssistantAnswer, meta: MetaInfo):
        super().__init__(meta)
        self.query = query
        self.answer = answer