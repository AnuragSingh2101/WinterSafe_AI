# LinkedIn Project Announcement Draft

I just wrapped up **WinterSafe AI**, an environmental intelligence platform that helps users find comparatively better outdoor activity windows by combining hourly air-quality (`US AQI`) and weather forecasts.

What I built:
- FastAPI + Pydantic backend pulling Open-Meteo geocoding, air-quality, and weather forecasts
- Deterministic, rule-based recommendation engine (not a black-box ML model) that handles missing data conservatively
- Optional Gemini REST API assistant grounded in backend context with a deterministic template fallback
- React + Vite + Tailwind + Recharts dashboard with `AbortController` stale-response prevention
- Docker-based `linux/amd64` Python 3.12 AWS Lambda packaging, SHA-256 artifact validation, structured JSON logging (`X-Request-ID`), and one-command local orchestration via Floci

A few engineering problems I enjoyed debugging along the way: fixing Windows pip cross-platform permission errors with a native Linux Docker build, removing `uvicorn` from Lambda's import chain, replacing `find` in the minimal Lambda base image with Python stdlib cleanup, and diagnosing why Floci CloudWatch returned empty log events.

Repo link: `<add-github-url>`

#Python #FastAPI #React #Docker #AWSLambda #AppliedAI #SoftwareEngineering
