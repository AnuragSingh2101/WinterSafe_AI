## Live Deployment

- [Live Application](https://wintersafe-dashboard.vercel.app/)
- [Backend API](https://winter-safe-ai.vercel.app/)
- [Swagger API Documentation](https://winter-safe-ai.vercel.app/api/docs)
- [Backend Health Check](https://winter-safe-ai.vercel.app/api/v1/health)


# WinterSafe AI

> Winter Environmental Intelligence and Outdoor Activity Recommendation Platform — combining hourly air-quality and weather forecasts, deterministic suitability scoring, an optional Gemini AI assistant with template fallback, and locally emulated AWS Lambda infrastructure.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688)
![React](https://img.shields.io/badge/React-18.3.1-61DAFB)
![Vite](https://img.shields.io/badge/Vite-8.4.6-646CFF)
![Docker](https://img.shields.io/badge/Docker-Floci_2.7.0-2496ED)

## Overview

WinterSafe AI helps users interpret hourly air-quality and weather forecasts to identify comparatively favorable outdoor activity windows. It pairs a **transparent, rule-based heuristic recommendation engine** (not a trained ML model and not a medical safety guarantee) with an optional **Google Gemini REST API assistant** that gracefully degrades to a deterministic template fallback when no API key is configured.

The backend is packaged as a `linux/amd64` Python 3.12 AWS Lambda ZIP via Docker and run locally through **Floci 2.7.0** (a local AWS emulator — **not** a public AWS cloud deployment).

## Key Features

- **Real-time Forecasts**: Geocoding, hourly air quality (`PM2.5`, `PM10`, `NO₂`, `CO`, `SO₂`, `O₃`, provider `US AQI`), and weather metrics via Open-Meteo APIs.
- **Deterministic Recommendation Engine**: Piecewise linear 0–100 suitability scoring against WHO interim guidelines, weather discomfort thresholds, precipitation penalties, and activity profiles (`walking`, `cycling`, `jogging`, `general`). Missing values are never treated as zero pollution.
- **AI Assistant with Fallback**: Optional Gemini-powered Q&A grounded in backend environmental context, falling back to deterministic templates when `GEMINI_API_KEY` is absent or unavailable.
- **Serverless Local Deployment**: FastAPI adapted via `Mangum`, packaged in `public.ecr.aws/lambda/python:3.12`, validated with SHA-256 checksums, and orchestrated via idempotent PowerShell scripts.
- **Observability & Caching**: Structured JSON stdout logs with `X-Request-ID` propagation and a bounded in-memory LRU/TTL cache (`backend/app/cache.py`).
- **Frontend Safety**: Centralized `VITE_API_BASE` client (`frontend/src/config/api.js`) with 15s timeout, actionable error messages, and `AbortController` stale-response prevention.

## System Architecture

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
    Services -->|"HTTPS"| OpenMeteo["Open-Meteo APIs"]
    Services -->|"HTTPS (optional)"| Gemini["Gemini REST API"]
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/` | Service metadata & endpoint index |
| `GET` | `/api/v1/health` | Health check |
| `GET` | `/api/v1/air-quality?city=...` | Hourly pollutants & US AQI |
| `GET` | `/api/v1/weather?city=...` | Hourly weather metrics |
| `GET` | `/api/v1/analysis?city=...` | Combined environmental analysis |
| `GET` | `/api/v1/recommendations?city=...&activity=...` | Ranked outdoor suitability windows |
| `POST` | `/api/v1/assistant` | Grounded Q&A (Gemini or template fallback) |

## Quick Start (Local Floci Serverless Mode)

Prerequisites: **Docker Desktop**, **AWS CLI**, **Node.js**, **PowerShell 5.1**, and **Python 3.12+** (for local tests).

```powershell
# One-command idempotent startup (Docker + Floci + IAM + Package + Deploy + URL + Frontend)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\start-local.ps1 -RunSmokeTests

# Check stack status
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\status-local.ps1

# Safely stop Floci (preserves volumes)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\stop-local.ps1
```

For local FastAPI development without Floci, set `VITE_API_BASE=http://localhost:8000` in `frontend/.env.local` and run `uvicorn app.main:app --reload` inside `backend/`.

## Testing & Verification

```powershell
# Backend tests (inside backend/.venv)
python -m pytest tests/v1 -v --tb=short

# Frontend build & audit
npm --prefix frontend run build
npm --prefix frontend audit --omit=dev

# Live smoke test & sequential benchmark (against running Floci)
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\smoke-test-local-api.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\benchmark-local-api.ps1
```

## Vercel Deployment

The WinterSafe AI application can be deployed to two separate Vercel Hobby projects:

- **Frontend**: React + Vite on Vercel
- **Backend**: FastAPI using Vercel's native Python runtime

See [docs/VERCEL_DEPLOYMENT.md](docs/VERCEL_DEPLOYMENT.md) for complete configuration details.

Key points:
- Backend `requirements-prod.txt` excludes `uvicorn` (only needed for local dev)
- `uvicorn` has been removed from `pyproject.toml` core dependencies
- CORS must be configured with the frontend URL in `CORS_ORIGINS`
- `X-Request-ID` header is propagated and exposed
- Frontend uses `VITE_API_BASE` environment variable to reach the backend

For local development, set `VITE_API_BASE=http://localhost:8000` in `frontend/.env.local` and run `uvicorn app.main:app --reload` inside `backend/`.

## Documentation Navigation

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Complete system architecture |
| [ARCHITECTURE_DECISIONS.md](docs/ARCHITECTURE_DECISIONS.md) | Architecture Decision Records (ADRs) |
| [DEPLOYMENT_ARCHITECTURE.md](docs/DEPLOYMENT_ARCHITECTURE.md) | Serverless & Docker packaging architecture |
| [ENGINEERING_CASE_STUDY.md](docs/ENGINEERING_CASE_STUDY.md) | Development journey & debugging lessons |
| [LOCAL_AWS_DEPLOYMENT.md](docs/LOCAL_AWS_DEPLOYMENT.md) | Floci local deployment guide |
| [AWS_DEPLOYMENT.md](docs/AWS_DEPLOYMENT.md) | Real AWS deployment guide |
| [THEORY_AND_CONCEPTS.md](docs/THEORY_AND_CONCEPTS.md) | 13 technical study modules |
| [INTERVIEW_PREPARATION.md](docs/INTERVIEW_PREPARATION.md) | Project pitches & interview Q&A |
| [QUICK_REVISION.md](docs/QUICK_REVISION.md) | 15–30 minute revision guide |
| [STUDY_ROADMAP.md](docs/STUDY_ROADMAP.md) | 7-day learning & revision plan |
| [PERFORMANCE_REPORT.md](docs/PERFORMANCE_REPORT.md) | Benchmark methodology & optimizations |
| [TESTING_REPORT.md](docs/TESTING_REPORT.md) | Test suites & verification status |
| [PRODUCTION_READINESS_REPORT.md](docs/PRODUCTION_READINESS_REPORT.md) | Portfolio vs. cloud readiness audit |
| [FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) | Final release summary & metrics |
| [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | 3-minute demo video script |
| [DEMO_CHECKLIST.md](docs/DEMO_CHECKLIST.md) | Pre/post recording checklist |
| [SCREENSHOT_GUIDE.md](docs/SCREENSHOT_GUIDE.md) | Screenshot capture instructions |
| [RESUME_BULLETS.md](docs/RESUME_BULLETS.md) | Resume bullets (AI / Backend / Full-Stack) |
| [PORTFOLIO_DESCRIPTION.md](docs/PORTFOLIO_DESCRIPTION.md) | Portfolio copy (3 lengths) |
| [LINKEDIN_POST.md](docs/LINKEDIN_POST.md) | Project announcement draft |
| [GITHUB_RELEASE_GUIDE.md](docs/GITHUB_RELEASE_GUIDE.md) | Repo metadata & release notes |
| [RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md) | Final release checklist |
| [diagrams/](docs/diagrams/) | 14 standalone Mermaid `.mmd` diagrams |

## Known Limitations

- Forecast data is modeled (Open-Meteo), not ground-sensor observations.
- Recommendation scores are comparative heuristic planning aids, not medical guarantees.
- Floci 2.7.0 uses in-memory Lambda state, disables IAM enforcement, and does not forward container stdout to CloudWatch (`storedBytes=0`).
- In-memory TTL caching is per-container and not distributed.
- No license file has been assigned yet (see `LICENSE` decision in [FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md)).
