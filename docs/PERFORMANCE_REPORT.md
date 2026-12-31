# WinterSafe AI — Performance Report (Phase 7B)

## Methodology
Use `infrastructure/scripts/benchmark-local-api.ps1` against the locally deployed Floci Lambda Function URL (`http://localhost:4566`) to collect sequential latency samples (min, median, average, max, OK/Fail counts) without exhausting external Open-Meteo or Gemini quotas.

## Measured Results
- **Live Floci benchmark (`benchmark-local-api.ps1`)**: **PENDING / NOT EXECUTED** (sandbox has no network access to `localhost:4566`).
- **Frontend production build**: Executed in sandbox (see final build output in Phase 7A/7B report).

## Optimizations Implemented
- **Backend TTL Cache** (`backend/app/cache.py`): Thread-safe bounded LRU/TTL cache (`geocoding_cache`: 24h, `air_quality_cache`: 5m, `weather_cache`: 5m). Local to each Lambda execution container; does not survive cold starts or share across containers.
- **Frontend Stale-Response Prevention** (`frontend/src/components/Dashboard.jsx`): `AbortController` cancels in-flight requests when switching cities or activities so older responses cannot overwrite newer state.

## Limitations
- Local Floci latency includes Docker/emulator overhead and is not representative of real AWS Lambda Firecracker microVM performance.
