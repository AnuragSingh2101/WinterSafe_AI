# WinterSafe AI — Portfolio Project Description

**Tagline**: Environmental intelligence and outdoor activity planning powered by Open-Meteo forecasts, transparent heuristic scoring, optional Gemini Q&A, and local AWS Lambda emulation.

## Short (30–50 words)
WinterSafe AI is a full-stack environmental intelligence platform combining Open-Meteo air-quality and weather forecasts with a transparent heuristic recommendation engine, optional Gemini AI assistant with template fallback, and a Docker-packaged FastAPI backend running on local AWS Lambda emulation (Floci).

## Medium (100–150 words)
WinterSafe AI helps users find comparatively favorable outdoor activity windows using real-time air-quality (`US AQI`) and weather forecasts from Open-Meteo. A FastAPI backend normalizes pollutants against WHO interim guidelines and ranks hourly windows for walking, cycling, and jogging—never treating missing data as zero pollution. An optional Gemini REST API assistant provides context-grounded explanations and degrades cleanly to deterministic templates when no API key is set. The React + Vite dashboard visualizes trends with Recharts and prevents stale responses with `AbortController`. For serverless readiness, the backend is packaged in Docker (`public.ecr.aws/lambda/python:3.12`), validated with SHA-256 checksums, and orchestrated locally through Floci 2.7.0 using idempotent PowerShell scripts.

## Detailed (250–350 words)
Urban winter air quality changes rapidly throughout the day, making raw pollutant numbers difficult to act on. WinterSafe AI solves this by unifying geocoding, hourly air-quality forecasts (`PM2.5`, `PM10`, `NO₂`, `CO`, `SO₂`, `O₃`, `US AQI`), and weather data from Open-Meteo into a clear React + Vite dashboard.

Instead of a black-box score, the backend uses a deterministic, rule-based recommendation engine (`recommendation_engine.py`) grounded in WHO interim guidelines, weather discomfort thresholds, precipitation penalties, and activity profiles. Missing measurements remain explicitly unavailable rather than defaulting to zero risk. On top of the deterministic layer, an optional Gemini REST API assistant answers user questions using validated backend context, falling back to deterministic templates whenever Gemini is unconfigured or unavailable.

On the engineering side, WinterSafe AI demonstrates production-oriented serverless practices locally without paid cloud resources. The FastAPI app is adapted for Lambda Function URL v2.0 events via Mangum (`uvicorn` is lazy-imported for local dev only) and packaged inside a native `linux/amd64` Python 3.12 Docker container. A three-file pipeline (`package-lambda-docker.ps1`, `build-lambda.sh`, `validate-lambda.py`) handles dependency installation, minimal-image cleanup without `find`, archive validation, runtime `health-event.json` verification, and SHA-256 checksum gating. Observability is provided via idempotent structured JSON stdout logs, `X-Request-ID` propagation, and a bounded in-memory LRU/TTL cache.

- **GitHub**: `<add-repository-url>`
- **Demo Video**: `<add-demo-video-url>`
