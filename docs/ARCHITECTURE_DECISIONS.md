# WinterSafe AI — Architecture Decision Records (ADRs)

> These records reflect architectural rationale grounded in the current repository implementation.

| # | Decision | Selected Approach | Key Trade-off |
|---|----------|-------------------|---------------|
| ADR-01 | Backend framework | FastAPI + Pydantic | Strong typing & async support; relies on Mangum for Lambda |
| ADR-02 | Frontend tooling | React 18 + Vite 8.4.6 + Tailwind + Recharts | Fast builds (resolved Windows esbuild issue); larger single JS chunk (>500 kB warning) |
| ADR-03 | Environmental data | Open-Meteo APIs | Free, no API key required; modeled forecasts rather than ground sensors |
| ADR-04 | Scoring engine | Deterministic heuristic (0–100) | Transparent, explainable, zero training data needed; not a trained ML model |
| ADR-05 | AI assistant | Gemini REST API + template fallback | Grounded natural-language Q&A; degrades safely when key is absent |
| ADR-06 | Serverless adapter | Mangum (`lifespan="off"`) | Reuses FastAPI on Lambda Function URL v2.0 without rewriting routes |
| ADR-07 | Lambda packaging | Docker (`public.ecr.aws/lambda/python:3.12`) | Avoids Windows pip permission errors; requires Docker Desktop locally |
| ADR-08 | Local AWS emulator | Floci 2.7.0 | Free local AWS emulation; in-memory Lambda state & CloudWatch `storedBytes=0` |
| ADR-09 | Artifact safety | SHA-256 checksum gate | Blocks stale/unverified ZIP deploys; requires checksum file from packaging script |
| ADR-10 | Caching | Bounded in-memory LRU/TTL (`cache.py`) | Zero external infra; per-container only, lost on cold start |
| ADR-11 | Observability | JSON stdout logs + `X-Request-ID` | CloudWatch-ready without extra deps; avoids manual `boto3` workaround |
| ADR-12 | Database | None | Keeps stack stateless and free; no historical user persistence |
