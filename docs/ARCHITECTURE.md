# WinterSafe AI — System Architecture

WinterSafe AI is an environmental intelligence and outdoor activity recommendation platform. It combines hourly air-quality and weather forecasts from Open-Meteo with a transparent, rule-based suitability scoring engine and an optional Gemini-powered assistant with a deterministic template fallback.

## 1. High-Level System Architecture

```mermaid
flowchart LR
    User["User Browser"] --> FE["React + Vite Frontend<br/>localhost:5173"]
    FE -->|"VITE_API_BASE (HTTP/CORS)"| URL["Lambda Function URL<br/>localhost:4566"]
    subgraph Docker["Docker Desktop / Floci 2.7.0"]
        URL --> Lambda["AWS Lambda Emulator<br/>wintersafe-api (Python 3.12)"]
        Lambda --> Mangum["Mangum ASGI Adapter"]
        Mangum --> FastAPI["FastAPI App<br/>RequestLogging + CORS"]
        FastAPI --> Services["Services & Recommendation Engine"]
        IAM["IAM Role<br/>WinterSafeLambdaRole"] -.-> Lambda
        Lambda -.-> CW["CloudWatch Logs Emulator<br/>/aws/lambda/wintersafe-api"]
    end
    Services -->|"HTTPS"| OpenMeteo["Open-Meteo APIs<br/>(Geocoding, AQ, Weather)"]
    Services -->|"HTTPS (optional)"| Gemini["Google Gemini REST API"]
```

Source diagram: `docs/diagrams/01-system-architecture.mmd`.

## 2. Technology Stack

| Layer | Technology | Role |
|-------|------------|------|
| Frontend | React 18, Vite 8.4.6, Tailwind CSS, Recharts, Axios | Interactive dashboard, charts, API client (`frontend/src/config/api.js`) |
| Backend | Python 3.12, FastAPI, Pydantic, HTTPX, Mangum | REST API, validation, async HTTP client, AWS Lambda ASGI adapter |
| External Data | Open-Meteo (Geocoding, Air Quality, Weather) | Free forecast and location APIs |
| AI Assistant | Google Gemini REST API + deterministic fallback | Grounded natural-language Q&A |
| Local Cloud | Docker Desktop, Floci 2.7.0, AWS CLI | Local Lambda, IAM, Function URL, and CloudWatch Logs emulation |
| Automation | PowerShell 5.1, Bash, Python `zipfile` | Packaging, checksum validation, idempotent startup, smoke tests |

## 3. Component Breakdown

- **Frontend** (`frontend/src/App.jsx`, `Dashboard.jsx`, `DashboardComponents.jsx`, `config/api.js`): Centralizes `VITE_API_BASE` normalization (no trailing slashes or duplicate `/api/v1`), applies a 15s request timeout, and formats actionable errors for unreachable backends or timeouts.
- **Lambda Entrypoint** (`backend/lambda_function.py`): Wraps `app.main:app` with `Mangum(fastapi_app, lifespan="off")` for Function URL payload v2.0.
- **FastAPI Core** (`backend/app/main.py`): Registers `RequestLoggingMiddleware`, `CORSMiddleware` (exposing `X-Request-ID`), error handlers, and `/api/v1` routers (`health`, `air_quality`, `weather`, `analysis`, `recommendations`, `assistant`). `uvicorn` is imported lazily only under `if __name__ == "__main__":`.
- **Logging & Observability** (`backend/app/logging_config.py`, `middleware/request_logging.py`, `middleware/error_handler.py`): Idempotent `INFO` logger to `stdout`, single-line JSON in production, `X-Request-ID` propagation, monotonic duration timing, and no secret logging.
- **Recommendation Engine** (`backend/app/services/recommendation_engine.py`): Deterministic, heuristic scoring (0–100) using WHO interim guidelines for pollutant risk, weather discomfort thresholds, precipitation penalty, and activity adjustments (`walking`: `0.0`, `cycling`: `-3.0`, `jogging`: `-5.0`). Missing data is never treated as zero pollution.
- **Security Boundaries**: `GEMINI_API_KEY` stays strictly server-side; `frontend/.env.local` is ignored by Git; CORS is restricted to configured origins (`http://localhost:5173` locally).

## 4. Diagrams Index

All standalone Mermaid sources live in `docs/diagrams/`:
1. `01-system-architecture.mmd` — Overall architecture
2. `02-frontend-architecture.mmd` — React component hierarchy
3. `03-backend-architecture.mmd` — FastAPI layered backend
4. `04-request-lifecycle.mmd` — End-to-end sequence diagram
5. `05-environmental-pipeline.mmd` — Data normalization pipeline
6. `06-recommendation-engine.mmd` — Scoring flowchart
7. `07-ai-assistant.mmd` — Gemini + deterministic fallback
8. `08-lambda-packaging.mmd` — Docker build & validation pipeline
9. `09-deployment-automation.mmd` — `start-local.ps1` workflow
10. `10-infrastructure-recovery.mmd` — Post-restart restoration
11. `11-observability.mmd` — Logging & CloudWatch path
12. `12-cold-warm-invocation.mmd` — Cold vs. warm execution
13. `13-testing-architecture.mmd` — Test pyramid
14. `14-security-boundaries.mmd` — Trust boundaries

## 5. Known Limitations & Future Improvements

- Recommendation scores are comparative heuristic planning aids, not medical safety guarantees.
- Floci 2.7.0 uses in-memory storage for Lambda resources and does not forward container stdout to CloudWatch (`storedBytes=0`).
- Future improvements: real AWS deployment via API Gateway/Lambda/Amplify, response caching, rate limiting, and optional authenticated preferences.
