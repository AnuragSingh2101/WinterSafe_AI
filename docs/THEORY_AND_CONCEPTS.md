# WinterSafe AI — Theory and Technical Concepts

Structured study notes grounded directly in the WinterSafe AI codebase.

## Module 1 — Software Architecture
- **Layered Architecture**: Routes (`app/api/v1/`) → Services (`app/services/`) → Models (`app/Models/responses.py`) → Middleware (`app/middleware/`). Keeps validation, business logic, and HTTP concerns separate.
- **Serverless & Stateless**: Lambda functions retain no guaranteed local disk state between invocations. Each request is self-contained.

## Module 2 — Networking & APIs
- **REST & JSON**: Standard HTTP verbs (`GET` for read-only forecasts, `POST` for `/api/v1/assistant`).
- **CORS & Preflight**: Browsers send an `OPTIONS` preflight before cross-origin `POST` requests with `Content-Type: application/json`. Configured in `backend/app/middleware/cors.py` with `expose_headers=["X-Request-ID"]`.
- **DNS & Hosts File**: Floci Function URLs use `*.lambda-url.us-east-1.localhost`; Windows requires a `127.0.0.1` mapping in `hosts` if not resolved natively.

## Module 3 — Python Backend Engineering
- **FastAPI & ASGI**: Async Python web framework built on Starlette and Pydantic v2.
- **Mangum**: Bridges AWS Lambda events (payload v2.0) to FastAPI's ASGI interface.
- **Uvicorn**: Local ASGI server only — moved inside `if __name__ == "__main__":` in `backend/app/main.py` so Lambda does not import it.
- **HTTPX**: Async HTTP client used for Open-Meteo and Gemini requests with bounded timeouts.

## Module 4 — Frontend Engineering
- **React + Vite**: Component-driven UI (`Dashboard.jsx`, `DashboardComponents.jsx`) bundled with Vite 8.4.6.
- **Environment Variables**: Only `VITE_`-prefixed variables are exposed to the browser bundle (`VITE_API_BASE` in `frontend/src/config/api.js`). Never put `GEMINI_API_KEY` there.

## Module 5 — Environmental Intelligence
- **Pollutants**: PM2.5, PM10, NO₂, CO, SO₂, O₃ normalized against WHO interim guidelines.
- **US AQI vs. Estimates**: Provider-supplied US AQI is labeled `"US AQI"` explicitly; missing values are never treated as zero pollution.

## Module 6 — Recommendation Engine
- **Heuristic, Not ML**: `backend/app/services/recommendation_engine.py` uses transparent piecewise linear scoring (0–100) for pollutant risk, weather discomfort (temperature optimal `10–30°C`, humidity `≤60%`, wind `≤5 m/s`), precipitation penalty, and activity adjustments (`walking`: `0.0`, `cycling`: `-3.0`, `jogging`: `-5.0`).
- **Explainability**: Returns human-readable reasons alongside ranked windows. Not a medical safety guarantee.

## Module 7 — Applied AI & LLM Integration
- **Context Grounding**: The backend supplies validated environmental metrics to the Gemini REST API.
- **Graceful Degradation**: If `GEMINI_API_KEY` is missing or the API fails/times out, the assistant falls back to a deterministic template response.
- **Scope Clarity**: WinterSafe AI does not use RAG, fine-tuning, or autonomous agents.

## Module 8 — Docker & Containerization
- **Linux AMD64 Wheels**: Building inside `public.ecr.aws/lambda/python:3.12` produces native `linux/amd64` CPython 3.12 binaries compatible with Lambda.
- **Minimal Base Image**: The official Lambda image omits `find`; cleanup is performed via Python stdlib in `validate-lambda.py`.

## Module 9 — Cloud & AWS Fundamentals
- **IAM Role & Trust Policy**: `WinterSafeLambdaRole` allows `lambda.amazonaws.com` to assume the role (`infrastructure/iam/lambda-trust-policy.json`).
- **Cold vs. Warm Invocation**: Cold starts create a container and import FastAPI/Mangum; warm starts reuse the container and execute `lambda_handler`.

## Module 10 — Deployment Engineering & DevOps
- **Idempotency**: Scripts (`init-local-infra.ps1`, `configure-local-url.ps1`, `start-local.ps1`) can be run repeatedly without breaking existing resources.
- **Artifact Integrity**: SHA-256 checksums (`wintersafe-lambda-checksum.txt`) prevent deploying stale or unverified ZIP archives.

## Module 11 — Observability & Reliability
- **Structured Logging**: Single-line JSON logs to `stdout` (`backend/app/logging_config.py`) with `request_id`, `status_code`, and `duration_ms`.
- **Idempotent Handlers**: Checking `if not logger.handlers:` prevents duplicate logs on warm invocations.

## Module 12 — Testing & QA
- **Unit & Integration**: `pytest` with mocked `httpx.AsyncClient` for deterministic tests (`backend/tests/v1/`).
- **Smoke Tests**: `infrastructure/scripts/smoke-test-local-api.ps1` exercises the live Floci Lambda Function URL.

## Module 13 — Security
- **Secrets**: `GEMINI_API_KEY` is backend-only; `.env` and `.env.local` are excluded in `.gitignore`.
- **Safe Logging**: `JsonLogFormatter` only emits an explicit allowlist of safe extra fields.
- **Localhost Only**: Floci binds to `127.0.0.1:4566`; Docker socket is mounted only for local emulation.
