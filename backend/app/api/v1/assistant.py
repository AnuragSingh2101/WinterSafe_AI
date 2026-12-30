"""
Assistant API endpoint for WinterSafe AI.

POST /api/v1/assistant

Uses Google Gemini API when GEMINI_API_KEY is configured in backend/.env,
grounded with the live city environmental context passed by the frontend.
Falls back cleanly to a deterministic template engine if no key is set
or if the Gemini request fails.
"""

import os
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, Body, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["assistant"])

ASSISTANT_DISCLAIMER = (
    "This information is for general planning purposes only and does not constitute "
    "health or medical advice. Air quality and weather forecasts are estimates subject to "
    "change. Always check official sources before outdoor activities."
)


def _load_env_file() -> None:
    """Lightweight stdlib .env loader so GEMINI_API_KEY works with or without python-dotenv."""
    env_path = Path(__file__).resolve().parents[3] / ".env"
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


class AssistantQuery(BaseModel):
    """User query for the WinterSafe AI assistant."""
    question: str = Field(..., min_length=1, max_length=500, description="Natural language question about environmental data")
    activity: Optional[str] = Field(
        "general",
        description="Activity profile: walking, jogging, cycling, general",
    )
    context: Optional[dict] = Field(
        None,
        description="Optional live city snapshot (location, aqi_info, pollutants, weather, recommendation_windows)",
    )


class AssistantAnswer(BaseModel):
    """Answer from the WinterSafe AI assistant."""
    question: str
    intent: str = "general"
    answer: str
    provider: str = "template"
    data_snapshot: dict = {}
    disclaimer: str = ""


AQI_INTENTS = ["aqi", "air quality", "pollution", "pm2", "pm10", "no2", "o3", "so2", "co"]
WEATHER_INTENTS = ["weather", "temperature", "humidity", "wind", "rain", "precipitation"]
RECOMMENDATION_INTENTS = ["recommend", "suitable", "window", "activity", "best time", "walk", "jog", "cycle"]


def _classify_intent(question: str) -> str:
    q = question.lower().strip()
    scores = {
        "aqi_query": sum(1 for w in AQI_INTENTS if w in q),
        "weather_query": sum(1 for w in WEATHER_INTENTS if w in q),
        "recommendation_query": sum(1 for w in RECOMMENDATION_INTENTS if w in q),
    }
    best_intent, best_score = max(scores.items(), key=lambda x: x[1])
    return best_intent if best_score > 0 else "general_query"


def _build_template_answer(intent: str, data_available: dict) -> str:
    parts = []
    location = data_available.get("location")
    aqi_info = data_available.get("aqi_info") or {}
    weather = data_available.get("weather") or {}
    windows = data_available.get("recommendation_windows") or []

    if location:
        parts.append(f"For {location}:")

    if intent in ("aqi_query", "general_query") and aqi_info.get("aqi") is not None:
        parts.append(
            f"AQI is {aqi_info['aqi']} ({aqi_info.get('category', 'unknown')}), "
            f"dominated by {aqi_info.get('pollutant', 'unknown')}."
        )

    if intent in ("weather_query", "general_query") and weather:
        wx_bits = []
        if weather.get("temperature") is not None:
            wx_bits.append(f"{weather['temperature']}°C")
        if weather.get("humidity") is not None:
            wx_bits.append(f"{weather['humidity']}% humidity")
        if weather.get("wind_speed") is not None:
            wx_bits.append(f"wind {weather['wind_speed']} m/s")
        if wx_bits:
            parts.append("Weather: " + ", ".join(wx_bits) + ".")

    if intent in ("recommendation_query", "general_query") and windows:
        best = windows[0]
        parts.append(
            f"The best available window scores {best.get('score', '—')}/100."
        )
        reasons = best.get("reasons") or []
        if reasons:
            parts.append(reasons[0])

    if not parts or (len(parts) == 1 and location):
        parts.append(
            "Specific live city data is not loaded yet. Search a city above and add "
            "GEMINI_API_KEY in backend/.env for conversational Gemini answers."
        )

    parts.append(ASSISTANT_DISCLAIMER)
    return " ".join(parts)


async def _ask_gemini(
    question: str,
    activity: str,
    data_available: dict,
) -> Optional[str]:
    """Call Gemini REST API. Returns response text or None if unavailable."""
    _load_env_file()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    prompt = (
        "You are WinterSafe AI, a concise, factual environmental assistant. "
        "Answer the user's question using ONLY the Open-Meteo model forecast snapshot below. "
        "Do not describe model forecasts as live physical sensor measurements. "
        "Do not invent pollutant numbers. If data is missing, say so clearly. "
        "Keep the reply under 4 short sentences and remind the user briefly that "
        "scores are heuristic planning aids, not medical advice.\n\n"
        f"Activity profile: {activity}\n"
        f"Live snapshot: {data_available}\n\n"
        f"User question: {question}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 256},
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.post(url, params={"key": api_key}, json=payload)
            res.raise_for_status()
            body = res.json()
            candidates = body.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            return text or None
    except Exception:
        return None


@router.post("/assistant", tags=["assistant"])
async def post_assistant(
    query: AssistantQuery = Body(...),
    request: Request = None,
) -> dict:
    intent = _classify_intent(query.question)
    data_available = query.context or {
        "location": "",
        "aqi_info": {},
        "pollutants": {},
        "weather": {},
        "recommendation_windows": [],
    }

    gemini_text = await _ask_gemini(
        question=query.question,
        activity=query.activity or "general",
        data_available=data_available,
    )

    if gemini_text:
        answer_text = gemini_text
        provider = "gemini"
    else:
        answer_text = _build_template_answer(intent, data_available)
        provider = "template"

    assistant_answer = AssistantAnswer(
        question=query.question,
        intent=intent,
        answer=answer_text,
        provider=provider,
        data_snapshot=data_available,
        disclaimer=ASSISTANT_DISCLAIMER,
    )

    return assistant_answer.model_dump()
