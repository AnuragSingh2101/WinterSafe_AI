# WinterSafe AI — Quick Revision Guide (15–30 min)

## Stack at a Glance
- **Frontend**: React 18, Vite 8.4.6, Tailwind CSS, Recharts, Axios (`frontend/src/config/api.js`)
- **Backend**: Python 3.12, FastAPI, Pydantic, HTTPX, Mangum (`backend/lambda_function.py`)
- **External APIs**: Open-Meteo (Geocoding, AQ, Weather), Gemini REST API (optional)
- **Local Cloud**: Docker Desktop, Floci 2.7.0 (`127.0.0.1:4566`), AWS CLI

## Key Endpoints
- `GET /` — Service metadata
- `GET /api/v1/health` — Health check
- `GET /api/v1/air-quality?city=...` — Hourly pollutants & US AQI
- `GET /api/v1/weather?city=...` — Hourly weather metrics
- `GET /api/v1/analysis?city=...` — Combined analysis
- `GET /api/v1/recommendations?city=...&activity=...` — Ranked suitability windows
- `POST /api/v1/assistant` — Grounded Q&A (Gemini or template fallback)

## Recommendation Formula Summary
- Pollutant risk (0–100) vs WHO interim guidelines (PM2.5: 15 µg/m³, PM10: 50, NO₂: 40, CO: 4 mg/m³, SO₂: 20, O₃: 100)
- Weather discomfort: temp optimal `10–30°C`, humidity `≤60%`, wind `≤5 m/s`
- Activity adjustments: `walking: 0.0`, `cycling: -3.0`, `jogging: -5.0`
- Missing data is **never** treated as zero pollution.

## Essential Commands
```powershell
# Start full local stack (idempotent)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\start-local.ps1

# Check status
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\status-local.ps1

# Smoke test deployed Lambda
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\smoke-test-local-api.ps1

# Repackage Lambda ZIP (Docker)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\package-lambda-docker.ps1

# Stop Floci (preserves volumes)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\stop-local.ps1

# Run backend tests (inside backend/.venv)
python -m pytest tests/v1 -v --tb=short
```

## Glossary
- **ASGI**: Async Server Gateway Interface (Python standard for FastAPI).
- **Mangum**: Adapter translating AWS Lambda Function URL events to ASGI.
- **Idempotent**: Running the same command multiple times yields the same safe end state.
- **Cold Start**: First request creating a new container and importing dependencies.
- **CORS**: Browser security policy restricting cross-origin requests.
