# Changelog

All notable changes to WinterSafe AI are documented here. Version `0.1.0` matches `backend/pyproject.toml`.

## [0.1.0] — Portfolio Release Candidate

### Added
- FastAPI backend with Open-Meteo geocoding, air quality (`US AQI`), and weather forecast integrations.
- Deterministic heuristic recommendation engine (`backend/app/services/recommendation_engine.py`) with WHO interim guideline normalization and activity profiles.
- Optional Gemini REST API assistant with deterministic template fallback (`backend/app/api/v1/assistant.py`).
- React + Vite + Tailwind + Recharts dashboard with centralized `VITE_API_BASE` client (`frontend/src/config/api.js`) and `AbortController` stale-response prevention.
- Structured JSON stdout logging (`backend/app/logging_config.py`) and `X-Request-ID` request tracking middleware (`backend/app/middleware/request_logging.py`).
- Bounded in-memory LRU/TTL cache (`backend/app/cache.py`) with deterministic unit tests (`backend/tests/v1/test_cache.py`).
- Docker-based `linux/amd64` Python 3.12 Lambda packaging pipeline (`package-lambda-docker.ps1`, `build-lambda.sh`, `validate-lambda.py`) with SHA-256 checksum validation.
- Idempotent local Floci deployment automation (`local-env.ps1`, `init-local-infra.ps1`, `configure-local-url.ps1`, `start-local.ps1`, `status-local.ps1`, `stop-local.ps1`, `smoke-test-local-api.ps1`, `benchmark-local-api.ps1`, `docker-compose.yml`).
- Comprehensive architecture, deployment, theory, interview, demo, and portfolio documentation plus 14 Mermaid diagrams.

### Fixed
- Precipitation `Decimal` expression evaluation order and recommendation engine `None` weather discomfort handling.
- Removed top-level `import uvicorn` from `backend/app/main.py` (moved inside `if __name__ == "__main__":`) for Lambda compatibility.
- Eliminated `find` dependency in `build-lambda.sh` for minimal `public.ecr.aws/lambda/python:3.12` image.
- Replaced fragile nested PowerShell/Bash/Python quoting with a clean 3-file packaging pipeline.
- Upgraded Vite `5.4.21` → `8.4.6` and `@vitejs/plugin-react` `4.7.0` → `6.4.0`, resolving Windows esbuild temp-file permission errors.
