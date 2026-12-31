# WinterSafe AI — Resume Bullet Points

## Variant A — AI Engineering / Applied AI
**WinterSafe AI** | Python, FastAPI, Gemini API, React, Docker, AWS Lambda (Floci)
- Built an environmental intelligence platform combining Open-Meteo air-quality (`US AQI`) and weather forecasts with a transparent, WHO-guideline heuristic scoring engine that handles missing data conservatively.
- Integrated the Google Gemini REST API for context-grounded outdoor activity Q&A with Pydantic validation and a deterministic template fallback for graceful degradation.
- Packaged and verified a `linux/amd64` Python 3.12 serverless backend in Docker with structured JSON logging, `X-Request-ID` tracing, and a bounded in-memory LRU/TTL cache.

## Variant B — Backend Engineering
**WinterSafe AI** | Python, FastAPI, Pydantic, HTTPX, Mangum, Docker, PowerShell, Pytest
- Engineered a FastAPI REST API adapted for AWS Lambda Function URLs via Mangum, removing local-only dependencies (`uvicorn`) from production packaging and enforcing strict CORS and input validation.
- Automated Docker-based `linux/amd64` packaging, archive validation, runtime health-event verification, and SHA-256 checksum gating using PowerShell, Bash, and Python.
- Implemented idempotent structured JSON logging (`X-Request-ID`, monotonic duration timing) and a thread-safe bounded LRU/TTL cache with deterministic unit tests.

## Variant C — Full-Stack / Software Engineering
**WinterSafe AI** | React, Vite, Tailwind CSS, Recharts, FastAPI, Docker, Floci
- Developed a React + Vite environmental dashboard featuring Recharts forecast visualizations, centralized `VITE_API_BASE` configuration, 15s timeouts, and `AbortController` stale-response prevention.
- Built one-command idempotent local deployment automation (`start-local.ps1`, `status-local.ps1`, `stop-local.ps1`) orchestrating Docker, Floci 2.7.0, IAM, Lambda, Function URLs, and frontend env synchronization.
- Resolved Windows Vite/esbuild permission errors by upgrading to Vite 8.4.6 and eliminated cross-platform packaging failures with a native Linux Docker build pipeline.
