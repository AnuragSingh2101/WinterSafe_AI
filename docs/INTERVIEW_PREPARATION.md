# WinterSafe AI — Interview Preparation Guide

## Project Explanation Scripts

### 30-Second Pitch
"WinterSafe AI is a full-stack environmental intelligence platform that combines real-time air-quality and weather forecasts from Open-Meteo with a transparent, rule-based outdoor activity recommendation engine and an optional Gemini AI assistant with a deterministic fallback. It runs locally on React + Vite with a FastAPI backend packaged in Docker for AWS Lambda emulation via Floci."

### 60-Second Architecture Summary
"The React dashboard talks to a single normalized `VITE_API_BASE` endpoint. In serverless mode, requests hit a Lambda Function URL on Floci, which invokes our Python 3.12 Lambda container running FastAPI via Mangum. Middleware assigns an `X-Request-ID` and emits structured JSON logs to stdout. Our services fetch and align Open-Meteo forecasts, score each hour using WHO-referenced heuristic rules that never treat missing data as zero pollution, and return ranked activity windows. Questions to the assistant go through Pydantic validation to Gemini, falling back cleanly to templates if Gemini is unavailable."

## Core Interview Q&A

| # | Question | Concise Answer |
|---|----------|----------------|
| 1 | Why FastAPI? | Async support, automatic OpenAPI docs, and strong Pydantic request/response validation. |
| 2 | Why Mangum? | AWS Lambda expects an event handler, not an ASGI server; Mangum adapts Lambda Function URL v2.0 events to FastAPI. |
| 3 | Why lazy-import `uvicorn`? | Lambda doesn't use Uvicorn; moving it inside `if __name__ == "__main__":` removes it from the production ZIP. |
| 4 | Is the recommendation engine ML? | No — it is a transparent, deterministic heuristic scoring algorithm (0–100) using WHO interim guidelines. |
| 5 | What if pollutant data is missing? | Missing values remain `None` and are never treated as zero pollution. |
| 6 | What if Gemini fails or has no key? | The assistant gracefully falls back to a deterministic template response grounded in backend data. |
| 7 | Why Docker-based Lambda packaging? | Windows pip cross-installs hit permission errors; building inside `public.ecr.aws/lambda/python:3.12` produces valid Linux AMD64 binaries. |
| 8 | Why separate `build-lambda.sh` and `validate-lambda.py`? | Avoids nested PowerShell/Bash/Python quoting bugs and keeps cleanup/validation independent of minimal image tools like `find`. |
| 9 | How do you prevent stale deploys? | `package-lambda-docker.ps1` generates a SHA-256 checksum only after runtime verification; `deploy-local-lambda.ps1` refuses missing or mismatched checksums. |
| 10 | How do you handle idempotency? | `init-local-infra.ps1` and `configure-local-url.ps1` check if resources exist before creating them. |
| 11 | Why do you need `X-Request-ID`? | Correlates a user request across frontend errors and structured backend JSON logs. |
| 12 | How did you avoid duplicate logs on warm starts? | `configure_logging()` checks `if not logger.handlers:` and sets `propagate = False`. |
| 13 | Why didn't logs appear in Floci CloudWatch? | Two causes: no request-logging middleware originally, plus Floci 2.7.0 emulator leaves `storedBytes=0` in CloudWatch. |
| 14 | How do you protect secrets? | `GEMINI_API_KEY` stays server-side only; `.env.local` is gitignored; `JsonLogFormatter` allowlists log fields. |
| 15 | What is the difference between Floci and real AWS? | Floci emulates AWS locally with in-memory Lambda state, disabled IAM enforcement, and Docker containers instead of Firecracker microVMs. |
| 16 | How would you scale on real AWS? | Use AWS Lambda + API Gateway, add response caching (e.g., ElastiCache/DynamoDB TTL), rate limiting, and CloudWatch alarms. |
