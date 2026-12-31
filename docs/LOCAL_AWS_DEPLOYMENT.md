# WinterSafe AI — Local AWS Deployment Guide

This guide documents the Docker-based Lambda packaging, validation, runtime verification, and local Floci deployment workflow.

## Architecture (3-File Packaging Pipeline)

| File | Responsibility |
|------|----------------|
| `infrastructure/scripts/package-lambda-docker.ps1` | PowerShell 5.1 Docker orchestration, container lifecycle, artifact extraction, promotion, and SHA256 checksum generation |
| `infrastructure/scripts/build-lambda.sh` | Linux (`linux/amd64`) dependency installation into `/tmp/build` and application file preparation (LF line endings) |
| `infrastructure/scripts/validate-lambda.py` | ZIP creation (`zipfile`), archive structure/exclusion validation, and subprocess runtime verification using `health-event.json` |

No multiline Python or Bash code is embedded inside PowerShell command strings.

## Prerequisites

- Windows 11 with Windows PowerShell 5.1
- Docker Desktop running with `linux/amd64` container support
- Official base image: `public.ecr.aws/lambda/python:3.12`
- Floci 2.7.0 running locally at `http://localhost:4566` (for deployment/invocation)
- AWS CLI 2.44.8 installed (for Floci deployment/invocation)

## 1. Package and Verify Lambda Artifact

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\package-lambda-docker.ps1
```

What this performs:
1. Verifies Docker CLI and daemon via `$LASTEXITCODE`.
2. Ensures `build-lambda.sh` uses LF line endings.
3. Creates a temporary `linux/amd64` container from `public.ecr.aws/lambda/python:3.12` with `--entrypoint /bin/bash` and read-only mounts for `backend/`, `infrastructure/scripts/`, and `infrastructure/events/`.
4. Installs `backend/requirements-prod.txt` into `/tmp/build` inside the container filesystem.
5. Runs `validate-lambda.py` to build `/tmp/wintersafe-lambda.zip`, validate required entries (`lambda_function.py`, `app/main.py`, `fastapi/`, `mangum/`, Linux CPython 3.12 `pydantic_core` `.so`), reject secrets/dev packages/Windows binaries, and invoke `lambda_handler` with `infrastructure/events/health-event.json` without `GEMINI_API_KEY`.
6. Extracts the candidate ZIP, promotes it to `infrastructure/artifacts/wintersafe-lambda.zip`, and writes `infrastructure/artifacts/wintersafe-lambda-checksum.txt` (SHA256) only after all checks pass.
7. Removes the temporary build container without affecting `wintersafe-floci`.

## 2. Deploy to Local Floci

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\deploy-local-lambda.ps1
```

The deployment script strictly refuses to deploy if `wintersafe-lambda.zip` or `wintersafe-lambda-checksum.txt` is missing, empty, or mismatched.

## 3. Test Local Lambda Invocation

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\test-local-lambda.ps1
```

## Cleanup

- Do not stop or remove the `wintersafe-floci` container.
- Temporary build containers are automatically removed by `package-lambda-docker.ps1`.
- To force a clean rebuild, re-run `package-lambda-docker.ps1`.

## 4. Frontend Integration (Phase 6C.7)

The frontend uses `VITE_API_BASE` via `frontend/src/config/api.js` (normalized to strip trailing slashes and avoid duplicate `/api/v1` prefixes).

### Local Floci Lambda Mode (`frontend/.env.local`, excluded from Git)

```env
VITE_API_BASE=http://<function-url-id>.lambda-url.us-east-1.localhost:4566
```

To retrieve the current Function URL from Floci:

```powershell
$env:AWS_ACCESS_KEY_ID="test"; $env:AWS_SECRET_ACCESS_KEY="test"; $env:AWS_DEFAULT_REGION="us-east-1"
aws --endpoint-url http://localhost:4566 lambda get-function-url-config --function-name wintersafe-api --query FunctionUrl --output text
```

### Local FastAPI Mode (Uvicorn)

```env
VITE_API_BASE=http://localhost:8000
```

### Start Frontend Dev Server

```powershell
npm --prefix frontend run dev
```

Open `http://localhost:5173`. Ensure the backend `CORS_ORIGINS` includes `http://localhost:5173`.
Never place `GEMINI_API_KEY` or other backend secrets in `VITE_` variables.

## 5. Observability & CloudWatch Logging (Phase 6C.8)

- **Structured Logging**: `backend/app/logging_config.py` configures the shared `wintersafe` logger at `INFO` level to `stdout` idempotently (no duplicate handlers on warm Lambda invocations). In production, logs are emitted as single-line JSON with `timestamp`, `level`, `service`, `environment`, `event`, `request_id`, `method`, `path`, `status_code`, and `duration_ms`.
- **Request Tracking**: `backend/app/middleware/request_logging.py` assigns or propagates `X-Request-ID`, exposes it via CORS, and logs `request_completed` / `request_failed` with monotonic `duration_ms`.
- **Floci 2.7.0 CloudWatch Limitation**: While the log group `/aws/lambda/wintersafe-api` and log streams are created, Floci 2.7.0 reports `storedBytes=0` and empty `filter-log-events` results. Do not add manual `boto3` CloudWatch publishing as a workaround; use Docker container logs locally as the diagnostic fallback.

### Inspect Logs & Run Smoke Tests

```powershell
# CloudWatch Events (Floci emulator)
$env:AWS_ACCESS_KEY_ID="test"; $env:AWS_SECRET_ACCESS_KEY="test"; $env:AWS_DEFAULT_REGION="us-east-1"
aws --endpoint-url http://localhost:4566 logs filter-log-events --log-group-name /aws/lambda/wintersafe-api

# Docker Lambda runtime container logs fallback
docker ps --filter "ancestor=public.ecr.aws/lambda/python:3.12"
docker logs <container-id>

# Live smoke test against deployed Floci Lambda Function URL
powershell -NoProfile -ExecutionPolicy Bypass -File .\infrastructure\scripts\smoke-test-local-api.ps1
```
