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
